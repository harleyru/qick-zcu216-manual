# 读出

读出通道把 ADC 信号与本地振荡器相乘（下变频到零频），经滤波并抽取到 307.2 MS/s，然后在触发开启的窗口内积分或记录时间波形。

(readouts-channels)=
## 可用的读出通道

| 读出 | 输入口 | 类型 | 频率设定方式 | 处理器能读结果 |
|---|---|---|---|---|
| 0 | RF in 0 | 动态读出 | 程序里用指令设定 | 能（输入 0） |
| 2–9 | RF in 1 | 8 路滤波器组 | 声明时设定 | 2–7 能，8–9 不能 |
| 10 | DC in 0 | 动态读出 | 程序里用指令设定，直流用 0 | 不能 |

(readouts-declare)=
## 声明和配置

配置动态读出（0 和 10）分两步。先声明窗口长度，再用处理器指令设定频率。

```python
self.declare_readout(ch=0, length=1.0)                                # 积分窗口 1 µs
self.add_readoutconfig(ch=0, name="rx", freq=2870.0, gen_ch=4)        # 定义一个读出配置
self.send_readoutconfig(ch=0, name="rx", t=0)                         # 在 t = 0 发给读出模块
```

| 方法 | 参数 |
|---|---|
| `declare_readout(ch, length, edge_counting=False, high_threshold=0, low_threshold=0)` | `length` 单位为 µs。动态读出不能在这里传入 `freq`、`phase`、`sel` 或 `gen_ch` |
| `add_readoutconfig(ch, name, freq, phase=0, gen_ch=None, phrst=0, outsel="product")` | `freq` 单位为 MHz。`gen_ch` 把读出频率对齐到该发生器的频率格点，这个发生器必须已经用 `declare_gen` 声明。`phrst=1` 会复位读出振荡器的相位 |
| `send_readoutconfig(ch, name, t=0)` | 配置生效的时刻 |

- 读出配置发出后一直有效，直到发送下一个配置。频率不变时发一次就够，扫频时每发都要重新发送。
- `outsel` 决定输出信号，默认是 `"product"`（下变频后的信号），`"input"` 是不经下变频的输入，`"dds"` 则是振荡器本身。

(readouts-trigger)=
## 触发

```python
self.trigger(ros=[0], t=0.94)
```

`trigger(ros=None, tts=None, pins=None, t=0, width=None, ddr4=False, mr=False)` 会在时刻 `t` 同时启动参数里列出的各项。

| 参数 | 启动什么 |
|---|---|
| `ros` | 读出通道的窗口 |
| `pins` | 数字管脚上的脉冲，宽度为 `width` |
| `tts` | 时间标记模块，记录时长为 `width` |
| `ddr4` / `mr` | DDR4 / MR 缓冲区开始记录 |

一发里可以触发同一个读出多次，每次得到一个值。

:::{admonition} 窗口要晚开一个回路延时
:class: note

