# 产品概览

<p class="lead">一台用 Python 编程的脉冲发生和采集仪器：微波脉冲、直流门控、数字同步和信号读出由同一个处理器调度，所有通道的命令排在同一条时间轴上。</p>

(overview-parts)=
## 组成

<figure class="blockfig">
<svg viewBox="0 0 820 324" role="img" aria-label="电脑通过以太网调用机箱里的 qick-server；时序处理器向发生器、数字输出和读出通道发出带时间戳的命令；读出数据经 qick-server 返回电脑。" xmlns="http://www.w3.org/2000/svg" font-size="13" fill="none" stroke="currentColor">
<defs><marker id="ov-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor" stroke="none"/></marker></defs>
<rect x="188" y="8" width="512" height="308" rx="4" stroke-dasharray="5 4"/>
<rect x="8" y="118" width="130" height="80" rx="3"/>
<rect x="200" y="118" width="120" height="80" rx="3"/>
<rect x="340" y="118" width="125" height="80" rx="3" stroke="#2980b9" stroke-width="2"/>
<rect x="530" y="30" width="150" height="40" rx="3"/>
<rect x="530" y="84" width="150" height="40" rx="3"/>
<rect x="530" y="138" width="150" height="40" rx="3"/>
<rect x="530" y="192" width="150" height="100" rx="3"/>
<line x1="530" y1="242" x2="680" y2="242"/>
<line x1="138" y1="158" x2="200" y2="158" marker-start="url(#ov-arrow)" marker-end="url(#ov-arrow)"/>
<line x1="320" y1="158" x2="340" y2="158" marker-end="url(#ov-arrow)"/>
<line x1="465" y1="158" x2="530" y2="158" marker-end="url(#ov-arrow)"/>
<line x1="500" y1="50" x2="500" y2="217"/>
<line x1="500" y1="50" x2="530" y2="50" marker-end="url(#ov-arrow)"/>
<line x1="500" y1="104" x2="530" y2="104" marker-end="url(#ov-arrow)"/>
<line x1="500" y1="217" x2="530" y2="217" marker-end="url(#ov-arrow)"/>
<path d="M605 292V306H260V198" stroke-dasharray="4 3" marker-end="url(#ov-arrow)"/>
<line x1="680" y1="50" x2="730" y2="50" marker-end="url(#ov-arrow)"/>
<line x1="680" y1="104" x2="730" y2="104" marker-end="url(#ov-arrow)"/>
<line x1="680" y1="158" x2="730" y2="158" marker-end="url(#ov-arrow)"/>
<line x1="730" y1="217" x2="680" y2="217" marker-end="url(#ov-arrow)"/>
<line x1="730" y1="267" x2="680" y2="267" marker-end="url(#ov-arrow)"/>
<g stroke="none" fill="currentColor" text-anchor="middle">
<text x="200" y="27" text-anchor="start">机箱（ZCU216 + 射频板）</text>
<text x="73" y="154">电脑</text><text x="73" y="172" font-size="11">Python + QICK 库</text>
<text x="169" y="150" font-size="11">以太网</text>
<text x="260" y="154">qick-server</text><text x="260" y="172" font-size="11">板上的服务程序</text>
<text x="402" y="154">时序处理器 tProc</text><text x="402" y="172" font-size="11">2.3 ns 时间格点</text>
<text x="482" y="151" font-size="11">命令</text>
<text x="605" y="55">射频发生器 gen 4–7</text>
<text x="605" y="109">直流发生器 gen 12–15</text>
<text x="605" y="163">数字输出 0–3</text>
<text x="605" y="222">读出 0、2–9</text>
<text x="605" y="272">读出 10、时间标记</text>
<text x="420" y="301" font-size="11">数据</text>
<text x="736" y="54" text-anchor="start">RF out 0–3</text>
<text x="736" y="108" text-anchor="start">DC out 0–3</text>
<text x="736" y="162" text-anchor="start">SPARE 0–3</text>
<text x="736" y="221" text-anchor="start">RF in 0–1</text>
<text x="736" y="271" text-anchor="start">DC in 0–1</text>
</g>
</svg>
<figcaption>电脑上的 Python 程序描述脉冲序列，经以太网交给板上的 qick-server。时序处理器按时间表向发生器、数字输出和读出通道发命令；读出结果存在板上的缓冲区里，再由 qick-server 传回电脑（虚线）。</figcaption>
</figure>

- **电脑端**：你写的 Python 程序和 QICK 库。程序在电脑上编译；有了设备配置 `soccfg`，编译时不需要连着设备。
- **qick-server**：运行在板子上的服务程序。电脑通过它加载和启动程序、读数据、设置射频板。
- **时序处理器（tProc）**：按顺序执行程序，把带时间戳的命令发给各通道。它有循环和条件跳转，长序列和参数扫描可以在板上完成。
- **发生器和读出通道**：把命令变成 DAC 输出，或在指定的时间窗口内采集 ADC 信号。
- **射频板**：每个端口的模拟前端，包括衰减器、滤波器和放大器，由程序设置。

