# 接口速查

按用途列出常用方法，供查阅。完整的参数说明见各功能章节。方法签名来自电脑端的 QICK 0.2.422 源码。板子上运行的是 0.2.381，两者在这里列出的方法上没有差别。

(api-connect)=
## 连接

| 调用 | 返回 |
|---|---|
| `qick.pyro.make_proxy(ns_host, ns_port=8888, proxy_name="myqick")` | `(soc, soccfg)` |
| `qick.QickConfig(dict 或 JSON 路径)` | 离线的 `soccfg` |
| `print(soccfg)` | 固件的完整描述 |

(api-declare)=
## 程序：声明

| 方法 | 用途 |
|---|---|
| `declare_gen(ch, nqz=1, mixer_freq=None, ro_ch=None)` | 声明发生器。gen 12–15 必须指定 `mixer_freq` |
| `declare_readout(ch, length, freq=None, phase=0, sel="product", gen_ch=None, edge_counting=False, high_threshold=0, low_threshold=0)` | 声明读出。动态读出（0、10）声明时传入 `length`，频率另用读出配置设定。readout 10 做边沿计数时再传入计数参数 |
| `add_readoutconfig(ch, name, freq, phase=0, gen_ch=None, phrst=0, outsel="product")` | 定义动态读出的配置 |
| `add_loop(name, count)` | 声明一层扫描循环（`AveragerProgramV2`） |

(api-pulses)=
## 程序：脉冲和包络

| 方法 | 用途 |
|---|---|
| `add_pulse(ch, name, style, freq, phase, gain, length=..., envelope=..., ro_ch=None, phrst=0, stdysel="zero", mode="oneshot", outsel="product")` | 定义脉冲，`style` 可选 `"const"`、`"arb"`、`"flat_top"` |
| `add_gauss(ch, name, sigma, length, maxv=None, even_length=False)` | 高斯包络，µs |
| `add_cosine(ch, name, length, maxv=None, even_length=False)` | 升余弦包络 |
| `add_triangle(ch, name, length, maxv=None, even_length=False)` | 三角包络 |
| `add_DRAG(ch, name, sigma, length, delta, alpha=0.5, det=0, maxv=None, even_length=False)` | DRAG 包络 |
| `add_envelope(ch, name, idata=None, qdata=None)` | 自定义包络。数组每个元素对应一个包络采样点，表示该点的 I 或 Q 幅度 |
| `get_maxv(gen_ch)` | 包络的最大幅度 |

(api-timeline)=
## 程序：时间线

| 方法 | 用途 |
|---|---|
| `pulse(ch, name, t=0)` | 播放脉冲，`t` 可以是 `"auto"` |
| `send_readoutconfig(ch, name, t=0)` | 使读出配置生效 |
| `trigger(ros=None, tts=None, pins=None, t=0, width=None, ddr4=False, mr=False)` | 触发读出窗口、时间标记、数字管脚脉冲和缓冲区记录 |
| `delay(t)` / `delay_auto(t=0, gens=True, ros=True)` | 移动时间基准 |
| `wait(t)` / `wait_auto(t=0, gens=False, ros=True)` | 使处理器等待 |
| `resync(t=0.05)` | 让时间基准重新领先执行时间 |

(api-flow)=
## 程序：流程和数据

| 方法 | 用途 |
|---|---|
| `open_loop(n, name=None)` / `close_loop()` | 循环 |
| `label(name)` / `jump(label)` / `call(label)` / `ret()` / `end()` | 标号、跳转、子程序、结束 |
| `read_and_jump(ro_ch, component, threshold, test, label)` | 按读出结果跳转 |
| `read_input(ro_ch)` / `cond_jump(label, arg1, test, op=None, arg2=None)` | 读输入、通用条件跳转 |
| `add_reg(name=None, addr=None, init=None)` / `write_reg(dst, src)` / `inc_reg(dst, src)` | 数据寄存器 |
| `read_dmem(dst, addr)` / `write_dmem(addr, src)` | 数据存储 |
| `read_wmem(name)` / `write_wmem(name)` | 波形存储 |
| `asm_inst(inst, addr_inc=1)` | 原始汇编指令 |

