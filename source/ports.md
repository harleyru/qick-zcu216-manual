# 机箱与端口

机箱里装有一块 ZCU216 评估板和一块射频板。射频板有 4 个 DAC 子卡槽位和 4 个 ADC 子卡槽位，每块子卡自带模拟前端。本手册介绍的配置装了 4 块子卡，各自槽位见下面的通道图。

(hardware-map)=
## 通道图

程序里用**发生器编号**（gen）和**读出编号**（readout）指定通道，不用面板上的端口编号，对应关系见下图。

<div class="slotrow-title">DAC 槽位（输出）</div>
<div class="slots">
  <div class="slot empty"><div class="pos">DAC 槽 0</div><div class="card">空</div><div>gen 0–3 在固件里，但没有子卡</div></div>
  <div class="slot"><div class="pos">DAC 槽 1</div><div class="card">RF Out</div>
    <div class="port"><span>RF out 0</span><span>gen 4</span></div>
    <div class="port"><span>RF out 1</span><span>gen 5</span></div>
    <div class="port"><span>RF out 2</span><span>gen 6</span></div>
    <div class="port"><span>RF out 3</span><span>gen 7</span></div></div>
  <div class="slot empty"><div class="pos">DAC 槽 2</div><div class="card">空</div><div>gen 8–11 在固件里，但没有子卡</div></div>
  <div class="slot"><div class="pos">DAC 槽 3</div><div class="card">DC Out</div>
    <div class="port"><span>DC out 0</span><span>gen 12</span></div>
    <div class="port"><span>DC out 1</span><span>gen 13</span></div>
    <div class="port"><span>DC out 2</span><span>gen 14</span></div>
    <div class="port"><span>DC out 3</span><span>gen 15</span></div></div>
</div>

<div class="slotrow-title">ADC 槽位（输入）</div>
<div class="slots">
  <div class="slot"><div class="pos">ADC 槽 0</div><div class="card">DC In</div>
    <div class="port"><span>DC in 0</span><span>readout 10</span></div>
    <div class="port"><span>DC in 1</span><span>时间标记模块</span></div></div>
  <div class="slot empty"><div class="pos">ADC 槽 1</div><div class="card">空</div><div>没有子卡</div></div>
  <div class="slot"><div class="pos">ADC 槽 2</div><div class="card">RF In</div>
    <div class="port"><span>RF in 0</span><span>readout 0</span></div>
    <div class="port"><span>RF in 1</span><span>readout 2–9</span></div></div>
  <div class="slot empty"><div class="pos">ADC 槽 3</div><div class="card">空</div><div>readout 1 接在这里，没有子卡</div></div>
</div>

:::{admonition} readout 1 不能用
:class: warning

固件里定义了 readout 1，但它接的 ADC 端口上没有子卡。调用它会报 "not connected to an RF signal chain"。
:::

(hardware-cards)=
## 四块子卡

| 子卡 | 通道数 | 前端 | 程序可设参数 |
|---|---|---|---|
| RF Out | 4 | 每路两级数控衰减器 + 一个可调滤波器 | 衰减 0–31.75 dB × 2，滤波器类型和频率 |
| DC Out | 4 | 直流耦合放大器 | 仅通路开关 |
| RF In | 2 | 每路一级数控衰减器 + 一个可调滤波器 | 衰减 0–31.75 dB，滤波器 |
| DC In | 2 | 可变增益放大器 | 增益 −6 到 +26 dB |

