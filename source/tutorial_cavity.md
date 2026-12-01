# 腔读出

本教程向微波腔（或任意二端口器件）发送探测信号，读回透射信号的幅度和相位。先用回环线代替腔把流程走通，再接实际器件。

## 接线

```text
RF out 0 (gen 4) ──► 衰减 ──► 腔 ──► (放大) ──► RF in 0 (readout 0)
```

走通流程时，用一条回环线和 45 dB 衰减器代替腔。

:::{admonition} 接放大器之前先确认电平
:class: danger

本手册未给出 RF In 的最大允许输入电平，接入前先查射频板的硬件文档。接腔和放大器时从大衰减开始（输出 31.75 + 31.75 dB，输入 31.75 dB），确认电平在允许范围内之后再逐步减小衰减。读数没到满量程（约 4840 码），或者 `acquire` 没有抛出 `ADCInterruptError`，都不能证明输入电平安全。
:::

(tutorial-cavity-latency)=
## 第一步：找回路延时

信号从输出端口传到输入端口再进入读出模块需要时间，读出窗口要推迟这段时间再打开。先测出这个延时。发一个脉冲，从 t = 0 起开一个足够长的窗口，看脉冲什么时候出现在波形中。

```{literalinclude} ../examples/latency.py
:language: python
:caption: examples/latency.py
```

```python
soc.rfb_set_gen_rf(4, 30.0, 10.0)
soc.rfb_set_ro_rf(0, 31.75)
soc.rfb_set_ro_filter(0, fc=3.05, bw=0.7, ftype="bandpass")
iq = prog.acquire_decimated(soc, rounds=1, progress=False)[0]
t = prog.get_time_axis(ro_index=0)
amp = np.hypot(iq[:, 0], iq[:, 1])
assert amp.max() > 5 * amp[:20].mean(), "窗口里没有脉冲：检查接线、衰减和窗口"
latency = t[np.argmax(amp > amp.max() / 2)] - 0.5      # µs；脉冲在 t = 0.5 播出，取前沿的半高点
```

**应该看到**：用回环线时是一个 1 µs 宽的平台，`latency` 约为 0.44 µs。接上腔和电缆后要重新测，因为延时会变化，而且前沿还带着腔的建立过程。后面的步骤都用你测到的值。

(tutorial-cavity-single)=
## 第二步：单点读出

[快速开始](#quickstart-readout)里的程序就是单点读出。它发一个 2 µs 的探测脉冲，把窗口开在脉冲中间。将示例文件中的 `LATENCY` 改为上一步测到的值并重新运行，让 `prog` 变成单点读出的程序：

```python
exec(open("examples/readout_loopback.py", encoding="utf-8").read())
iq = prog.acquire(soc, rounds=1, progress=False)[0][0]     # (I, Q)，200 次重复的平均
amplitude = np.hypot(*iq)
phase = np.degrees(np.arctan2(iq[1], iq[0]))
```

- 幅度和相位都是相对发生器的，其中相位包含电缆延时带来的固定偏置。
- 脉冲要比腔的响应时间长，窗口开在信号稳定之后。
- 定义脉冲时指定 `ro_ch=`，定义读出配置时指定 `gen_ch=`，两边的频率才会取整到同一个格点上，读回的相位才不随时间漂移。多次加载程序之间的相位重复性是另一回事，见[相位重复性](#phase)。

**应该看到**：用回环线、按上面的衰减设置时，幅度约 1210。重复运行，幅度基本不变。每次加载程序后相位都会不同，除非用了[相位对齐](#phase)。

(tutorial-cavity-sweep)=
## 第三步：扫频

让设备自己扫探测频率，发生器和读出通道的频率一起变。运行前将示例里 `cfg` 的 `latency` 改成第一步测到的值。窗口从 `latency + settle` 开始，长度为 `window`，要完全落在长度为 `pulse` 的探测脉冲之内，单位都是 µs：

```{literalinclude} ../examples/spectroscopy.py
:language: python
:caption: examples/spectroscopy.py
```

```python
iq = prog.acquire(soc, rounds=1, progress=False)[0][0]       # (点数, 2)
freqs = prog.get_pulse_param("probe", "freq", as_array=True)  # 实际的频率点，MHz
s21 = iq[:, 0] + 1j * iq[:, 1]
```

- 相位随频率线性变化的部分来自电缆延时 τ，可用 `s21 * np.exp(2j * np.pi * freqs * tau)` 去掉，其中 τ 单位为 µs，频率单位为 MHz。
- 频率步长会取整到发生器和读出通道共同的频率格点上，以 `get_pulse_param` 返回的值为准。
- 归一化时，先在不接腔的情况下用同样的频率点和设置扫一遍，作为回路频率响应的参考，再把接腔的结果逐点除以它。用回环线时，2860–2880 MHz 内幅度的变化不到 8 %。

(tutorial-cavity-time)=
## 第四步：看腔的时间响应

可以直接从波形看腔的建立和衰减：

| 时间范围 | 方法 | 时间分辨率 |
|---|---|---|
| 13 µs 以内 | `acquire_decimated` | 3.26 ns |
| 更长，最长 3.5 s | [DDR4 缓冲](#buffers-ddr4) | 3.26 ns |
| 3 µs 以内的快细节 | [MR 缓冲](#buffers-mr) | 0.41 ns |

单次波形的噪声比积分读出大得多，回环条件下每点约 110 码，而信号约 1210 码。要对 I、Q 波形做多轮平均时，先在程序开头加[相位对齐前导](#phase-preamble)，再用 `rounds` 平均。不加前导直接多轮平均会[损失幅度](#readouts-decimated)。

(tutorial-cavity-combined)=
## 第五步：和自旋控制脉冲放在一起

腔的探测信号、驱动自旋的微波和激光门可以写在同一个程序里，由同一个处理器调度：

```python
def _body(self, cfg):
    self.pulse(ch=13, name="laser", t=0.0)                   # 激光初始化
    self.pulse(ch=5, name="pi", t=15.0 + SKEW)               # 驱动自旋（gen 5），SKEW = 0.0223 µs
    self.pulse(ch=4, name="probe", t=15.2 + SKEW)            # 腔的探测信号（gen 4）
    self.trigger(ros=[0], t=15.2 + SKEW + cfg["latency"] + cfg["settle"])
```

代码里的 `t` 是命令的时刻。gen 4 和 gen 5 在同一块 RF Out 子卡上，用同一个时钟，同一时刻的命令会同时输出。相对激光门（DC out）定时的时候，两路 RF 命令都晚发 `SKEW`（约 22 ns，见[脉冲序列](#tutorial_sequence)），读出窗口的触发也跟着晚发。

(tutorial-cavity-multi)=
## 同时读多个频率

要同时读几个腔：

- 接收时，把信号接 RF in 1，使用 readout 2–9，每路设一个频率。每个通道在中心两侧 9.6 MHz 以内是平的，几个频率之间的间隔要求见[8 路滤波器组读出](#readouts-pfb)。
- 发送时，gen 4–7 各发一个频率，在外部合路，因此最多同时发出 4 个探测频率。接收的 8 路不会增加发送的频率数。
