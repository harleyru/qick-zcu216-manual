# 多频输出

通常一个 RF 输出由一个发生器驱动，同一时刻只输出一个频率。多频固件在 FPGA 里把四个没有子卡的全速率发生器（gen 0–3，下文称**备用发生器**）的输出数字加到 RF Out 的四个发生器（gen 4–7）上。这样，一个 RF 输出最多可以同时带五个频率，每个频率都来自一个完整的发生器，各有自己的频率、相位、增益、包络和时间。

:::{admonition} 需要多频固件
:class: note

这一页的功能需要固件 `2026-11-30_216_tprocv2r26_rfbv2_v6tile1_palign_sum_a`，获取方式和安装步骤见[固件与维护](#maintenance-multitone)。在手册其余部分对应的固件上，gen 0–3 没有输出。

下面把手册其余部分对应的固件叫**原固件**。换成多频固件后，手册其余部分的内容都照常适用，只有几个数值不同，见[和原固件的差别](#multitone-diff)。
:::

(multitone-how)=
## 工作方式

<figure class="blockfig">
<svg viewBox="0 0 820 250" role="img" aria-label="备用发生器 gen 0–3 的采样送进求和模块，按路由字加到 RF 发生器 gen 4–7 的输出上，再经 DAC 从 RF out 0–3 输出。" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="1.3" font-size="13">
<defs><marker id="mt-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor" stroke="none"/></marker></defs>
<rect x="20" y="20" width="170" height="44" rx="3"/>
<rect x="20" y="186" width="170" height="44" rx="3"/>
<rect x="300" y="98" width="210" height="54" rx="3" stroke="#2980b9" stroke-width="2"/>
<circle cx="405" cy="208" r="15" stroke="#2980b9" stroke-width="2"/>
<rect x="500" y="186" width="130" height="44" rx="3"/>
<path d="M190 42H405V98" marker-end="url(#mt-arrow)"/>
<line x1="405" y1="152" x2="405" y2="191" marker-end="url(#mt-arrow)"/>
<line x1="190" y1="208" x2="388" y2="208" marker-end="url(#mt-arrow)"/>
<line x1="420" y1="208" x2="498" y2="208" marker-end="url(#mt-arrow)"/>
<line x1="630" y1="208" x2="700" y2="208" marker-end="url(#mt-arrow)"/>
<line x1="700" y1="125" x2="512" y2="125" marker-end="url(#mt-arrow)"/>
<g stroke="none" fill="currentColor" text-anchor="middle">
<text x="105" y="39">备用发生器 gen 0–3</text><text x="105" y="56" font-size="11">没有自己的输出端口</text>
<text x="105" y="205">RF 发生器 gen 4–7</text><text x="105" y="222" font-size="11">每个 RF 输出一个</text>
<text x="405" y="121">求和模块</text><text x="405" y="139" font-size="11">按路由字选择，相加，限幅</text>
<text x="405" y="213" font-size="16">+</text>
<text x="565" y="213">DAC</text>
<text x="708" y="213" text-anchor="start">RF out 0–3</text>
<text x="708" y="121" text-anchor="start" font-size="11">路由字</text><text x="708" y="136" text-anchor="start" font-size="11">（处理器数据口）</text>
</g>
</svg>
<figcaption>备用发生器的采样按路由字加到某一个 RF 发生器的采样上，相加的结果送同一个 DAC。相加在 9.58 GS/s 的全速率上逐点进行。</figcaption>
</figure>

- 备用发生器的声明、脉冲定义和播放都和其他发生器完全一样，脉冲从路由字指定的 RF 输出发出。
- 没在播放的发生器输出为零，无论路由到哪里都不产生信号。
- 信号先相加，再经过 RF 输出的衰减器和滤波器，所以衰减和滤波会对几个频率同时起作用。

(multitone-use)=
## 使用步骤

1. **写路由字。** 在 `_initialize` 的开头用一条指令把路由字写到处理器的数据口，然后把时间基准后移 1 µs，让它在第一个脉冲之前生效。
2. **声明并定义。** 对备用发生器调用 `declare_gen` 和 `add_pulse`，写法和 gen 4–7 相同，不传 `mixer_freq`。
3. **播放。** 用 `pulse(ch=..., name=..., t=...)`。要和 gen 4 的脉冲同时开始时，备用发生器的时间多写 2 个处理器周期，见[时间和相位](#multitone-timing)。

```{literalinclude} ../examples/multitone.py
:language: python
:caption: examples/multitone.py
```

**应该看到**：RF out 0 上同时有 2870 MHz 和 2890 MHz 两个频率，幅度相同。`acquire` 返回的是读出频率 2870 MHz 处的幅度，另一个频率相差 20 MHz，在 1 µs 的窗口里平均掉了。要同时看到两个频率，可以用 `acquire_decimated` 采集时间波形再算频谱，会看到相隔 20 MHz、高度相同的两条谱线，也可以把 RF out 0 直接接到频谱仪上。

(multitone-route)=
## 路由字

路由字是 8 位，每个备用发生器占 2 位，取值指定它加到哪一个 RF 输出：

| 位 | 备用发生器 | 取值 0 / 1 / 2 / 3 |
|---|---|---|
| 1:0 | gen 0 | 加到 RF out 0 / 1 / 2 / 3（对应 gen 4 / 5 / 6 / 7） |
| 3:2 | gen 1 | 同上 |
| 5:4 | gen 2 | 同上 |
| 7:6 | gen 3 | 同上 |

```python
route = 0 | (0 << 2) | (1 << 4) | (1 << 6)      # gen 0、1 加到 RF out 0；gen 2、3 加到 RF out 1
self.asm_inst({"CMD": "DPORT_WR", "DST": "0", "SRC": "imm", "DATA": str(route), "TIME": "@0"})
```

- **程序每次启动，路由字都回到 0**，也就是四个备用发生器都加到 RF out 0。要用别的路由，每个程序都要自己写。
- 路由字在脉冲播放期间必须保持不变。在程序开头写一次，不要在序列中间改。
- 几个备用发生器可以路由到同一个输出，但一个备用发生器只能去一个输出。
- 路由到 RF out 1–3 为<span class="st lib">试验性</span>功能。已经确认路由到别的输出后信号会从 RF out 0 上消失，但是否会出现在 RF out 1–3 上还没有用信号实测过。

(multitone-amplitude)=
## 幅度

- 同时播放几个脉冲时，**增益之和不要超过 1**。相加的结果超过满量程时会限幅在满量程，不会绕回，但限幅会带来失真。
- 备用发生器没有自己的衰减器和滤波器。输出电平用它所在 RF 输出的设置来调，例如路由到 RF out 0 时调用 `soc.rfb_set_gen_rf(4, att1, att2)`。不要对 gen 0–3 调用 `rfb_set_gen_rf`。
- 备用发生器和 RF 发生器经过同一个 DAC 和同一条模拟通路，相同的增益给出相同的输出幅度。

(multitone-timing)=
## 时间和相位

要和 gen 4 对齐，备用发生器得晚 2 个处理器周期播放。处理器发给 gen 4 的命令在途中会多经过一个模块，因为 gen 4 和读出通道的配置共用处理器的一个输出口，所以比发给其他发生器的命令晚到 2 个处理器周期（4.65 ns）。把两个脉冲写在同一时刻时，备用发生器的脉冲会比 gen 4 早出来约 4.65 ns。把备用发生器的时间多写 2 个周期，两者就同时开始：

```python
late = self.soccfg.cycles2us(2)                  # 2 个处理器周期
self.pulse(ch=4, name="a", t=t0)
self.pulse(ch=0, name="b", t=t0 + late)
```

备用发生器之间不需要这个修正。gen 5–7 的命令也不经过那个模块，按设计同样不需要，但这一点还没有用信号检查。

即使加上这个修正，两个脉冲之间仍可能差一个发生器时钟周期。命令从处理器时钟（430.08 MHz）进入发生器时钟（599.04 MHz）时，落在哪个发生器时钟周期取决于它在两个时钟 65.1 ns 公共周期里的位置（见[时钟与时间量化](#clocks-common)）。两组发生器各有自己的转换电路，对位置的判断略有不同。大约五分之四的情况下两个脉冲在同一个周期开始，其余情况备用发生器晚一个周期（1.669 ns）。

两个发生器之间的相位关系由相位复位决定。发生器内部的振荡器一直在运转，脉冲的相位是加在它上面的。要让两个发生器之间有确定的相位关系，给它们各播一个零幅度的 `phrst=1` 脉冲，之后的脉冲都不带 `phrst`。复位脉冲也按上面的办法错开，把备用发生器的比 gen 4 晚写 2 个处理器周期。只在程序开头复位一次时，两个发生器之间的相位关系在整个运行期间保持不变，上面说的一个周期偏差只影响各个脉冲的包络位置。

:::{admonition} 相位对齐前导和备用发生器
:class: note

[相位对齐前导](#phase-preamble)保证的是 RF 发生器在多次加载之间相位相同。备用发生器加入前导后多次加载之间的相位是否同样可重复，还没有检查 <span class="st lib">试验性</span>。
:::

(multitone-diff)=
## 和原固件的差别

多频固件上报的通道和原固件完全相同，同一个程序编译出的指令也相同。已有的程序不用改就能运行，只需注意下面几点：

| | 原固件 | 多频固件 |
|---|---|---|
| RF 输出的时刻 | — | 所有 RF 输出晚 10 ns（6 个发生器时钟周期） |
| RF out 相对 DC out 的超前 | 约 22 ns | 约 12 ns |
| 回路延时（RF out 0 → RF in 0，短电缆） | 0.441 µs | 0.451 µs |
| gen 0–3 | 没有输出 | 加到 RF 输出上，默认是 RF out 0 |
| 处理器的数据口 | 没有使用 | 路由字 |

- 程序里写死的 RF 和 DC 之间的时间补偿要减去 10 ns。
- 换固件之后照例要重新[校准对齐偏移](#phase-shift)。
- 在 gen 0–3 上播放的内容原本没有任何输出，现在会出现在 RF out 0 上。
- 如果 DAC 槽 0 以后装了子卡，gen 0–3 会同时从那块子卡和它们路由到的 RF 输出发出。

测得的指标见[技术指标](#specs-multitone)。

(multitone-limits)=
## 注意事项

- 用 RF In 观察几个频率叠加的信号时，要先把接收链路设在线性区，条件见[技术指标](#specs-readout)。否则读到的谱线高度和互调产物主要来自接收链路，见[RF 读出的幅度跳变](#trouble-rfin)。判断输出本身的线性度，最好用频谱仪或示波器直接看 RF 输出。
- 每个备用发生器的频率步进、最短脉冲、包络存储和 gen 4–7 相同，见[信号发生器](#generators-int4)。
- 四个备用发生器的包络存储是各自独立的，不占用 RF 发生器的。