信号从 DAC 出去再回到读出模块需要时间。接回环线时，射频通道的延时是 0.441 µs，直流通道是 0.452 µs。如果脉冲在 `t` 播出，窗口就要在 `t` 加上回路延时之后开，并且整个窗口要落在信号之内。接了电缆和器件后延时会变长，测量方法见[找回路延时](#tutorial-cavity-latency)。
:::

(readouts-accumulated)=
## 积分读出

每次触发，读出模块把窗口内所有采样点的 I 和 Q 分别加起来，存成一个值。调用 `acquire` 可以把这些结果取回并平均。

```python
iq = prog.acquire(soc, rounds=1, progress=False)
```

该调用返回一个列表，每个声明过的读出通道对应一个数组。

| 程序 | 数组形状 |
|---|---|
| 没有扫描 | `(每发触发次数, 2)` |
| 有扫描 | `(每发触发次数, 各层循环点数..., 2)` |

最后一维是 I 和 Q。数值已经除以窗口内的采样点数，也就是每个采样点的平均值，并且已经对 `reps` 取了平均。

要获取每一发的准确数据，不要用 `get_raw()`，请用辅助模块里的 `read_accumulated`，方法见[取每一发的数据](#acquire-raw)。`get_raw()` 返回的数据里大约每 800 个值有一个是错的。

读数的噪声和稳定性见[技术指标](#specs-readout)。

(readouts-decimated)=
## 时间波形

```python
iq = prog.acquire_decimated(soc, rounds=1, progress=False)
t = prog.get_time_axis(ro_index=0)       # µs；ro_index 是声明的顺序，不是读出编号
```

该方法返回窗口内每个采样点的 I 和 Q，采样率为 307.2 MS/s（每点 3.255 ns），数值不做归一化。

| 程序 | 数组形状 |
|---|---|
| 一发、一次触发 | `(点数, 2)` |
| 多发或多次触发 | `(发数 × 触发次数, 点数, 2)` |

- 波形缓冲最多 4096 点，总共 13.33 µs。每个窗口的采样点数 × 每发触发次数 × 一轮的总发数（含扫描的各点）不能超过 4096 点，更长的记录请用 [DDR4 缓冲](#buffers-ddr4)。
- 单次波形的噪声比积分读出大得多。回环条件下信号约 1210 码，每点噪声约 110 码。

:::{admonition} 多轮平均会损失幅度
:class: warning

设置 `rounds=N` 会把 N 次运行的波形相加平均。每次运行的起始状态和载波相位都不同，信号会部分抵消，例如 300 轮平均后幅度可能只剩不到一半。需要多轮相干平均时，在程序开头加上[相位对齐前导](#phase-preamble)。同一次运行内的多发（`reps`）之间是相干的。
:::

(readouts-pfb)=
## 8 路滤波器组读出

readout 2–9 共用 RF in 1。滤波器组把输入分成 64 个通道，相邻通道的中心相隔 19.2 MHz。每路读出取离它的频率最近的通道，再用自己的本振把信号混到零频，输出 38.4 MS/s 的数据。8 路读出可以同时读 8 个频率。

```{literalinclude} ../examples/pfb.py
:language: python
:caption: examples/pfb.py
```

- 这类读出的频率由电脑在加载时设定，程序运行中不能更改，也不能扫频。
- 每个通道在中心两侧 9.6 MHz 以内是平的，离中心 19.2 MHz 以外的频率被压低 75 dB 以上（按固件里的滤波器系数计算）。两个频率要落在不同的通道，并且都不能落在对方通道中心的 19.2 MHz 以内，相隔 28.8 MHz 以上就一定满足。频率以 1228.8 MHz 为周期折叠，相隔很远的两个频率也可能落进同一个通道。`soccfg.check_pfb_collisions()` 会对落在同一通道或靠得太近的频率给出警告，但不会报错。
- 读出的本振从固件加载起一直在运行，程序不能复位它的相位。所以不要在每一发里复位发生器的相位，否则每一发读到的相位都不同。如果发生器在整个程序里都不复位，重新加载程序后读到的相位不变。复位发生器后相位是随机的，只有频率是 599.04 MHz 的整数倍时例外。
- 把 RF in 1 的输入衰减设为 31.75 dB。此时读数在约 6000 码以下和信号成正比，见[故障排查](#trouble-rfin)。
- 回路延时比 readout 0 长约 0.3 µs，多出来的是滤波器组本身的延时。
- 波形缓冲容量为 1024 点，每点 26 ns（38.4 MS/s），共 26.67 µs。

下图是一个例子，5 个频率各播出一种脉冲序列，由滤波器组读出同时读回。

<figure class="blockfig">
<img src="_static/fig/pfb_readback_zh.png" alt="5 个频率各放一种脉冲序列，8 路滤波器组读出在同一次记录里读回，每路只出现自己频率的序列">
<figcaption>多频固件从 RF out 0 同时输出 5 个频率 <i>f</i><sub>1</sub> 到 <i>f</i><sub>5</sub>，各播出一种脉冲序列，信号回环到 RF in 1，readout 2–6 同时读出，readout 7–9 在三阶互调频率上。<b>a</b> 是所用 8 个通道的设计响应，灰色虚线为互调频率通道。<b>b</b> 把编程序列画在到达时刻。<b>c</b> 是 8 路读出同次记录的幅度，512 次运行平均，相位跳变处的短凹陷是滤波器组阶跃响应。<b>d</b> 是 <i>f</i><sub>3</sub> 和 <i>f</i><sub>5</sub> 的相位，虚线为设定值。<b>e</b> 是 100 µs 窗口测得的串扰，各频率单独以 4 倍增益输出，带 &lt; 的格子是噪声下限。</figcaption>
</figure>

测得的指标见[技术指标](#specs-pfb)。

(readouts-feedback)=
## 让处理器读取结果

readout 0–7 的积分结果接到了处理器的输入口，其中可用的是 0 和 2–7。程序可以在运行中读取这些结果并据此跳转，见[根据读出结果跳转](#tproc-feedback)。readout 10（DC in 0）没有接入处理器，所以边沿计数的结果只能由电脑读回。

(readouts-unavailable)=
## 不可用的通道与功能

| | 状态 | 原因 |
|---|---|---|
| readout 1 | <span class="st no">不可用</span> | 它的 ADC 端口没有子卡 |
| 加权积分（`weights=`、`soc.load_weights`） | <span class="st no">不可用</span> | 累加缓冲区没有权重存储 |
