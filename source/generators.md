# 信号发生器

发生器把“在什么时刻，以什么频率、相位和幅度，播什么形状”的命令转换成 DAC 输出。这版固件里有两种可用的发生器，分别是 RF Out 上的全速率发生器（gen 4–7）和 DC Out 上的内插发生器（gen 12–15）。

(generators-steps)=
## 三步：声明、定义、播放

```python
self.declare_gen(ch=5, nqz=1)                                   # 1. 声明要用哪个发生器
self.add_pulse(ch=5, name="mw", style="const", freq=2870.0,     # 2. 定义一个有名字的脉冲
               phase=0.0, gain=0.8, length=0.1)
self.pulse(ch=5, name="mw", t=5.0)                              # 3. 在时间线上播放它
```

同一个脉冲定义可以播放任意多次。波形存储共有 1024 条，每一种不同的长度、频率、相位和幅度组合占一条。

### `declare_gen(ch, nqz=1, mixer_freq=None, ro_ch=None)`

| 参数 | 说明 |
|---|---|
| `ch` | 发生器编号 |
| `nqz` | 奈奎斯特区，1 或 2。载波低于采样率一半时用 1，在采样率一半到采样率之间用 2。选对区间输出功率更大 |
| `mixer_freq` | 数字混频器频率，单位 MHz。**gen 12–15 必须给**，直流和低频用 `0.0`。gen 4–7 没有混频器，不要给 |
| `ro_ch` | 让混频器频率与某个读出通道的频率格点对齐 |

RF 发生器的采样率是 9584.64 MS/s，所以 4792 MHz 以下用 `nqz=1`。

(generators-styles)=
## 脉冲样式

| `style` | 形状 | 必填参数 | 可选参数 |
|---|---|---|---|
| `"const"` | 矩形 | `freq`、`phase`、`gain`、`length` | `ro_ch`、`phrst`、`stdysel`、`mode` |
| `"arb"` | 任意包络 | `freq`、`phase`、`gain`、`envelope` | `ro_ch`、`phrst`、`stdysel`、`mode`、`outsel` |
| `"flat_top"` | 包络的前一半上升，中间平顶，后一半下降 | `freq`、`phase`、`gain`、`length`、`envelope` | `ro_ch`、`phrst`、`stdysel` |

| 参数 | 单位 | 说明 |
|---|---|---|
| `freq` | MHz | 载波频率，绝对值 |
| `phase` | 度 | 加在持续运转的载波相位上 |
| `gain` | −1 到 1 | 相对满量程 |
| `length` | µs | 矩形的长度，或平顶部分的长度。3 到 65535 个发生器周期 |
| `envelope` | 名称 | `add_gauss` 等定义的包络 |
| `ro_ch` | 读出编号 | 把频率取整到与该读出通道共用的格点上，做相干读出时要给 |
| `phrst` | 0 / 1 | 设为 1 时，播放脉冲会把载波相位清零。见下面的警告 |
| `stdysel` | `"zero"` / `"last"` | 脉冲结束后输出零（默认），或保持最后一个值 |
| `mode` | `"oneshot"` / `"periodic"` | 播一次（默认），或不断重复直到下一个脉冲 |
| `outsel` | `"product"` / `"dds"` / `"input"` / `"zero"` | 输出包络×载波（默认）、只有载波、只有包络、零 |

:::{admonition} 带 phrst 的脉冲会丢掉设定相位
:class: danger

