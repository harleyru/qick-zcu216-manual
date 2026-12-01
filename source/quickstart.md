# 快速开始

本章共分四步，先发一个脉冲并在示波器上观察，再读回信号、查看时间波形，最后关闭输出。开始前请先完成[连接](#install-connect)，取得 `soc` 和 `soccfg`。

(quickstart-pulse)=
## 第一步：发一个脉冲

**接线**：把 RF out 1 接到示波器 CH1，DC out 1 接到 CH2，两个通道都设为 50 Ω 输入。数字管脚 0 的同步脉冲从面板的 SPARE0 输出（1.8 V 逻辑），不需要观察时可以不接。

这段程序在 RF out 1 上发一个 100 ns、2.87 GHz 的脉冲，在 DC out 1 上发一个 3 µs 的电平，同时在数字管脚 0 上发同步脉冲，一共重复 1000 次。

```{literalinclude} ../examples/pulse_const.py
:language: python
:caption: examples/pulse_const.py
```

每个程序都分两部分，先在 `_initialize` 中声明用到的通道并定义脉冲，再在 `_body` 中按时间顺序写出单次重复的动作。时间单位是微秒，频率单位是 MHz，增益范围是 −1 到 1。

手册中的示例文件都假定 `soccfg` 已经存在，并在末尾给出 `prog = ...`。把文件内容接在连接代码后面运行：

```python
exec(open("examples/pulse_const.py", encoding="utf-8").read())      # 路径换成你存放 examples 目录的位置
```

输出前先设好射频衰减器并打开直流通路，然后运行：

```python
soc.rfb_set_gen_rf(5, 20.0, 10.0)      # gen 5 的两级衰减器：20 dB + 10 dB
soc.rfb_set_gen_dc(13)                 # 打开 gen 13 的直流输出通路
prog.run_rounds(soc, progress=False)   # 播放 1000 次后返回
```

**应该看到**：示波器用 CH2 的上升沿触发时，CH2 上出现一个 3 µs 的电平（约 0.2 V），CH1 上在电平起点之后约 5 µs 处出现一个 100 ns 的微波脉冲，峰峰值约 0.3 V（约 −6.6 dBm）。

(quickstart-readout)=
## 第二步：读回一个信号

**接线**：先[关闭输出](#quickstart-stop)，再把 RF out 0 经过 45 dB 衰减器接到 RF in 0。这里的 45 dB 只是本例的配置，不是安全阈值。接入其他信号源之前，请先阅读[接信号源之前先确认电平](#hardware-cards)。

程序在 RF out 0（gen 4）上发一个 2 µs 脉冲，并在脉冲中间打开一个 1 µs 的积分窗口。信号从发出到回到读出通道需要 0.44 µs，这就是回路延时。窗口设在信号到达后 0.5 µs 打开，因此触发写在 `t = 0.44 + 0.5`。更换电缆或接入器件后，回路延时需要重新测量。

```{literalinclude} ../examples/readout_loopback.py
:language: python
:caption: examples/readout_loopback.py
```

在同一个 Python 会话里运行这个示例文件。文件里定义了 `Loopback` 类，并把 `prog` 替换成它的实例：

```python
import numpy as np

exec(open("examples/readout_loopback.py", encoding="utf-8").read())
soc.rfb_set_gen_rf(4, 30.0, 10.0)      # gen 4 的两级衰减器：30 dB + 10 dB
soc.rfb_set_ro_rf(0, 31.75)            # 读出 0 的输入衰减 31.75 dB
soc.rfb_set_ro_filter(0, fc=3.05, bw=0.7, ftype="bandpass")   # RF In 滤波器，2.70–3.40 GHz 带通
iq = prog.acquire(soc, rounds=1, progress=False)
i, q = iq[0][0]                        # 第 0 个读出、第 0 个窗口：200 次重复的平均
print(np.hypot(i, q))
```

`acquire` 为每个读出窗口只返回一对 I、Q 值（同相和正交分量），而不是逐点波形。本例先对窗口内的采样点求平均，再对 200 次重复求平均，结果的单位是 ADC 码。

**应该看到**：按上面的接线和衰减设置，幅度约 1210。换了衰减或电缆后，读数会跟着变化。

(quickstart-trace)=
## 第三步：看时间波形

换用另一个采集方法，就能拿到窗口里每个采样点的 I、Q 值。本例每个窗口约有 307 个点，重复 200 次的总点数超过了 4096 点的波形缓冲，所以要把 `reps` 改成 1。继续沿用第二步的接线和 `Loopback` 类：

```python
prog1 = Loopback(soccfg, reps=1, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
iq = prog1.acquire_decimated(soc, rounds=1, progress=False)[0]     # 形状 (点数, 2)
t = prog1.get_time_axis(ro_index=0)                                # µs
amp = np.hypot(iq[:, 0], iq[:, 1])
print(len(t), (t[1] - t[0]) * 1e3, amp.mean(), amp.std())         # 点数、点间隔（ns）、幅度的平均和起伏
```

**应该看到**：一共 307 个点，相邻两点间隔 3.26 ns，幅度均值约 1210，各点之间的标准差约 80。`t` 的零点就是窗口打开的时刻。用 matplotlib 画出 `amp` 随 `t` 变化的曲线，就能直接看到波形。如果想看到脉冲的前后沿，可以把程序里的窗口加长并提前打开，具体做法见[找回路延时](#tutorial-cavity-latency)。

(quickstart-stop)=
## 第四步：关闭输出

程序播完后，发生器会自动回到零输出，但周期模式的脉冲除外，它会一直输出。做完实验后，或者遇到无限循环、程序半途出错的情况，按下面三步收尾：

```python
soc.stop_tproc()                       # 停止处理器
soc.reset_gens()                       # 给每个发生器播一个零幅度脉冲，输出回到零
for gen in (4, 5):                     # 用过的射频发生器：衰减器停在最大
    soc.rfb_set_gen_rf(gen, 31.75, 31.75)
```

:::{admonition} 自己启动处理器之前先复位
:class: warning

用 `soc.start_tproc()` 自己启动程序前，先调用 `soc.tproc.reset()`。不复位的话，约三分之一的启动会让所有通道的时间一起偏移几十纳秒。`acquire` 和 `run_rounds` 已经包含了这一步。
:::

## 接下来

- 到[软件概览](#software)了解程序结构和时间的算法。
- 在[教程](#tutorials)中查看完整示例。
- 到[编程接口](#api)查每个方法的参数。