(overview-features)=
## 功能和主要指标

### 输出

| 功能 | 端口 | 主要指标 |
|---|---|---|
| [射频脉冲](#generators) | RF out 0–3 | 9.58 GS/s 直接合成；每个脉冲独立设定频率、相位、幅度；最短 5 ns；100 MHz–4 GHz 有可用输出 |
| [直流和低频输出](#generators-int4) | DC out 0–3 | 直流电平或 860 MHz 以下的载波；最短 7 ns；满幅约 0.25 V（50 Ω） |
| [任意包络](#generators-envelopes) | 两种输出 | 高斯、升余弦、三角、DRAG、平顶、自定义 |
| [数字输出](#tproc-pins) | SPARE 0–3 | 1.8 V，时间分辨率 2.3 ns |
| [加载程序后相位可重复](#phase) | RF out、DC out | 使用相位对齐时，多次加载程序之间相位的均方根离散小于 1°（2.87 GHz） |

### 采集

| 功能 | 端口 | 主要指标 |
|---|---|---|
| [IQ 积分读出](#readouts-accumulated) | RF in 0 | 每个窗口一个 I、Q 值；窗口位置和长度由程序定 |
| [IQ 时间波形](#readouts-decimated) | RF in 0、DC in 0 | 307.2 MS/s，一次最长 13.3 µs |
| [边沿计数](#counting) | DC in 0 | 每个窗口内的脉冲个数，用于光子计数；可分辨间隔 7 ns 的脉冲 |
| [连续读出](#stream) | RF in 0、DC in 0 | 一个接一个的窗口（相邻窗口之间有 13 ns 的间隙），边运行边读取数据；长时间运行时不丢数的速率可达 20 万窗口/秒 |
| [长记录](#buffers-ddr4) | RF in 0、DC in 0 | 307.2 MS/s 连续记录，最长 3.5 s |
| [全速率记录](#buffers-mr) | RF in 0、DC in 0 | 2457.6 MS/s，3.33 µs |

### 程序控制

| 功能 | 主要指标 |
|---|---|
| [循环](#tproc-loops) | 程序存储 4096 字；重复的单元写成循环，只占一份存储 |
| [板上参数扫描](#tproc-sweeps) | 频率、相位、幅度、长度、时间；可多维 |
| [按读出结果跳转](#tproc-feedback) | readout 0 的结果可在程序运行中读取并用于条件跳转 |
| [射频板设置](#rfboard) | 输出两级、输入一级衰减器，各 0–31.75 dB；可调滤波器；DC In 增益 −6 到 +26 dB |

完整的数值见[技术指标](#specs)。

(overview-status)=
## 试验性和不可用的功能

正文里有两种状态标记：

| 标记 | 含义 | 包括 |
|---|---|---|
| <span class="st lib">试验性</span> | 接口可以调用，但结果没有经过信号核对。正式使用前，先在你的接线和参数下验证 | [8 路滤波器组读出](#readouts-pfb)（RF in 1）、[时间标记模块](#counting-tagger)（DC in 1）、[外部触发启动](#tproc-external)、[偏置电压输出](#rfboard-bias)、[外参考时钟](#clocks-ref)、[寄存器和数据存储指令](#tproc-registers)、旁路以外的[滤波器](#rfboard-filter)设置 |
| <span class="st no">不可用</span> | 这版固件没有这个模块，或本手册对应的硬件配置没有装相应的子卡 | 8 路复用发生器、gen 0–3 和 gen 8–11、readout 1、加权积分、恒定 IQ 输出、跨固件重载的相位保持 |

(overview-limits)=
## 使用前要知道的三件事

- **同一个程序每加载一次，载波的相位都不同。** 要让相位在多次加载程序之间可重复，先做对齐偏移校准，并在程序开头加前导，见[相位重复性](#phase)。
- **逐发数据用手册提供的函数取回。** `acquire` 取回数据时，约每 800 个值有一个被相邻的值替换。单个窗口的多发平均几乎不受影响；逐发分析和两个窗口相减时会出错，见[取每一发的数据](#acquire-raw)。
- **本手册没有 RF In 和 DC In 最大输入电平的数据。** 接探测器或放大器之前查射频板的硬件文档，并从大衰减开始，见[机箱与端口](#hardware-cards)。

(overview-start)=
## 从哪里开始

| 你要做的事 | 读这里 |
|---|---|
| 第一次使用 | [安装与连接](#install)、[快速开始](#quickstart)、[软件概览](#software) |
| 确定信号接哪个端口 | [机箱与端口](#ports) |
| 写一个脉冲序列 | [信号发生器](#generators)、[时序处理器](#tproc)、教程[脉冲序列](#tutorial_sequence) |
| 读微波腔的透射或反射 | 教程[腔读出](#tutorial_cavity) |
| 数光子 | 教程[光子计数](#tutorial_counting)、[计数与时间标记](#counting) |
| 连续监视计数率或 IQ | [连续读出](#stream) |
| 每次加载后相位要相同 | [相位重复性](#phase) |
| 结果不对 | [故障排查](#troubleshooting) |
