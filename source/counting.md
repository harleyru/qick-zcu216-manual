# 计数与时间标记

DC In 子卡的两个端口用来接单光子探测器这类“一个事件一个脉冲”的信号，接法不同。

| 端口 | 模块 | 给出什么 |
|---|---|---|
| DC in 0 | readout 10 的边沿计数器 | 每个窗口内的脉冲个数 |
| DC in 1 | 时间标记模块 <span class="st lib">试验性</span> | 每个脉冲的到达时间 |

:::{admonition} 接探测器之前先核对电平
:class: danger

本手册没有给出 DC In 的最大允许输入电平。接探测器前先查射频板的硬件文档，按探测器在实际负载下的脉冲峰值（包括过冲）核对是否在允许范围内，必要时加衰减。手册示例用的是 0.19 V 脉冲，这不是输入上限。
:::

(counting-edge)=
## 边沿计数

声明读出通道时加上 `edge_counting=True`，通道在窗口内就不做积分，改为数信号越过阈值的次数。

```{literalinclude} ../examples/edge_count.py
:language: python
:caption: examples/edge_count.py
```

示例用 DC out 0 产生测试脉冲，经回环线送到 DC in 0。运行程序并读回每个窗口的计数。

```python
from readback import read_accumulated         # 手册的辅助模块

soc.rfb_set_gen_dc(12)                        # 测试脉冲用：打开 DC out 0
soc.rfb_set_ro_dc(10, 0.0)                    # DC in 0 的输入增益 0 dB
prog.acquire(soc, rounds=1, progress=False)
counts = read_accumulated(soc, 10, 1000)[:, 0]    # 每发一个窗口：1000 个计数
```

**应该看到**：1000 个值全部是 5。如果不是，先用时间波形模式看输入脉冲，再调整阈值。示例里的阈值是按回环测试脉冲定的。

(counting-thresholds)=
### 两个阈值

| 参数 | 作用 |
|---|---|
| `high_threshold` | 信号升过该值时计一次 |
| `low_threshold` | 信号降到该值以下时计数器重新待命 |

两个阈值之间留有回差，可以防止单个脉冲计成两次。阈值单位是读出通道输出的码值，与 `acquire_decimated` 看到的波形同一标度。

设置阈值的步骤：

