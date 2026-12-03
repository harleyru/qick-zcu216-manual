# Brief for translating the manual into English

The Chinese chapters of the manual are `source/<name>.md` (MyST Markdown for Sphinx).
The English chapters go to `source_en/<name>.md`, same file names. The Chinese version is the master: the English
one says the same things, chapter by chapter, section by section.

The manual documents a pulse generation and acquisition instrument: a ZCU216 board with RF board v2 running QICK
firmware. The reader is an experimental physicist who uses the instrument for the first time, knows Python and
does not know QICK internals. It is a product manual for everyone, not lab notes.

## Rules

1. Translate everything a reader sees: prose, table cells, admonition titles, figure captions, text inside inline
   SVG (`<text>` elements and `aria-label`), and comments inside fenced code blocks.
2. Keep unchanged: file names; anchors `(name)=`; link targets `(#name)`; directive syntax (`:::{admonition}`,
   `:class:`, ```` ```{toctree} ````, ```` ```{literalinclude} ````); code; numbers and units; identifiers; port labels
   such as `RF out 0`, `DC in 0`, `SPARE0`, `gen 4`, `readout 0`; HTML tags and class names.
3. `literalinclude` paths: `../examples/x.py` becomes `../examples_en/x.py` (the caption stays `examples/x.py`).
   `../helpers/...` paths stay.
4. The two status marks: `<span class="st lib">试验性</span>` becomes `<span class="st lib">Experimental</span>`,
   `<span class="st no">不可用</span>` becomes `<span class="st no">Not available</span>`.
5. Do not add, drop or reorder content. Do not soften or strengthen a statement. If a Chinese sentence is unclear,
   translate it as literally as makes sense and list it in your report.
6. Style: plain technical English, the way a good instrument manual reads. Address the reader as "you". Short
   sentences, active voice, present tense. Imperative for steps ("Connect RF out 0 to ..."). No marketing words,
   no filler, no "please note that". Write numbers with their units as in the source (`2.3 ns`, `31.75 dB`).
   Use the term from the glossary every time; do not vary terms for elegance.
7. Headings in sentence case ("Quick start", "Check the connection").
8. Keep each table's column count and row order. Keep line structure roughly parallel to the source so the two
   versions can be compared side by side.

## Glossary

| Chinese | English |
|---|---|
| 设备 | instrument |
| 电脑 | PC |
| 板子 / 板上 | board / on the board |
| 固件 | firmware |
| 时序处理器 | timing processor (tProc) |
| 处理器周期 | processor cycle |
| 发生器 | generator |
| 全速率发生器 / 内插发生器 / 复用发生器 | full-speed generator / interpolated generator / multiplexed generator |
| 读出 / 读出通道 | readout / readout channel |
| 读出窗口 / 窗口 | readout window / window |
| 积分读出 | integrated readout |
| 时间波形 / 波形 | time trace / trace |
| 累加缓冲区 | accumulated buffer |
| 波形缓冲 | decimated buffer |
| 一发 / 一轮 | shot / round |
| 时间基准 | time reference |
| 时间线 | timeline |
| 包络 | envelope |
| 增益 | gain |
| 衰减器 / 衰减 | attenuator / attenuation |
| 回环 / 回环线 | loopback / loopback cable |
| 回路延时 | loop latency |
| 相位对齐 | phase alignment |
| 相位对齐前导 / 前导 | phase-alignment preamble / preamble |
| 对齐偏移 | alignment shift |
| 相位重复性 | phase repeatability |
| 相位离散 | phase spread |
| 均方根 | rms |
| 旋转坐标系 | rotating frame |
| 周期模式 | periodic mode |
| 边沿计数 | edge counting |
| 阈值 | threshold |
| 连续读出 | continuous readout |
| 时间标记 / 时间标记模块 | time tag / time tagger |
| 滤波器组读出 | filter-bank (PFB) readout |
| 子卡 / 槽位 | daughter card / slot |
| 射频板 | RF board |
| 数字管脚 | digital pin |
| 码 / 码值（ADC 读数的单位） | ADC units |
| 满量程 | full scale |
| 接线 | Wiring |
| 应该看到 | Expected result |
| 怎么办 / 现象 / 原因 | What to do / Symptom / Cause |
| 试验性 / 不可用 | Experimental / Not available |
| 典型值 | typical value |
| 探测器 | detector |
| 激光门 | laser gate |
| 腔 | cavity |
| 探测信号 | probe signal |
| 自激振荡 | self-oscillation |
| 加载（程序） | load (a program) |
| 重启 qick-server | restart qick-server |

Chapter titles: 入门 Getting started · 产品概览 Overview · 安装与连接 Installation and connection · 快速开始 Quick start ·
硬件 Hardware · 机箱与端口 Chassis and ports · 时钟与时间量化 Clocks and time quantization · 射频板 RF board ·
技术指标 Specifications · 教程 Tutorials · 脉冲序列 Pulse sequences · 腔读出 Cavity readout · 光子计数 Photon counting ·
软件概览 Software overview · 编程接口 Programming interface · 信号发生器 Signal generators · 读出 Readouts ·
时序处理器 Timing processor · 采集 Acquisition · 计数与时间标记 Counting and time tagging · 缓冲区 Buffers ·
方法速查 API quick reference · 深入指南 In-depth guides · 相位重复性 Phase repeatability · 连续读出 Continuous readout ·
固件与维护 Firmware and maintenance · 故障排查 Troubleshooting · 附录：辅助模块 Appendix: helper modules ·
修订记录 Revision history. Manual title: "RFSoC QICKspin User Manual".

## Report

When done, list the files you wrote and any sentence you were unsure about (file, Chinese text, what you wrote).
