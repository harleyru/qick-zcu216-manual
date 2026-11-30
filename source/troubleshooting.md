# 故障排查

先在下面的表里按现象找，再看对应的条目。

(trouble-index)=
## 按现象查找

| 现象 | 可能的原因 | 看这里 |
|---|---|---|
| 编译时报 `to_int has not been called on this QickParam` | 多半是用了 NumPy 2 | [环境](#trouble-numpy) |
| 用 readout 1 报 "not connected to an RF signal chain" | readout 1 没有子卡 | [不可用的通道](#trouble-channels) |
| `acquire` 抛出 `ADCInterruptError` | 输入信号过大 | [输入过载](#trouble-overload) |
| `get_accumulated()` 或 `get_decimated()` 一调用就报错 | 没有给 `length` | [库的文档和实际不符之处](#trouble-library) |
| 没有输出，或输出比预期小很多 | 衰减器还在 31.75 dB、DC 通路没有打开，或 RF out 用在了 100 MHz 以下 | [没有输出](#trouble-nooutput) |
| 读不到信号 | 窗口开早了、读出频率和发生器不一致，或输入衰减太大 | [读不到信号](#trouble-nosignal) |
| RF In 的读数幅度偶尔突然变化 | 可能是接收链路自激振荡 | [RF 读出的幅度跳变](#trouble-rfin) |
| 逐发数据里偶尔有一个值和相邻的值相同 | 累加缓冲区的传输缺陷 | [逐发数据出错](#trouble-ninth) |
| 每次加载后相位不同 | 没有做相位对齐 | [相位不重复](#trouble-phase) |
| 多轮平均后信号变小 | 各轮之间相位不同 | [相位不重复](#trouble-phase) |
| 所有通道的时间一起偏了几十纳秒 | 启动前没有复位处理器 | [启动状态](#trouble-start) |
| 带 `phrst=1` 的脉冲相位不对 | `phrst` 脉冲不按设定相位输出 | [相位复位](#trouble-phrst) |
| 第一发的读出窗口位置不对 | 命令没有按时间顺序写 | [命令顺序](#trouble-order) |
| 连续读出的数据从某处开始全部错位 | 窗口之间的间隙不够 | [窗口间隙](#trouble-gap) |
| 重启 qick-server 后结果变了 | 校准失效，射频板复位 | [重启之后](#trouble-restart) |
| 计数多于或少于预期 | 阈值不合适 | [两个阈值](#counting-thresholds) |

(trouble-defects)=
## 已知缺陷

这一条是这版固件和库的问题，目前还没有修复，只能绕开。

(trouble-ninth)=
### 逐发数据出错：累加缓冲区的传输缺陷

**现象**：`acquire` 取回的逐发数据（`get_raw()`）里，约每 800 个值有一个等于它后面那个值。每发有两个窗口时，表现为某一发的两个窗口读数相同。

**原因**：累加缓冲区每次传输的第 9 个值都会被下一个值替换。缓冲区里的数据是对的。

**怎么办**：用辅助模块里的 `read_accumulated` 取逐发数据，连续读出用 `AccStream`。这两个方法都绕开了这个缺陷，见[取每一发的数据](#acquire-raw)。

(trouble-rules)=
## 使用规则

下面这些不是缺陷，而是使用时必须遵守的规则。违反时，设备不会报错，但结果不对。

(trouble-phase)=
### 相位不重复

- **现象**：同一个程序加载两次，载波相位不同。用 `rounds` 做多轮波形平均时，幅度明显小于单轮，例如 300 轮后不到一半。
- **原因**：处理器和 RF 发生器的时钟每 28 个处理器周期重合一次。每次启动时，程序的时间零点落在这 28 个周期里的哪一个并不确定。
- **怎么办**：先校准对齐偏移，再在程序开头加上相位对齐前导，见[相位重复性](#phase)。如果不需要跨加载比较，只用 `reps` 重复，把 `rounds` 保持在 1 即可。

(trouble-start)=
### 启动状态：启动前先复位处理器

- **现象**：自己调用 `soc.start_tproc()` 时，约三分之一的启动中，所有通道会一起偏移 10、11 或 21 个处理器周期（23–49 ns）。
- **怎么办**：每次调用 `soc.start_tproc()` 前，都要先调用 `soc.tproc.reset()`。只在停止和启动之间等一会儿没有用。`acquire`、`acquire_decimated` 和 `run_rounds` 已经包含了这一步复位。

(trouble-phrst)=
### 相位复位：单独用一个零幅度脉冲

- **现象**：带 `phrst=1` 的脉冲不按设定的 `phase` 输出。在序列中间做相位复位后，发生器和读出通道之间的相位每发都在变。
- **怎么办**：只在程序开头做一次相位复位，用一个零幅度的 `phrst=1` 脉冲，让发生器和读出通道同时复位。其余脉冲都不要带 `phrst`。

(trouble-order)=
### 命令顺序：按时间顺序写

- **现象**：第一发的读出窗口比预期晚开。例如把窗口触发写在 200 条脉冲指令之后，第一发窗口就会晚开约 1.8 µs。
- **原因**：处理器逐条执行指令，写在后面的命令发出得也晚。
- **怎么办**：按时间先后顺序编写 `_body` 里的命令。

(trouble-gap)=
### 窗口间隙：首尾相接的窗口之间留 4 个采样点

- **现象**：连续读出时，数据从某处开始全部错位。
- **原因**：一个读出窗口结束后不到 4 个采样点（13 ns）就来下一个触发，新触发会被丢掉。
- **怎么办**：窗口长度不要超过窗口周期减 4 个读出采样周期（4 × 3.255 ns），见[连续读出](#stream-how)。

(trouble-restart)=
### 重启 qick-server 之后

- 对齐偏移的校准会失效，需要[重新校准](#phase-shift)。先等几分钟再校准。
- 重启后运行的第一个程序可能读回无意义的数据。如果不做校准，先运行一次不关心结果的程序。
- 射频板会复位。RF Out 的两级衰减器各回到 31.75 dB，RF In 的衰减器回到 31.75 dB，DC In 放大器关断，都需要重新设置。

完整的步骤见[固件与维护](#maintenance-restart)。

(trouble-common)=
## 常见情况

(trouble-numpy)=
### 环境

本手册配套的 QICK 库（0.2.422）需要 NumPy 1.26。用 NumPy 2 编译程序会报 `to_int has not been called on this QickParam`。见[安装与连接](#install-need)。

(trouble-channels)=
### 不可用的通道

| 通道 | 原因 |
|---|---|
| readout 1 | 所接的 ADC 端口没有子卡，使用时报 "not connected to an RF signal chain" |
| gen 0–3、gen 8–11 | 对应的槽位没有子卡 |
| 数字管脚 4 | 相位对齐模块占用了这一管脚，`soccfg` 里只有数字管脚 0–3 |

(trouble-overload)=
### 输入过载

`acquire` 在每轮开始前都会检查 ADC 是否报告过载。抛出 `ADCInterruptError` 通常说明输入信号太大。确认后，加大 RF In 的输入衰减，降低 DC In 的增益，或在外部串联衰减器。

(trouble-nooutput)=
### 没有输出

按顺序排查：

1. 检查衰减器。qick-server 重启后，RF Out 的衰减器处于 31.75 + 31.75 dB。用 `soc.rfb_set_gen_rf(gen, att1, att2)` 设置，并检查返回值。
2. 打开直流通路。使用 DC out 前，要先调用 `soc.rfb_set_gen_dc(gen)` 打开通路。
3. 检查 `mixer_freq`。声明 gen 12–15 时必须给 `mixer_freq=0.0`。
4. 核对频率范围。RF out 在 100 MHz 以下几乎没有输出，直流和低频用 DC out。
5. 核对通道编号。程序里写的是发生器编号，不是面板上的端口编号，请对照[通道图](#hardware-map)。

(trouble-nosignal)=
### 读不到信号

1. 检查窗口位置。窗口要比脉冲晚开一个回路延时（回环线上为 0.44 µs）。先用长窗口加 `acquire_decimated` 找到信号，见[找回路延时](#tutorial-cavity-latency)。
2. 检查读出配置。使用动态读出（readout 0、10）时，先用 `add_readoutconfig` 定义配置，再在第一个窗口触发前用 `send_readoutconfig` 发出去，否则读出频率没有设定。
3. 让两边频率一致。脉冲给 `ro_ch=`，读出配置给 `gen_ch=`，两边才会取整到同一个频率。
4. 检查输入前端。RF In 用 `soc.rfb_set_ro_rf` 设衰减，DC In 用 `soc.rfb_set_ro_dc` 打开放大器。

(trouble-rfin)=
### RF 读出的幅度跳变

**现象**

- RF In 测到的连续信号，幅度间歇地突然变化，每次持续几十微秒到几毫秒，相位同时偏移。
- 小信号的增益比大信号低，幅度响应不是线性的。
- 用 DDR4 或 MR 缓冲记录的原始数据里有一条很强的固定谱线，无论有没有信号都在。

**可能的原因**

接收链路在自激振荡。振荡和信号争抢放大器的增益，振荡状态一变，信号的幅度就跟着跳。

**怎样确认**

关掉所有输出，用 [MR 缓冲](#buffers-mr)记录 RF In 的原始数据并做频谱。没有输入信号时如果仍有一条强谱线，说明链路里有振荡或外来干扰。再把输入口换成 50 Ω 负载重录一次。如果谱线还在，问题出在设备内部。如果谱线消失，问题就与外接的电缆或器件有关。

**怎么办**

- 对很多发取平均。跳变是间歇发生的，平均后影响会变小，但不会完全消失。
- 不要依赖单次读数的幅度。做单发判别或幅度线性测量时，结果不可靠。
- 识别并剔除跳变。如果被测信号本应稳定，可以把幅度明显偏离中位数的窗口当作跳变剔除，同时保留原始数据。
- 改变接收衰减和滤波器设置不一定能消除跳变。

(trouble-remote)=
### 需要直接访问 FPGA 寄存器

电脑只能调用 qick-server 提供的方法，以及 `soc.tproc` 和 `soc.streamer` 两个对象的方法，不能直接读写 FPGA 寄存器。需要直接访问时，请在板子的 Jupyter 里操作。

(trouble-library)=
## 库的文档和实际不符之处

查阅 QICK 库的文档字符串时注意以下几处差异：

| 位置 | 实际情况 |
|---|---|
| `soc.get_accumulated()`、`soc.get_decimated()` | 必须给 `length`，且小于缓冲长度。不给一定报错 |
| `cond_jump` 的 `op` | 文档写 `"AND"`、`"ASR"`，代码只接受 `"&"`、`">>"` |
| `rfb_set_dac_filter` / `rfb_set_adc_filter` 的文档 | “ADC”和“DAC”写反了 |
| `soc.poll_data()` | 文档写返回 `(data, stats)`，实际是 `(length, data)` |
| `soc.set_iq()` | 文档说 `ch` 是发生器编号，实际是恒定 IQ 模块的编号（这版固件没有这个模块） |
| 时间标记模块的寄存器复位 | 在驱动里被注释掉了 |