(api-sweeps)=
## 扫描量

| 调用 | 含义 |
|---|---|
| `QickSweep1D(loop, start, end)` | 在循环 `loop` 内从 `start` 线性变到 `end` |
| `QickSpan(loop, span)` | 在循环内从 0 变到 `span`。多个可相加用于多维扫描 |
| `prog.get_pulse_param(name, parname, as_array=False)` | 取整后的脉冲参数 |
| `prog.get_time_param(tag, parname, as_array=False)` | 取整后的时间参数 |

(api-acquire)=
## 运行和读取数据

| 方法 | 用途 |
|---|---|
| `prog.acquire(soc, rounds=1, load_envelopes=True, start_src="internal", threshold=None, angle=None, progress=True, remove_offset=True)` | 积分读出，返回平均后的 I/Q |
| `prog.acquire_decimated(soc, rounds=1, ...)` | 时间波形 |
| `prog.run_rounds(soc, rounds=1, ...)` | 只播放 |
| `prog.get_raw()` / `prog.get_rounds()` / `prog.get_shots()` | 逐发原始值（有[传输缺陷](#acquire-bug)） / 每轮平均值 / 阈值判别结果 |
| `prog.get_time_axis(ro_index)` / `get_time_axis_ddr4(ro_ch, data)` / `get_time_axis_mr(ro_ch, data)` | 时间轴，µs |
| `prog.config_all(soc, load_envelopes=True)` | 写入程序但不启动 |
| `prog.config_bufs(soc, enable_avg=True, enable_buf=True)` | 配置读出缓冲 |
| `prog.asm()` / `prog.compile()` / `prog.binprog` | 汇编文本 / 编译 / 二进制 |

(api-units)=
## 单位换算（soccfg）

| 方法 | 用途 |
|---|---|
| `us2cycles(us, gen_ch=None, ro_ch=None, as_float=False)` | µs → 周期数（处理器、某发生器或某读出的时钟） |
| `cycles2us(cycles, gen_ch=None, ro_ch=None)` | 周期数 → µs |
| `freq2reg(f, gen_ch=0, ro_ch=None)` / `reg2freq(r, gen_ch=0)` | MHz ↔ 频率寄存器 |
| `adcfreq(f, gen_ch=0, ro_ch=0)` | 取整到发生器和读出共同的频率格点 |
| `deg2reg(deg, gen_ch=0)` / `reg2deg(r, gen_ch=0)` | 度 ↔ 相位寄存器 |
| `get_maxv(gen_ch)` | 发生器的最大幅度码 |
| `dump_cfg()` / `get_cfg()` | 配置的 JSON / 字典 |

(api-helpers)=
## 手册的辅助模块（helpers/）

源码见[附录](#helpers)。

| 调用 | 用途 |
|---|---|
| `read_accumulated(soc, ro_ch, n)` | 一轮结束后取回累加缓冲区的前 `n` 个值，形状 `(n, 2)`，见[取每一发的数据](#acquire-raw) |
| `AccStream(soc, prog, ro, per_shot, ahead=None)` | 连续读出读取器，提供 `start()`、`poll()`、`stop()`，见[连续读出](#stream-reader) |
| `scan_shifts(soc, soccfg, restarts=40, gen=4, ro=0, freq=2870.0)` | 校准对齐偏移。28 个偏移各测一遍，每个偏移返回一行结果，见[相位重复性](#phase-shift) |
| `choose_shift(rows)` | 从扫描结果里选出对齐偏移，返回 `(shift, info)` |

(api-soc)=
## 设备（soc）

这里按用途分组列出 qick-server 公开接口中会直接用到的方法。

### 处理器

| 方法 | 用途 |
|---|---|
| `start_tproc()` / `stop_tproc()` | 启动 / 停止 |
| `tproc.reset()` | 复位处理器，需在启动前调用 |
| `start_src("internal" 或 "external")` | 启动源 <span class="st lib">试验性</span> |
| `get_tproc_counter(addr)` / `clear_tproc_counter(addr)` | 已完成的发数 / 清零（同时复位处理器） |
| `load_bin_program(binprog)` / `load_mem(data, mem_sel="dmem", addr=0)` / `read_mem(length, mem_sel="dmem", addr=0)` / `reload_mem()` | 程序和存储。通常由 `acquire` 和 `config_all` 自动调用 |
| `reset_gens()` | 在所有发生器上播放零幅度脉冲 |

### 读出缓冲

| 方法 | 用途 |
|---|---|
| `get_accumulated(ch, address=0, length=N)` | 累加缓冲区，`(N, 2)` int32。每次传输的第 9 个值有误，改用 `read_accumulated` |
| `get_decimated(ch, address=0, length=N)` | 波形缓冲，`(N, 2)` int16 |
| `arm_ddr4(ch, nt, force_overwrite=False)` / `get_ddr4(nt, start=None)` / `clear_ddr4(length=None)` | DDR4 缓冲 |
| `arm_mr(ch)` / `get_mr(start=None)` | MR 缓冲 |
| `tt_config(blk, threshold, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)` / `tt_arm(blk)` / `tt_disarm(blk)` / `tt_readmem(blk, mem)` / `tt_reset(blk)` | 时间标记模块 <span class="st lib">试验性</span> |

### 射频板

| 方法 | 用途 |
|---|---|
| `rfb_set_gen_rf(gen_ch, att1, att2)` | RF Out 两级衰减，0–31.75 dB |
| `rfb_set_gen_dc(gen_ch)` | 打开 DC Out 通路 |
| `rfb_set_ro_rf(ro_ch, att)` | RF In 衰减，0–31.75 dB |
| `rfb_set_ro_dc(ro_ch, gain)` | DC In 增益，−6 到 26 dB |
| `rfb_set_gen_filter(gen_ch, fc, bw=1, ftype="bandpass")` / `rfb_set_ro_filter(ro_ch, fc, bw=1, ftype="bandpass")` | 滤波器，GHz <span class="st lib">试验性</span> |
| `rfb_set_rfadc_attenuator(adc_port, att)` | 芯片内 ADC 衰减，0–27 dB <span class="st lib">试验性</span> |
| `rfb_set_bias(bias_ch, v)` / `rfb_get_bias(bias_ch)` / `rfb_enable_bias()` / `rfb_disable_bias()` | 8 路偏置，±10 V <span class="st lib">试验性</span> |
| `rfb_set_dac_rf` / `rfb_set_dac_dc` / `rfb_set_dac_filter` / `rfb_set_adc_rf` / `rfb_set_adc_dc` / `rfb_set_adc_filter` | 同上，按射频板硬件端口号寻址 <span class="st lib">试验性</span> |

### 数据转换器和时钟

| 方法 | 用途 |
|---|---|
| `set_nyquist(ch, nqz)` / `set_mixer_freq(ch, f, ro_ch=None)` | 奈奎斯特区、混频器频率（`declare_gen` 会自动设置） |
| `get_sample_rates()` / `valid_sample_rates(tiletype, tile)` / `round_sample_rate(tiletype, tile, fs_target)` | 采样率 <span class="st lib">试验性</span> |
| `clocks_locked()` | 所有锁相环是否锁定 <span class="st lib">试验性</span> |
| `set_all_clks(clk_output, external_clk)` / `config_clocks(...)` | 参考时钟输入和输出，调用后会重载固件 <span class="st lib">试验性</span> |
| `set_adc_attenuator(blockname, attenuation)` / `get_adc_attenuator(blockname)` | ADC 内部衰减 <span class="st lib">试验性</span> |
| `freeze_adc_cals(blocknames)` / `unfreeze_adc_cals(blocknames)` | 冻结 ADC 后台校准 <span class="st lib">试验性</span> |
| `pl_reset(reinit=True)` | 复位 FPGA 逻辑 <span class="st lib">试验性</span> |

### 本固件上没有对应模块的方法

| 方法 | 需要的模块 |
|---|---|
| `config_mux_gen(ch, tones)` | 复用发生器 |
| `load_weights(ch, data, addr=0)` | 带权重的累加缓冲区 |
| `set_iq(ch, f, i, q)` | 恒定 IQ 模块 |

`config_mux_readout` 用于 8 路滤波器组读出，`declare_readout` 会自动调用它。
