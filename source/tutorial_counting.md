# 光子计数

这个教程在每个序列周期里开两个计数窗口（信号和参考），累计很多个周期，得到两个窗口的总计数和对比度。探测器每检测到一个光子输出一个电脉冲，接 DC in 0。

## 接线

| 信号 | 端口 | 通道 |
|---|---|---|
| 探测器的脉冲输出 | DC in 0 | readout 10 |
| 激光门 | DC out 1 | gen 13 |

没有探测器时，把 DC out 0（gen 12）接到 DC in 0，用[边沿计数的示例](#counting-edge)产生测试脉冲。

:::{admonition} 接探测器之前先确认电平
:class: danger

本手册没有 DC In 最大允许输入电平的数据。接之前查射频板的硬件文档，按探测器在实际负载下的脉冲峰值（包括过冲）核对，必要时加衰减。手册的例子用的是 0.19 V 的脉冲，这不是输入上限。
:::

(tutorial-counting-look)=
## 第一步：看脉冲，定阈值

先用波形模式看探测器的脉冲有多高、多宽，基线噪声多大。下面的程序只开一个 10 µs 的窗口，不发脉冲。接上探测器后多取几次，直到波形里有一个完整的脉冲和一段没有脉冲的基线。没有捕到脉冲的波形不能用来定阈值。用回环线测试时，改用[边沿计数的示例](#counting-edge)，它自己发测试脉冲。

```{literalinclude} ../examples/look.py
:language: python
:caption: examples/look.py
```

```python
soc.rfb_set_ro_dc(10, 0.0)                    # 输入增益 0 dB；信号小就加大（最大 26 dB）
trace = prog.acquire_decimated(soc, rounds=1, progress=False)[0][:, 0]     # I 列，码值
```

从波形读出三个数：基线、脉冲高度、噪声（均方根）。然后取：

| 阈值 | 取值 | 不要 |
|---|---|---|
| `high_threshold` | 基线 + 脉冲高度的 50 % | 比基线高出不到脉冲高度的 10 %（会把振铃数进去）；比基线高出不到 5 倍噪声（会误计数） |
| `low_threshold` | 基线 + 脉冲高度的 25 % | 高于 `high_threshold` |

用测试脉冲时的典型值：基线 −81 码，脉冲高度 2662 码，噪声 3.7 码。对应的阈值是 1250 和 585。这些是例值：换了探测器、端接或增益后，按你自己的波形重新算，填进程序的 `cfg["high"]` 和 `cfg["low"]`。

(tutorial-counting-program)=
## 第二步：两个窗口的计数程序

```{literalinclude} ../examples/signal_reference.py
:language: python
:caption: examples/signal_reference.py
```

- `delay` 是计数窗口相对激光门命令晚开的时间（µs），应等于光路、探测器、电缆和设备内部延时之和。用回环线时是 0.452 µs；接了真实的光路后要重新确定。
- 窗口 1 读的是上一发末尾那段暗时间（参考段）的结果，窗口 2 读本发两次激光之间（信号段）的结果。每一轮第一发的窗口 1 前面没有微波；要严格时，把每轮第一发的窗口 1 丢掉。
- 命令按它们的 `t` 从早到晚写。加进微波脉冲后，检查它们落在上一次激光关闭之后、下一次激光打开之前；放不下就加大 `block`。
- `final_delay=None, final_wait=0`：重复之间不插入额外的等待，一次重复的长度就是 `2 × block`。

(tutorial-counting-read)=
## 第三步：分轮运行，取回计数

一轮最多 4095 次重复（缓冲区 8191 个值，每次重复 2 个）。每轮结束后用 `read_accumulated` 取回每个窗口的计数：

```python
import numpy as np
from readback import read_accumulated         # 手册的辅助模块，见“安装与连接”

REPS = 4000                                   # 和构造程序时的 reps 相同
total = np.zeros(2, dtype=np.int64)
for _ in range(250):                          # 250 轮 × 4000 次 = 一百万次
    prog.acquire(soc, rounds=1, progress=False)
    counts = read_accumulated(soc, 10, REPS * 2)[:, 0]
    total += counts.reshape(REPS, 2).sum(axis=0)

reference, signal = total                     # 窗口 1 是参考，窗口 2 是信号
contrast = (signal - reference) / (signal + reference)     # 两个窗口都没有计数时分母为零：先检查阈值和窗口
```

:::{admonition} 不要用 acquire 的返回值做计数
:class: warning

`acquire` 自己返回的数据里约每 800 个值有一个被相邻的值替换。每次重复有两个窗口时，替换进来的值来自另一个窗口，信号和参考会互相混入。`read_accumulated` 没有这个问题。原因见[取每一发的数据](#acquire-raw)。
:::

**速度**：本例每次重复 32 µs，一百万次重复的序列运行时间是 32 s，另加每轮读取数据的时间。

(tutorial-counting-live)=
## 实时看计数率

对光、找样品时需要一条不间断的计数率曲线。用[连续读出](#stream)：窗口一个接一个（相邻窗口之间有 13 ns 不计数），电脑在程序运行期间分批读取数据。

(tutorial-counting-limits)=
## 限制

| 限制 | 说明 |
|---|---|
| 最窄的脉冲 | 能准确计数的最窄脉冲是 7 ns（典型值）。读出通道每 3.26 ns 一个采样点，更窄的脉冲可能漏计 |
| 脉冲间隔 | 两个脉冲之间相隔 7 ns 以上、信号回到低阈值以下时能分开；更密的脉冲会漏计 |
| 荧光随时间的波形 | 边沿计数只给窗口内的总数。要波形就逐点移动窗口位置，或用[时间标记模块](#counting-tagger) |
| 板上累加 | 处理器读不到 readout 10 的结果，计数只能由电脑取回后累加 |
