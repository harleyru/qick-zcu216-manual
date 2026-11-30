# 计数与时间标记

DC In 子卡的两个端口为单光子探测器这类“一个事件一个脉冲”的信号准备，接法不同：

| 口 | 模块 | 给出什么 |
|---|---|---|
| DC in 0 | readout 10 的边沿计数器 | 每个窗口内的脉冲个数 |
| DC in 1 | 时间标记模块 <span class="st lib">试验性</span> | 每个脉冲的到达时间 |

:::{admonition} 接探测器之前先确认电平
:class: danger

本手册没有 DC In 最大允许输入电平的数据。接之前查射频板的硬件文档，按探测器在实际负载下的脉冲峰值（包括过冲）核对，必要时加衰减。手册的例子用的是 0.19 V 的脉冲，这不是输入上限。
:::

(counting-edge)=
## 边沿计数

把读出通道声明成 `edge_counting=True`，它在窗口内就不做积分，改为数信号越过阈值的次数。

```{literalinclude} ../examples/edge_count.py
:language: python
:caption: examples/edge_count.py
```

示例用 DC out 0 产生测试脉冲，经回环线送到 DC in 0。运行并取回每个窗口的计数：

```python
from readback import read_accumulated         # 手册的辅助模块

soc.rfb_set_gen_dc(12)                        # 测试脉冲用：打开 DC out 0
soc.rfb_set_ro_dc(10, 0.0)                    # DC in 0 的输入增益 0 dB
prog.acquire(soc, rounds=1, progress=False)
counts = read_accumulated(soc, 10, 1000)[:, 0]    # 每发一个窗口：1000 个计数
```

**应该看到**：1000 个值全部是 5。不是的话，先用波形模式看输入的脉冲，再调整阈值；示例里的阈值是按回环的测试脉冲定的。

(counting-thresholds)=
### 两个阈值

| 参数 | 作用 |
|---|---|
| `high_threshold` | 信号升过它，计一次 |
| `low_threshold` | 信号降到它以下，计数器重新待命 |

两个阈值之间的回差防止一个脉冲被数两次。单位是读出通道输出的码值，和 `acquire_decimated` 看到的波形是同一个标度。

定阈值的步骤：

1. 用 `acquire_decimated` 看脉冲的高度、基线和噪声，方法见教程[光子计数](#tutorial-counting-look)。
2. `high_threshold` 取基线加脉冲高度的 30 %–60 %。它必须比基线高出至少 5 倍噪声，也不要低于脉冲高度的 10 %。
3. `low_threshold` 取在基线和 `high_threshold` 的中间（基线接近零时，就是 `high_threshold` 的一半左右），并确认脉冲结束后信号会回到它以下。

| `high_threshold` 的位置 | 结果 |
|---|---|
| 脉冲高度的 10 %–90 % | 计数准确 |
| 脉冲高度的 2 %–5 % | 多计：脉冲边沿后的振铃被数进去 |
| 基线以上 5 倍噪声或更高（无脉冲时） | 没有误计数 |
| 基线以上 3 倍噪声（无脉冲时） | 有误计数 |

(counting-rules)=
### 使用规则

- **命令按时间顺序写。** 先 `trigger` 开窗口，再写它后面的脉冲。
- **用 `read_accumulated` 读取数据**，不要用 `acquire` 的返回值，原因见[取每一发的数据](#acquire-raw)。
- **处理器读不到 readout 10 的结果。** 计数模块在板上数出每个窗口里的脉冲，但时序处理器读不到这个结果：不能在板上把各窗口的计数相加，也不能用于条件跳转，只能由电脑取回。
- 每个窗口的计数是一个 32 位的值。
- 一发里可以开多个窗口，各自计数。相邻的窗口之间要留 4 个采样点的间隙，见[窗口间隙](#trouble-gap)。

性能见[技术指标](#specs-dcin)：间隔 7 ns 的脉冲可以分开，一个窗口内 200 个脉冲全部计到。

(counting-tagger)=
## 时间标记模块

<span class="st lib">试验性</span> 接口可以调用，但事件的检出和时间标记的单位没有经过信号核对。使用前，把已知间隔的一对脉冲接到 DC in 1，核对检出的事件数和时间间隔。

时间标记模块对输入做阈值比较，把每次越过阈值的时刻记下来。

| 项目 | 数值 |
|---|---|
| 输入 | DC in 1 |
| 时间标记存储 | 4096 个 |
| 采样点存储 | 16384 点（每个事件附近的波形片段） |
| 启动 | 程序里 `trigger(tts=[0], t=..., width=...)` |
| ADC 采样间隔 | 0.407 ns |
| 插值 | 最多 4 位 |

```{literalinclude} ../examples/timetagger.py
:language: python
:caption: examples/timetagger.py
```

```python
soc.tt_config(0, threshold=1500, wr_smp=32, filt=False, slope=False, invert=False, interp=4, deadtime=5)
soc.tt_arm(0)
prog.run_rounds(soc, progress=False)
tags = soc.tt_readmem(0, "TAG0")          # int32 数组；读取会清空存储
soc.tt_disarm(0)
```

`tt_config(blk, threshold, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)`：

| 参数 | 说明 |
|---|---|
| `threshold` | 阈值，ADC 码，−32768 到 32767 |
| `wr_smp` | 每个事件保存多少组采样点（每组 8 点），1–32 |
| `filt` | 对输入做 2 点平滑后再比较 |
| `slope` | 用相邻两点之差触发。这版固件没有这个比较器，设为 `True` 会报错 |
| `invert` | 输入取反（负脉冲） |
| `interp` | 插值位数，0–4 |
| `deadtime` | 死时间，5–255 个时钟周期（每周期 3.255 ns）。取值要兼顾两头：太短，一个脉冲会触发两次；太长，相邻的事件会漏掉 |

`tt_readmem(blk, mem)` 的 `mem`：

| `mem` | 内容 |
|---|---|
| `"TAG0"` | 时间标记 |
| `"ARM"` | 每次启动内的事件数，每次启动一项 |
| `"SMP"` | 采样点 |

存储满时会警告数据可能丢失。

:::{admonition} 还没有确认的两点
:class: warning

- **时间标记的单位。** 按库的源码推断是“ADC 采样间隔 / 2^插值位数”，即 4 位插值时约 25 ps 一个单位。使用前用已知间隔的脉冲核对。
- **`tt_reset`。** 它只清空可读的存储；驱动里的寄存器复位被注释掉了。
:::

(counting-compare)=
## 板上计数还是外部时间标记仪

| | 板上边沿计数 | 外部时间标记仪 |
|---|---|---|
| 额外仪器和同步线 | 不需要 | 需要 |
| 窗口和脉冲序列的时间关系 | 同一个处理器定时，固定 | 靠同步信号对齐 |
| 得到的数据 | 每个窗口一个计数 | 完整的到达时间直方图 |
| 荧光的时间波形 | 逐点移动窗口位置 | 直接得到 |

用外部时间标记仪时，用数字管脚（SPARE 0–3）给它同步信号，见[数字管脚](#tproc-pins)。