`phrst=1` 的脉冲不会按设定的 `phase` 输出，带 `phrst` 的 X、Y、−X 三个脉冲相位相同。要复位相位，就单独播一个零幅度的 `phrst=1` 脉冲，后面的脉冲都不要带 `phrst`。[相位重复性](#phase)里的前导就是这样做的。
:::

(generators-envelopes)=
## 包络

```{literalinclude} ../examples/envelopes.py
:language: python
:caption: examples/envelopes.py
```

| 方法 | 形状 | 参数 |
|---|---|---|
| `add_gauss(ch, name, sigma, length, maxv=None, even_length=False)` | 高斯 | `sigma`、`length` 单位 µs |
| `add_cosine(ch, name, length, maxv=None, even_length=False)` | 升余弦 | |
| `add_triangle(ch, name, length, maxv=None, even_length=False)` | 三角 <span class="st lib">试验性</span> | |
| `add_DRAG(ch, name, sigma, length, delta, alpha=0.5, det=0, maxv=None, even_length=False)` | DRAG <span class="st lib">试验性</span> | `delta`、`det` 单位 MHz |
| `add_envelope(ch, name, idata=None, qdata=None)` | 自定义 | 数组，单位 DAC 采样点 |

- 自定义包络的长度必须是每周期采样数的整数倍（gen 4–7 为 16，gen 12–15 为 1）。幅度不能超过 `self.get_maxv(ch)`。
- `flat_top` 把包络从中间分成两半，所以包络要有偶数个周期，定义时给 `even_length=True`。
- 每个发生器的包络存储深度在 gen 4–7 上是 16384 点（1.709 µs），在 gen 12–15 上是 8192 点（19.05 µs）。所有包络依次存放，总长不能超过这个上限。库在这里不检查，超出时加载会出错。

用回环线经 RF in 0 读回波形来核对包络形状时，可参考下表：

| 包络 | 设定 | 读回的半高宽 |
|---|---|---|
| 高斯 | sigma 50 ns（理论半高宽 118 ns） | 107 ns |
| 平顶 | 平顶 400 ns + 100 ns 升余弦边 | 446 ns |
| 线性斜坡 | 200 ns | 98 ns（后一半高于半高） |

(generators-modes)=
## 一直输出：周期模式

矩形脉冲（`const`）最长 65535 个发生器周期，在 RF 上约 109 µs。带包络的脉冲受包络存储深度限制。要连续输出更久，可以用下面三种办法：

| 办法 | 写法 | 说明 |
|---|---|---|
| 周期模式 | `add_pulse(..., mode="periodic")` | 脉冲不断重复，直到同一发生器播下一个脉冲。程序结束后仍会输出 |
| 循环 | `open_loop` 里反复播放有限长的脉冲 | 脉冲可以首尾相接，见[循环](#tproc-loops) |
| 保持末值 <span class="st lib">试验性</span> | `add_pulse(..., stdysel="last")` | 脉冲结束后保持最后一个值 |

```python
self.add_pulse(ch=4, name="cw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=1.0, mode="periodic")
self.pulse(ch=4, name="cw", t=0.5)          # 从这里开始一直输出
```

要让周期模式的输出停下，在同一个发生器上播一个零幅度的单次脉冲，或者调用 `soc.reset_gens()`。调用 `soc.stop_tproc()` 停止处理器不会让它停下。

(generators-int4)=
## 两种发生器的差别

| | gen 4–7（RF Out） | gen 12–15（DC Out） |
|---|---|---|
| 类型 | 全速率 `axis_signal_gen_v6` | 4 倍内插 `axis_sg_int4_v2` |
| 包络采样率 | 9584.64 MS/s | 430.08 MS/s（内插到 6881.28 MS/s 输出） |
| 载波 | DDS 直接到 9.58 GHz | DDS ±860 MHz，再加数字混频器 |
| `declare_gen` | 不给 `mixer_freq` | 必须给 `mixer_freq` |
| 最短脉冲 | 5.0 ns | 7.0 ns |
| 所在时钟 | 599.04 MHz，自成一组 | 430.08 MHz，和处理器同一个时钟 |
| 输出直流电平 | 不能 | `freq=0.0`、`mixer_freq=0.0` |

DC Out 发生器和处理器用同一个时钟，所以输出时刻没有 RF 发生器那种一个周期的抖动，适合做激光门这类门控信号。当 DC Out 发出载波时，使用相位对齐前导后，它和 RF 发生器之间的相位在多次加载之间也是固定的，见[相位重复性](#phase-cross)。

(generators-unavailable)=
## 不可用项

| | 状态 | 原因 |
|---|---|---|
| 8 路复用发生器 | <span class="st no">不可用</span> | 这版固件里没有。要同时输出多个频率，用几个发生器在外部合路，或者换用多频固件，见[多频输出](#multitone) |
| gen 0–3、gen 8–11 | <span class="st no">不可用</span> | 对应槽位没有子卡。多频固件把 gen 0–3 加到 RF 输出上，见[多频输出](#multitone) |
| `soc.set_iq()` 恒定 IQ 输出 | <span class="st no">不可用</span> | 固件里没有这个模块 |