设置方法见[射频板控制](#rfboard)。

:::{admonition} 接信号源之前先确认电平
:class: danger

本手册没有 RF In 和 DC In 最大允许输入电平的数据。把探测器、放大器或其他信号源接上去之前：

- 先查阅射频板的硬件文档。
- 从大衰减开始，将 RF In 的输入衰减设为 31.75 dB、DC In 的增益设为 −6 dB，并在外部再串衰减器。
- 接入后看着读数逐步调整，慢慢减小 RF In 衰减并提高 DC In 增益。读数没到满量程、`acquire` 没有抛出 `ADCInterruptError`，都不能证明输入电平安全。

手册示例所用的输入条件见[技术指标](#specs-readout)，其中 RF in 0 的读数约 1210 码，DC in 0 的脉冲约 0.19 V。
:::

(hardware-channels)=
## 各通道的规格

| 通道 | 类型 | 采样率 | 内部时钟或抽取后的速率 | 存储深度 | 载波或读出频率 |
|---|---|---|---|---|---|
| gen 4–7（RF Out） | `axis_signal_gen_v6` | 9584.64 MS/s | 599.04 MHz | 16384 点（1.709 µs） | 32 位 DDS，步进 2.2 Hz，无数字混频器。可用输出频率见[技术指标](#specs-rf) |
| gen 12–15（DC Out） | `axis_sg_int4_v2` | 6881.28 MS/s | 430.08 MHz | 8192 点（19.05 µs） | DDS ±860.16 MHz，另有数字混频器 |
| readout 0（RF in 0） | `axis_dyn_readout_v1` | ADC 2457.6 MS/s | 抽取后 307.2 MS/s | 累加 8192 个值，波形 4096 点（13.33 µs） | 处理器指令设定 |
| readout 2–9（RF in 1） | `axis_pfb_readout_v4` | ADC 2457.6 MS/s | 每路 38.4 MS/s | 累加 8192 个值，波形 1024 点（26.67 µs） | 电脑端设定 |
| readout 10（DC in 0） | `axis_dyn_readout_v1` | ADC 2457.6 MS/s | 抽取后 307.2 MS/s | 累加 8192 个值，波形 4096 点 | 处理器指令设定，直流用 0 |
| 时间标记模块（DC in 1） | `qick_time_tagger` | ADC 2457.6 MS/s | 307.2 MHz | 4096 个时间标记 | — |

(hardware-pins)=
## 数字管脚

| 管脚 | 用途 | 程序用法 |
|---|---|---|
| SPARE0–SPARE3（1.8 V） | 通用数字输出 | `pins` 取编号 0–3，例如 `trigger(pins=[0])` |
| SPARE4（1.8 V） | 仍有输出，同时驱动相位对齐模块 | 留给[相位对齐](#phase) |
| SPARE5（1.8 V） | 外部启动输入 | `start_src="external"`，见[外部启动](#tproc-external) |

数字管脚采用 1.8 V 逻辑。将 SPARE0–SPARE4 接到外部设备输入端时，先确认对方能识别 1.8 V 高电平。把外部信号接到 SPARE5 时，也要确认信号电平不超过该输入的允许范围。电平不匹配时用电平转换器。

(hardware-bench)=
## 示例所用的接线

手册里的示例和教程使用下表中的连接，各示例开头会写明它用哪几条。射频回环线也用于[对齐偏移校准](#phase-shift)。接入微波输入、激光器调制输入或计数器等实际器件之前，先核对器件的负载、允许电平和逻辑电平。

| 端口 | 接到 | 用途 |
|---|---|---|
| RF out 0（gen 4） | 经 45 dB 衰减器到 RF in 0（readout 0） | 射频回环 |
| RF out 1（gen 5） | 示波器 CH1，或实验的微波输入 | 微波输出 |
| DC out 0（gen 12） | DC in 0（readout 10） | 直流回环 |
| DC out 1（gen 13） | 示波器 CH2，或激光器的调制输入 | 门控信号 |
| SPARE0 | 外部计数器的同步输入 | 同步 |

接回环时，输出衰减设 30 + 10 dB，输入衰减设 31.75 dB，RF In 的滤波器设为带通（`fc=3.05`、`bw=0.7`）。读数约 1210 码，大约是满量程（约 4840 码）的四分之一。输入衰减不要往小调。接收链路的增益很高，输入衰减低于 31.75 dB 时读数不和信号成正比，见[故障排查](#trouble-rfin)。

按上面的接线，信号从发出到回到读出通道，射频路延时 0.441 µs，直流路延时 0.452 µs。读出窗口要相应晚开，见[触发](#readouts-trigger)。换过电缆或接了器件后要重新测量，见[找回路延时](#tutorial-cavity-latency)。
