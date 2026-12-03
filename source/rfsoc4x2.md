# RFSoC 4x2

手册其余部分介绍的是 ZCU216。QICK 也支持 Real Digital 的 RFSoC 4x2。这块板卡成本低得多，通道也更少，但处理器和发生器共用同一个时钟，因此只要在程序开头执行一次相位复位，每次加载后的载波相位就会保持一致。本章说明在 4x2 上使用 QICK 时与 ZCU216 不同的地方。编程方式、脉冲定义和数据采集都与手册其余部分相同，这里只说明差异。

(rfsoc4x2-compare)=
## 和 ZCU216 的比较

| | ZCU216 + 射频板 v2 | RFSoC 4x2 |
|---|---|---|
| 芯片 | XCZU49DR | XCZU48DR |
| 射频输出 | 4 路 RF out，带衰减器和滤波器，另有 4 路 DC out | 2 路（DAC A、DAC B），经巴伦交流耦合，没有衰减器 |
| 输入 | 2 路 RF in，2 路 DC in | 4 路（ADC A–D），经巴伦交流耦合 |
| DAC 采样率 | 9.58 GS/s（RF out） | 7.86432 GS/s |
| ADC 采样率 | 2.4576 GS/s（RF in） | 4.42368 GS/s |
| 处理器时间步进 | 2.325 ns（430.08 MHz） | 2.035 ns（491.52 MHz） |
| 发生器时钟 | 599.04 MHz，和处理器不同 | 491.52 MHz，和处理器相同 |
| 数字管脚 | 4 个（管脚 0–3） | 8 个 PMOD 管脚（0–7），3.3 V 逻辑 |
| 多次加载之间的相位 | 需要相位对齐模块和前导，见[相位重复性](#phase) | 在程序开头执行一次相位复位，无需对齐模块，见[载波相位](#rfsoc4x2-phase) |

4x2 没有直流输出。手册里用 DC out 做激光门或标记的地方，在 4x2 上改用 PMOD 管脚的触发输出。

(rfsoc4x2-fw)=
## 固件

下面两个固件都用 tProc v2，在运行时加载，不改动 SD 卡上的系统镜像。

| 固件 | 内容 | 用途 |
|---|---|---|
| `qick_4x2_v2` | QICK 官方的 4x2 tProc v2 标准设计（`qick_tprocv2_4x2_standard`），按官方源码构建 | 基本功能，和官方文档一致 |
| `qick_4x2_mt` | 在上面的基础上加 4 个发生器（多频输出）和一个 64 通道滤波器组读出（多频回读），并修正了时间标记模块的一个错误 | 多频输出和多频回读 |

两个固件都不在 QICK 官方发布里。如需获取，请联系 Shihao Ru（shihao.ru@ntu.edu.sg）。`qick_4x2_mt` 附带服务程序 `serve_mt.py`。它会在板上启动 QICK 服务，并让 QICK 驱动识别新增的模块，不修改已安装的 QICK 软件包。

两个固件的处理器都是 tProc v2 修订 27。

(rfsoc4x2-channels)=
## 通道对照

| ZCU216 上的通道 | 4x2 上的通道 | 说明 |
|---|---|---|
| RF out 1（gen 5） | gen 0，DAC B | |
| RF out 0（gen 4） | gen 1，DAC A | |
| RF in 0（readout 0） | readout 1，ADC C | |
| DC in 0（readout 10） | readout 1，ADC C，频率设为 0 | 输入交流耦合，没有直流响应 |
| DC in 1（时间标记模块） | 时间标记模块，ADC A | |
| DC out（gen 12–15） | 无，改用 PMOD 管脚 0–7 | |
| 数字管脚 0–3 | PMOD 管脚 0–7 | 高电平 3.3 V |

此外还有 readout 0（ADC D）和 readout 2（ADC B，带加权缓冲区）。`qick_4x2_mt` 多出 gen 2–5 和 readout 3–10，见[多频输出](#rfsoc4x2-multitone)和[多频回读](#rfsoc4x2-pfb)。

(rfsoc4x2-port)=
## 移植手册里的示例

按下面的规则改写后，手册里的示例程序可以在 4x2 上运行。

- 按上一节的对照表更换通道号。
- 删掉所有设置衰减器和滤波器的调用（`rfb_set_gen_rf`、`rfb_set_ro_rf` 等）。4x2 没有射频板。
- 原程序里用 DC out 输出门控和标记的地方，改用 `trigger(pins=[...], t=..., width=...)`。
- 将[相位对齐前导](#phase-preamble)替换为程序开头的一次相位复位（见[载波相位](#rfsoc4x2-phase)）。4x2 固件不包含相位对齐模块。
- 时间都按 2.035 ns 的处理器周期量化，脉冲长度按 2.035 ns 的发生器周期量化。

下面是一个最简单的程序。它在开头对 DAC B 执行一次相位复位，随后在 DAC B 上播放一个微波脉冲，在 PMOD 管脚 0 上输出 3 µs 的门控，在 PMOD 管脚 1 上输出同步脉冲。

```python
from qick.asm_v2 import AveragerProgramV2

MW = 0          # gen 0，DAC B
GATE_PIN = 0    # PMOD 管脚 0
SYNC_PIN = 1    # PMOD 管脚 1


class OnePulse(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=MW, nqz=1)
        self.add_pulse(ch=MW, name="rst", style="const", freq=2870.0, phase=0.0, gain=0.0, length=0.01, phrst=1)
        self.add_pulse(ch=MW, name="mw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.1)
        self.pulse(ch=MW, name="rst", t=0.0)   # 零幅度脉冲，复位一次载波相位
        self.delay(1.0)

    def _body(self, cfg):
        self.trigger(pins=[SYNC_PIN], t=0.0, width=0.02)
        self.trigger(pins=[GATE_PIN], t=0.0, width=3.0)
        self.pulse(ch=MW, name="mw", t=5.0)


prog = OnePulse(soccfg, reps=1000, final_delay=10.0)
```

在 `qick_4x2_v2` 上，手册里的[多频输出](#multitone)和[滤波器组读出](#specs-pfb)两部分没有对应的硬件。`qick_4x2_mt` 有这两种功能，但用法和 ZCU216 不同，见下面两节。

(rfsoc4x2-phase)=
## 载波相位

在 ZCU216 上，处理器和发生器使用不同的时钟，命令落在哪个发生器周期取决于两个时钟的相对位置。因此，即使在程序开头执行了相位复位，每次加载后的载波相位仍可能不同，需要借助[相位对齐](#phase)。在 4x2 上，两者共用同一个 491.52 MHz 时钟，不存在这个问题，但仍需要执行一次相位复位。

发生器内部的振荡器从固件加载起就持续运行，程序启动时刻与它没有固定关系。若不复位，每次加载后载波相对脉冲包络的相位都是随机的，20 次加载的均方根约为 100°。在程序开头为用到的每个发生器各播放一个零幅度的 `phrst=1` 脉冲，后续脉冲均不带 `phrst`，每次加载后的载波相位就会一致。带有 `phrst` 的脉冲会丢失设定的相位（见[脉冲样式](#generators-styles)）。上一节的示例就是这样做的。

- 在开头执行一次相位复位后，20 次加载测得载波相对脉冲包络的相位均方根在 1 GHz 时为 0.47°，在 2.87 GHz 时为 1.35°（`qick_4x2_mt`，用示波器测量）。
- 脉冲起点不会出现一个发生器周期的抖动。
- 除这一次相位复位外，不需要对齐模块、前导或校准。

(rfsoc4x2-timing)=
## 输出时刻

在同一个处理器时间写出的 PMOD 触发和发生器脉冲，并不同时到达板子的接口。DAC B 的脉冲比 PMOD 触发晚出来。

| 固件 | DAC B 相对 PMOD 管脚 0 的延时 |
|---|---|
| `qick_4x2_v2` | 101.3 ns |
| `qick_4x2_mt` | 114.1 ns |

用 PMOD 管脚做激光门时，要让微波和门控按设计的间隔到达样品，就要把微波脉冲在程序里提前这段时间。`qick_4x2_mt` 的两路 DAC 输出都比 `qick_4x2_v2` 晚 12.2 ns，这是求和电路多出的 6 个发生器周期。

(rfsoc4x2-clock)=
## 参考时钟

4x2 默认用板载参考时钟。我们测过的板子比一台示波器的时基慢 9.3 ppm。这对单次脉冲没有影响，但在长序列里会积累成可观的相位差，比如 2.87 GHz 时频率差 26.7 kHz，6.4 µs 后相位差 62°。和其他设备直接比较时间或频率时，要么把这个偏差算进去，要么让两边用同一个参考时钟。

(rfsoc4x2-multitone)=
## 多频输出

`qick_4x2_mt` 有 4 个额外发生器（gen 2–5）。它们没有自己的 DAC，输出按路由字数字相加到 gen 0（DAC B）或 gen 1（DAC A）上。声明、定义和播放方法都和其他发生器相同。

路由字写入处理器的数据口 0，每个额外发生器占 2 位，gen 2 占第 1:0 位，gen 3 占第 3:2 位，依此类推。在 `_initialize` 开头写入路由字，再把时间基准后移 1 µs，让它在第一个脉冲之前生效。程序每次启动，路由字都回到 0。

| 取值 | 加到 |
|---|---|
| 0 | DAC B，复位后的默认值 |
| 1 | DAC A |
| 2 | 两路 DAC 都加 |
| 3 | 都不加 |

```python
route = 1 | (1 << 2) | (1 << 4) | (1 << 6)        # gen 2–5 都加到 DAC A
self.asm_inst({"CMD": "DPORT_WR", "DST": "0", "SRC": "imm", "DATA": str(route), "TIME": "@0"})
self.delay(1.0)
```

和 ZCU216 的多频固件相比，有下面几点不同。

- 一个额外发生器可以同时加到两路 DAC 上（取值 2）。
- 发给额外发生器和 gen 0、gen 1 的命令同时到达。写在同一时刻的脉冲同时开始，相差不到 0.33 ns，载波相位相差不到 0.1°，不需要像 ZCU216 那样多写 2 个处理器周期。
- 额外发生器的包络存储只有 gen 0、gen 1 的一半，共 32768 个采样点，在 7.86 GS/s 下为 4.17 µs。同一个发生器上所有脉冲的包络共用这块存储。包络超出时，QICK 到加载时才报错。

多个脉冲叠加在同一路 DAC 上时，增益之和不要超过 1。超过满量程时会限幅。

(rfsoc4x2-pfb)=
## 多频回读

`qick_4x2_mt` 把 ADC C 的数据复制一份，先按 1658.88 MHz 数字下变频、抽取 4 倍，再送进一个 64 通道的滤波器组。滤波器组的通道间隔为 17.28 MHz，8 个输出分别是 readout 3–10。每个输出各有自己的数控振荡器、累加缓冲区和波形缓冲。readout 1 仍然直接读 ADC C，不受影响。

- 可用频段在第一奈奎斯特区为约 1219–2099 MHz，在第二奈奎斯特区为约 2325–3205 MHz。
- 滤波器组读出的频率在 `declare_readout(ch, length, freq, gen_ch)` 里设置，不用 `add_readoutconfig`。
- 每个滤波器组读出的数控振荡器相位在一次固件加载内固定，重新加载固件后会变化。
- 滤波器组读出比 readout 1 多 0.6 µs 延时。从 DAC A 发出到读出看到脉冲，readout 1 为 0.33 µs，滤波器组读出为 0.93 µs。

```python
PFB = list(soccfg["multitone_readouts"])           # [3, 4, ..., 10]
freqs = [1800.0, 1850.0, 1900.0, 1950.0, 2000.0]
for ro, f in zip(PFB, freqs):
    self.declare_readout(ch=ro, length=1.0, freq=f, gen_ch=1)
```

(rfsoc4x2-tagger)=
## 时间标记模块

QICK 官方的时间标记模块有一个错误。插值位设为偶数时，每 8 个时间标记里有一个晚一个字，见[关于插值位](#counting-tagger)。`qick_4x2_mt` 修正了这个错误，用偶数插值位时不需要做修正。不过插值位反映的仍然是脉冲高度而不是时间，所以仍然建议设 `interp=0`。

`qick_4x2_v2` 使用官方的时间标记模块，要按[关于插值位](#counting-tagger)里的方法修正。

(rfsoc4x2-specs)=
## 技术指标

| 项目 | `qick_4x2_v2` | `qick_4x2_mt` |
|---|---|---|
| 多次加载间载波相对脉冲包络的相位，均方根（20 次，1 GHz / 2.87 GHz，开头一次相位复位） | 未测 | 0.47° / 1.35°，不复位时约 100° |
| DAC B 相对 PMOD 管脚 0 的延时 | 101.3 ns | 114.1 ns |
| 回路延时，DAC A 经 30 dB 到 ADC C，readout 1 | 0.33 µs | 0.33 µs |
| 回路延时，滤波器组读出 | | 0.93 µs |
| PMOD 管脚高电平 | 3.26 V | 3.26 V |
| 五个频率同时输出时，每个频率的幅度和单独输出之比 | | 0.993–1.002（DAC B，示波器） |
| 额外发生器的相位步进误差 | | 1.78° rms（示波器），0.03–0.09° rms（回读） |
| 额外发生器的增益线性度，偏离直线 | | 满量程的 0.30–0.37 % 以内 |
| 两个发生器同频反相相加的残余 | | −67 dB |
| 滤波器组通道串扰，最差 / 中位数 | | −54 dB / −60 dB |
| 时间标记抖动 | | 8 ps rms |

(rfsoc4x2-limits)=
## 注意事项

- 所有输入输出都经巴伦交流耦合。长脉冲的平顶会下垂，也测不到直流电平。用边沿计数时，阈值要按交流耦合后的脉冲波形设定 <span class="st lib">试验性</span>。
- `qick_4x2_mt` 必须配合 `serve_mt.py` 使用。用 QICK 自带的服务程序加载会失败。
- 换用另一个固件后，程序里写死的门控和微波时间补偿要按[输出时刻](#rfsoc4x2-timing)里的表重新设置。
