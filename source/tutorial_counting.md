# 光子计数

本教程在每个序列周期内开两个计数窗口（信号和参考），累计多个周期，得到两个窗口的总计数和对比度。探测器每检测到一个光子就输出一个电脉冲，接至 DC in 0。

## 接线

| 信号 | 端口 | 通道 |
|---|---|---|
| 探测器脉冲输出 | DC in 0 | readout 10 |
| 激光门 | DC out 1 | gen 13 |

没有探测器时，把 DC out 0（gen 12）接到 DC in 0，用[边沿计数的示例](#counting-edge)产生测试脉冲。

:::{admonition} 接探测器之前先确认电平
:class: danger

本手册没有提供 DC In 的最大允许输入电平数据。接之前先查射频板硬件文档，按探测器在实际负载下的脉冲峰值（含过冲）核对，必要时加衰减。手册示例用的是 0.19 V 脉冲，这不是输入上限。
:::

(tutorial-counting-look)=
## 第一步：看脉冲，定阈值

先用波形模式查看探测器脉冲有多高、多宽，以及基线噪声有多大。下面的程序只开一个 10 µs 窗口，不发脉冲。接上探测器后多采集几次，直到波形里包含一个完整脉冲和一段无脉冲基线。没有捕到脉冲的波形不能用来定阈值。用回环线测试时，改用[边沿计数的示例](#counting-edge)，它会自行发出测试脉冲。

```{literalinclude} ../examples/look.py
:language: python
:caption: examples/look.py
```

```python
soc.rfb_set_ro_dc(10, 0.0)                    # 输入增益 0 dB；信号小就加大（最大 26 dB）
trace = prog.acquire_decimated(soc, rounds=1, progress=False)[0][:, 0]     # I 列，码值
```

从波形读出基线、脉冲高度和噪声（均方根），再按表取阈值：

| 阈值 | 取值 | 不要 |
|---|---|---|
| `high_threshold` | 基线 + 脉冲高度的 50 % | 高于基线不到脉冲高度的 10 %（会把振铃数进去），或不到 5 倍噪声（会误计数） |
| `low_threshold` | 基线 + 脉冲高度的 25 % | 高于 `high_threshold` |

使用测试脉冲时，典型值为基线 −81 码、脉冲高度 2662 码、噪声 3.7 码，对应的阈值是 1250 和 585。这些是示例值。换了探测器、端接或增益后，按实测波形重新计算，填入程序的 `cfg["high"]` 和 `cfg["low"]`。

(tutorial-counting-program)=
## 第二步：两个窗口的计数程序

```{literalinclude} ../examples/signal_reference.py
:language: python
:caption: examples/signal_reference.py
```

- `delay` 是计数窗口相对激光门命令延迟开启的时间（单位 µs），应等于光路、探测器、电缆和设备内部延时之和。用回环线时该值为 0.452 µs，接上真实光路后要重新确定。
- 窗口 1 统计上一发末尾暗时间（参考段）的计数，窗口 2 统计本发两次激光之间（信号段）的计数。每轮第一发的窗口 1 前面没有微波，需要严格对比时，把这一发窗口 1 的计数丢掉。
- 命令按 `t` 从早到晚的顺序写。加入微波脉冲后，检查它们是否落在上一次激光关闭之后、下一次激光打开之前。放不下就加大 `block`。
- 设置 `final_delay=None, final_wait=0` 时，重复之间不插入额外等待，一次重复的长度就是 `2 × block`。

(tutorial-counting-read)=
## 第三步：分轮运行，取回计数

一轮最多 4095 次重复，因为缓冲区有 8191 个值，每次重复占 2 个。每轮结束后用 `read_accumulated` 取回各窗口的计数：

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

`acquire` 直接返回的数据里，约每 800 个值就有一个会变成相邻的值。每次重复有两个窗口时，替换进来的值来自另一个窗口，信号和参考会互相混入。`read_accumulated` 没有这个问题，原因见[取每一发的数据](#acquire-raw)。
:::

本例每次重复耗时 32 µs，一百万次重复的序列运行时间是 32 s，另加每轮读取数据的时间。

(tutorial-counting-live)=
## 实时看计数率

对光或寻找样品时，需要一条不间断的计数率曲线。用[连续读出](#stream)时，窗口会一个接一个开启，相邻窗口之间有 13 ns 不计数，电脑在程序运行期间分批读取数据。

(tutorial-counting-limits)=
## 限制

| 限制 | 说明 |
|---|---|
| 最窄脉冲 | 能准确计数的最窄脉冲典型值为 7 ns。读出通道每 3.26 ns 采样一次，更窄的脉冲可能漏计 |
| 脉冲间隔 | 两个脉冲相隔 7 ns 以上且信号回到低阈值以下时能分开，更密的脉冲会漏计 |
| 荧光随时间的波形 | 边沿计数只给出窗口内的总数。要获得波形，可逐点移动窗口位置，或用[时间标记模块](#counting-tagger) |
| 板上累加 | 处理器读不到 readout 10 的结果，计数只能由电脑取回后累加 |
