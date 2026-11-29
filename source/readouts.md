# 读出

读出通道把 ADC 的信号与一个本地振荡器相乘（下变频到零频），滤波并抽取到 307.2 MS/s，然后在被触发的窗口内积分或记录波形。

(readouts-channels)=
## 可用的读出通道

| 读出 | 输入口 | 类型 | 频率设定方式 | 处理器能读结果 |
|---|---|---|---|---|
| 0 | RF in 0 | 动态读出 | 程序里用指令设定 | 能（输入 0） |
| 2–9 | RF in 1 | 8 路滤波器组 | 声明时设定 | 2–7 能，8–9 不能 |
| 10 | DC in 0 | 动态读出 | 程序里用指令设定，直流用 0 | 不能 |

(readouts-declare)=
## 声明和配置

动态读出（0 和 10）分两步：声明窗口长度，再用处理器指令设定频率。

```python
self.declare_readout(ch=0, length=1.0)                                # 积分窗口 1 µs
self.add_readoutconfig(ch=0, name="rx", freq=2870.0, gen_ch=4)        # 定义一个读出配置
self.send_readoutconfig(ch=0, name="rx", t=0)                         # 在 t = 0 发给读出模块
```

| 方法 | 参数 |
|---|---|
| `declare_readout(ch, length, edge_counting=False, high_threshold=0, low_threshold=0)` | `length`：µs。动态读出不能在这里给 `freq`、`phase`、`sel`、`gen_ch` |
| `add_readoutconfig(ch, name, freq, phase=0, gen_ch=None, phrst=0, outsel="product")` | `freq`：MHz。`gen_ch`：与该发生器的频率格点对齐；这个发生器必须已经用 `declare_gen` 声明。`phrst=1`：复位读出振荡器的相位 |
| `send_readoutconfig(ch, name, t=0)` | 生效时刻 |

- 读出配置发出后一直有效，直到发下一个。频率不变时发一次就够；扫频时每发都要重发。
- `outsel`：`"product"` 是下变频后的信号（默认），`"input"` 是不经下变频的输入，`"dds"` 是振荡器本身。

(readouts-trigger)=
## 触发

```python
self.trigger(ros=[0], t=0.94)
```

`trigger(ros=None, tts=None, pins=None, t=0, width=None, ddr4=False, mr=False)` 在时刻 `t` 同时启动列出的所有东西：

| 参数 | 启动什么 |
|---|---|
| `ros` | 读出通道的窗口 |
| `pins` | 数字管脚上的脉冲，宽度 `width` |
| `tts` | 时间标记模块，记录 `width` 这么长 |
| `ddr4` / `mr` | DDR4 / MR 缓冲区开始记录 |

一发里可以触发同一个读出多次，每次得到一个值。

:::{admonition} 窗口要晚开一个回路延时
:class: note

信号从 DAC 出去再回到读出模块需要时间：回环线上是 0.441 µs（射频）和 0.452 µs（直流）。脉冲在 `t` 播出，窗口就要在 `t` 加上回路延时之后开，并且整个窗口要落在信号之内。接了电缆和器件后延时变长，测量方法见[找回路延时](#tutorial-cavity-latency)。
:::

(readouts-accumulated)=
## 积分读出

每次触发，读出模块把窗口内所有采样点的 I 和 Q 分别加起来，存成一个值。`acquire` 把它们取回并平均：

```python
iq = prog.acquire(soc, rounds=1, progress=False)
```

返回一个列表，每个声明过的读出一个数组：

| 程序 | 数组形状 |
|---|---|
| 没有扫描 | `(每发触发次数, 2)` |
| 有扫描 | `(每发触发次数, 各层循环点数..., 2)` |

最后一维是 I、Q。数值已除以窗口内的采样点数（即每个采样点的平均值），并对 `reps` 平均。

要每一发的正确数据，不要用 `get_raw()`，用辅助模块里的 `read_accumulated`，见[取每一发的数据](#acquire-raw)。`get_raw()` 返回的数据里约每 800 个值有一个是错的。

读数的噪声和稳定性见[技术指标](#specs-readout)。

(readouts-decimated)=
## 时间波形

```python
iq = prog.acquire_decimated(soc, rounds=1, progress=False)
t = prog.get_time_axis(ro_index=0)       # µs；ro_index 是声明的顺序，不是读出编号
```

返回窗口内每个采样点的 I、Q（307.2 MS/s，每点 3.255 ns），不归一化。

| 程序 | 数组形状 |
|---|---|
| 一发、一次触发 | `(点数, 2)` |
| 多发或多次触发 | `(发数 × 触发次数, 点数, 2)` |

- 波形缓冲 4096 点：每个窗口的采样点数 × 每发触发次数 × 一轮的总发数（含扫描的各点）不能超过 4096 点，即总共 13.33 µs。更长的记录用 [DDR4 缓冲](#buffers-ddr4)。
- 单次波形的噪声比积分读出大得多：回环条件下信号约 890 码，每点噪声约 180 码。

:::{admonition} 多轮平均会损失幅度
:class: warning

`rounds=N` 把 N 次运行的波形相加平均。每次运行的起始状态不同，载波相位也不同，所以信号被部分抵消：例如 300 轮平均后幅度可能只剩不到一半。需要多轮相干平均时，在程序开头加[相位对齐前导](#phase-preamble)。同一次运行内的多发（`reps`）之间是相干的。
:::

(readouts-pfb)=
## 8 路滤波器组读出

<span class="st lib">试验性</span> 下面的示例可以运行并返回数据，但读数还没有用信号核对过。

readout 2–9 共用 RF in 1。滤波器组把输入按频率分成多个子带，每路读出选一个频率，带宽 38.4 MHz，可以 8 个频率同时读。

```{literalinclude} ../examples/pfb.py
:language: python
:caption: examples/pfb.py
```

- 这类读出的频率由电脑端在加载时设定，程序运行中不能改，也不能扫。
- 两个频率落在同一个子带会报错；落在相邻子带的交界处会有串扰警告。可以用 `soccfg.check_pfb_collisions()` 预先检查。
- 波形缓冲 1024 点，每点 26 ns（38.4 MS/s），共 26.67 µs。

(readouts-feedback)=
## 让处理器读取结果

readout 0–7 的积分结果接到了处理器的输入口（其中可用的是 0 和 2–7），程序可以在运行中读取并据此跳转，见[根据读出结果跳转](#tproc-feedback)。readout 10（DC in 0）没有接，所以边沿计数的结果只能由电脑读回。

(readouts-unavailable)=
## 不能用的

| | 状态 | 原因 |
|---|---|---|
| readout 1 | <span class="st no">不可用</span> | 它的 ADC 口没有子卡 |
| 加权积分（`weights=`、`soc.load_weights`） | <span class="st no">不可用</span> | 累加缓冲区没有权重存储 |