1. 用 `acquire_decimated` 查看脉冲高度、基线和噪声，具体做法见教程[光子计数](#tutorial-counting-look)。
2. 把 `high_threshold` 设为基线加上脉冲高度的 30 %–60 %。它必须高出基线至少 5 倍噪声，也不能低于脉冲高度的 10 %。
3. 把 `low_threshold` 设在基线和 `high_threshold` 的中间，基线接近零时约为 `high_threshold` 的一半。然后确认脉冲结束后信号会回到该值以下。

| `high_threshold` 的位置 | 结果 |
|---|---|
| 脉冲高度的 10 %–90 % | 计数准确 |
| 脉冲高度的 2 %–5 % | 多计，脉冲边沿后的振铃也算进去 |
| 基线以上 5 倍噪声或更高（无脉冲时） | 没有误计数 |
| 基线以上 3 倍噪声（无脉冲时） | 有误计数 |

(counting-rules)=
### 使用规则

- 命令按时间顺序写。先用 `trigger` 开窗口，再写后面的脉冲。
- 用 `read_accumulated` 读取数据，不要取 `acquire` 的返回值，原因见[取每一发的数据](#acquire-raw)。
- 时序处理器读不到 readout 10 的结果。计数模块会在板上数出每个窗口里的脉冲，但时序处理器拿不到这个计数。既不能在板上把各窗口的计数相加，也不能用它做条件跳转，只能由电脑读回。
- 每个窗口的计数是一个 32 位的值。
- 一发内可以开多个窗口，各自单独计数。相邻窗口之间留出 4 个采样点的间隙，见[窗口间隙](#trouble-gap)。

间隔 7 ns 的脉冲可以分开，一个窗口内 200 个脉冲也能全部计到，性能详见[技术指标](#specs-dcin)。

(counting-tagger)=
## 时间标记模块

<span class="st lib">试验性</span> 这个接口可以调用，但事件检出和时间标记的单位还没有用信号核对过。使用前，先往 DC in 1 送入一对已知间隔的脉冲，核对检出的事件数和时间间隔。

时间标记模块把输入信号与阈值比较，记下每次越过阈值的时刻。

| 项目 | 数值 |
|---|---|
| 输入 | DC in 1 |
| 时间标记存储 | 4096 个 |
| 采样点存储 | 16384 点（每个事件附近的波形片段） |
| 启动 | 程序里调用 `trigger(tts=[0], t=..., width=...)` |
| ADC 采样间隔 | 0.407 ns |
| 插值 | 最多 4 位，建议用 0 |

```{literalinclude} ../examples/timetagger.py
:language: python
:caption: examples/timetagger.py
```

```python
soc.tt_config(0, threshold=1500, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)
soc.tt_arm(0)
prog.run_rounds(soc, progress=False)
tags = soc.tt_readmem(0, "TAG0")          # int32 数组；读取会清空存储
soc.tt_disarm(0)
```

`tt_config(blk, threshold, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)` 的参数：

| 参数 | 说明 |
|---|---|
| `threshold` | 阈值，ADC 码，−32768 到 32767 |
| `wr_smp` | 每个事件保存多少组采样点（每组 8 点），1–32 |
| `filt` | 比较前对输入做 2 点平滑 |
| `slope` | 按相邻两点之差触发。这版固件没有这个比较器，设为 `True` 会报错 |
| `invert` | 输入取反（负脉冲） |
| `interp` | 插值位数，0–4，设为 0（见下方说明） |
| `deadtime` | 死时间，5–255 个时钟周期（每周期 3.255 ns）。设得太短，单个脉冲会触发两次；设得太长，相邻事件会漏掉 |

`tt_readmem(blk, mem)` 的 `mem` 可选值：

| `mem` | 内容 |
|---|---|
| `"TAG0"` | 时间标记 |
| `"ARM"` | 每次启动内的事件数，每次启动一项 |
| `"SMP"` | 采样点 |

存储满时会发出警告，提示数据可能丢失。

:::{admonition} 关于插值位
:class: warning

时间标记计的是 DC in 1 的 ADC 采样点，一个采样点为 0.407 ns。当 `interp` 设为 n 位时，每个采样点分成 2^n 个单位，每个单位为 0.407 ns / 2^n。但在这一版固件中，插值位并不反映两个采样点之间的时刻。插值计算用越过阈值后的一个采样点去除阈值，而不是用阈值两侧的两个采样点，因此这些位的值只随阈值和脉冲高度变化，不随到达时间变化，实际时间分辨仍是一个 ADC 采样点，即 0.407 ns。

当 `interp` = 2 或 4 时，如果信号越过阈值落在时钟周期的第一个采样点上（该模块每个时钟周期处理 8 个采样点），时间标记会正好偏晚 8 个采样点（3.26 ns），平均每 8 个标记出现一次。`interp` = 0、1 或 3 时标记是正确的。原因在于模块的时间标记计算部分（文件 `qtt_tag_calc.sv`）中的一行代码，条件 `cfg_inter_i & enc_zero` 只检查 `interp` 的最低位。该问题已作为 [openquantumhardware/qick#453](https://github.com/openquantumhardware/qick/issues/453) 报告给 QICK 开发者。

建议设为 `interp=0`，此时时间标记直接计数 ADC 采样点。已经用 `interp` = 2 或 4 记录的时间标记可以修正。

```python
# 从插值位以上 3 位为 7 的时间标记中减去 8 个采样点
interp = 4
word = 8 << interp
tags = tags - (((tags >> interp) & 7) == 7) * word
```
:::

:::{admonition} 还没有确认的一点
:class: warning

- **`tt_reset`。** 它只清空可读的存储，驱动里把寄存器复位注释掉了。
:::

(counting-compare)=
## 板上计数还是外部时间标记仪

| | 板上边沿计数 | 外部时间标记仪 |
|---|---|---|
| 额外设备和同步线 | 不需要 | 需要 |
| 窗口和脉冲序列的时间关系 | 同一个处理器定时，固定 | 靠同步信号对齐 |
| 得到的数据 | 每个窗口一个计数 | 完整的到达时间直方图 |
| 荧光的时间波形 | 逐点移动窗口位置 | 直接得到 |

使用外部时间标记仪时，从数字管脚（SPARE 0–3）送出同步信号，见[数字管脚](#tproc-pins)。
