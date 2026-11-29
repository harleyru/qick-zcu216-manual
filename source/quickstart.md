# 快速开始

四步：发一个脉冲，在示波器上看到它；读回一个信号；看时间波形；关闭输出。开始前先完成[连接](#install-connect)，得到 `soc` 和 `soccfg`。

(quickstart-pulse)=
## 第一步：发一个脉冲

**接线**：RF out 1 接示波器 CH1，DC out 1 接 CH2，都用 50 Ω 输入。数字管脚 0 的同步脉冲从面板的 SPARE0 输出（1.8 V 逻辑），不观察可以不接。

下面的程序在 RF out 1 上发一个 100 ns 的 2.87 GHz 脉冲，在 DC out 1 上发一个 3 µs 的电平，并在数字管脚 0 上发同步脉冲，重复 1000 次。

```{literalinclude} ../examples/pulse_const.py
:language: python
:caption: examples/pulse_const.py
```

一个程序分两部分：`_initialize` 里声明要用的通道、定义脉冲；`_body` 里按时间写一次重复的内容。时间的单位是微秒，频率是 MHz，增益是 −1 到 1。

手册里的示例文件都假定 `soccfg` 已经存在，并以 `prog = ...` 结尾。把文件内容接在连接代码后面运行即可：

```python
exec(open("examples/pulse_const.py", encoding="utf-8").read())      # 路径换成你存放 examples 目录的位置
```

输出前设好射频衰减器并打开直流通路，然后运行：

```python
soc.rfb_set_gen_rf(5, 20.0, 10.0)      # gen 5 的两级衰减器：20 dB + 10 dB
soc.rfb_set_gen_dc(13)                 # 打开 gen 13 的直流输出通路
prog.run_rounds(soc, progress=False)   # 播放 1000 次后返回
```

**应该看到**：示波器用 CH2 的上升沿触发，CH2 上是 3 µs 的电平（约 0.2 V），CH1 上在电平起点之后约 5 µs 处有一个 100 ns 的微波脉冲，峰峰值约 0.3 V（约 −6.6 dBm）。

(quickstart-readout)=
## 第二步：读回一个信号

**接线**：先[关闭输出](#quickstart-stop)，再把 RF out 0 经 15 dB 的衰减器接到 RF in 0。15 dB 是这个例子的配置，不是安全阈值：接别的信号源之前先读[接信号源之前先确认电平](#hardware-cards)。

程序在 RF out 0（gen 4）上发一个 2 µs 的脉冲，在脉冲中间开 1 µs 的积分窗口。信号从发出到回到读出通道要 0.44 µs（回路延时）。窗口在信号到达之后 0.5 µs 打开，所以触发写在 `t = 0.44 + 0.5`。换了电缆或接了器件后，回路延时要重新测。

```{literalinclude} ../examples/readout_loopback.py
:language: python
:caption: examples/readout_loopback.py
```

在同一个 Python 会话里运行这个示例文件。它定义 `Loopback` 类，并把 `prog` 换成它的实例：

```python
import numpy as np

exec(open("examples/readout_loopback.py", encoding="utf-8").read())
soc.rfb_set_gen_rf(4, 30.0, 10.0)      # gen 4 的两级衰减器：30 dB + 10 dB
soc.rfb_set_ro_rf(0, 20.0)             # 读出 0 的输入衰减 20 dB
iq = prog.acquire(soc, rounds=1, progress=False)
i, q = iq[0][0]                        # 第 0 个读出、第 0 个窗口：200 次重复的平均
print(np.hypot(i, q))
```

`acquire` 为每个读出窗口返回一对 I、Q 值（同相和正交分量），不是逐点的波形。本例先对窗口内的采样点取平均，再对 200 次重复取平均；单位是 ADC 码。

**应该看到**：按上面的接线和衰减设置，幅度约 890。衰减或电缆不同时，读数随之变化。

(quickstart-trace)=
## 第三步：看时间波形

换一个采集方法，得到窗口内每个采样点的 I、Q。本例每个窗口约 307 点，200 次重复的总点数超过了 4096 点的波形缓冲，所以把 `reps` 改成 1。沿用第二步的接线和 `Loopback` 类：

```python
prog1 = Loopback(soccfg, reps=1, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
iq = prog1.acquire_decimated(soc, rounds=1, progress=False)[0]     # 形状 (点数, 2)
t = prog1.get_time_axis(ro_index=0)                                # µs
amp = np.hypot(iq[:, 0], iq[:, 1])
print(len(t), (t[1] - t[0]) * 1e3, amp.mean(), amp.std())         # 点数、点间隔（ns）、幅度的平均和起伏
```

**应该看到**：307 个点，相邻两点间隔 3.26 ns，幅度的平均值在 890 上下，各点之间的起伏（标准差）约 150–180。`t` 的零点是窗口打开的时刻。用 matplotlib 画 `amp` 对 `t` 的曲线可以直接看到波形。要看到脉冲的前后沿，把程序里的窗口加长、提前打开，见[找回路延时](#tutorial-cavity-latency)。

(quickstart-stop)=
## 第四步：关闭输出

程序播完后发生器自己回到零输出（周期模式的脉冲除外，它会一直播下去）。做完实验后，或者程序是无限循环的、中途出了错时，按下面三步收尾：

```python
soc.stop_tproc()                       # 停止处理器
soc.reset_gens()                       # 给每个发生器播一个零幅度脉冲，输出回到零
for gen in (4, 5):                     # 用过的射频发生器：衰减器停在最大
    soc.rfb_set_gen_rf(gen, 31.75, 31.75)
```

:::{admonition} 自己启动处理器之前先复位
:class: warning

用 `soc.start_tproc()` 自己启动程序时，先调用 `soc.tproc.reset()`。不复位的话，约三分之一的启动会让所有通道的时间一起偏移几十纳秒。`acquire` 和 `run_rounds` 已经包含了这一步。
:::

## 接下来

- 程序的结构和时间的算法：[软件概览](#software)。
- 完整的例子：[教程](#tutorials)。
- 每个方法的参数：[编程接口](#api)。
