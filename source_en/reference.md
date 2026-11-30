# API quick reference

Commonly used methods grouped by purpose. Full parameter descriptions are in the corresponding feature chapters. The signatures come from the QICK 0.2.422 source on the PC. The board runs 0.2.381, and the two do not differ on the methods listed here.

(api-connect)=
## Connection

| Call | Returns |
|---|---|
| `qick.pyro.make_proxy(ns_host, ns_port=8888, proxy_name="myqick")` | `(soc, soccfg)` |
| `qick.QickConfig(dict or JSON path)` | Offline `soccfg` |
| `print(soccfg)` | Full description of the firmware |

(api-declare)=
## Program: declarations

| Method | Purpose |
|---|---|
| `declare_gen(ch, nqz=1, mixer_freq=None, ro_ch=None)` | Declares a generator. gen 12–15 require `mixer_freq` |
| `declare_readout(ch, length, freq=None, phase=0, sel="product", gen_ch=None, edge_counting=False, high_threshold=0, low_threshold=0)` | Declares a readout. For dynamic readouts (0, 10), pass `length` at declaration and set the frequency separately with a readout configuration. Pass the counting parameters when readout 10 does edge counting |
| `add_readoutconfig(ch, name, freq, phase=0, gen_ch=None, phrst=0, outsel="product")` | Defines a configuration for a dynamic readout |
| `add_loop(name, count)` | Declares one sweep loop level (`AveragerProgramV2`) |

(api-pulses)=
## Program: pulses and envelopes

| Method | Purpose |
|---|---|
| `add_pulse(ch, name, style, freq, phase, gain, length=..., envelope=..., ro_ch=None, phrst=0, stdysel="zero", mode="oneshot", outsel="product")` | Defines a pulse. `style` can be `"const"`, `"arb"`, or `"flat_top"` |
| `add_gauss(ch, name, sigma, length, maxv=None, even_length=False)` | Gaussian envelope, µs |
| `add_cosine(ch, name, length, maxv=None, even_length=False)` | Raised-cosine envelope |
| `add_triangle(ch, name, length, maxv=None, even_length=False)` | Triangular envelope |
| `add_DRAG(ch, name, sigma, length, delta, alpha=0.5, det=0, maxv=None, even_length=False)` | DRAG envelope |
| `add_envelope(ch, name, idata=None, qdata=None)` | Custom envelope. Each array element corresponds to one envelope sample and sets the I or Q amplitude at that sample |
| `get_maxv(gen_ch)` | Maximum amplitude of an envelope |

(api-timeline)=
## Program: timeline

| Method | Purpose |
|---|---|
| `pulse(ch, name, t=0)` | Plays a pulse. `t` can be `"auto"` |
| `send_readoutconfig(ch, name, t=0)` | Applies a readout configuration |
| `trigger(ros=None, tts=None, pins=None, t=0, width=None, ddr4=False, mr=False)` | Triggers readout windows, the time tagger, digital pin pulses, and buffer recording |
| `delay(t)` / `delay_auto(t=0, gens=True, ros=True)` | Moves the time reference |
| `wait(t)` / `wait_auto(t=0, gens=False, ros=True)` | Makes the processor wait |
| `resync(t=0.05)` | Moves the time reference ahead of the execution time again |

(api-flow)=
## Program: flow and data

| Method | Purpose |
|---|---|
| `open_loop(n, name=None)` / `close_loop()` | Loop |
| `label(name)` / `jump(label)` / `call(label)` / `ret()` / `end()` | Label, jump, subroutine, end |
| `read_and_jump(ro_ch, component, threshold, test, label)` | Jumps based on the readout result |
| `read_input(ro_ch)` / `cond_jump(label, arg1, test, op=None, arg2=None)` | Reads an input, general conditional jump |
| `add_reg(name=None, addr=None, init=None)` / `write_reg(dst, src)` / `inc_reg(dst, src)` | Data registers |
| `read_dmem(dst, addr)` / `write_dmem(addr, src)` | Data memory |
| `read_wmem(name)` / `write_wmem(name)` | Waveform memory |
| `asm_inst(inst, addr_inc=1)` | Raw assembly instruction |

(api-sweeps)=
## Sweep values

| Call | Meaning |
|---|---|
| `QickSweep1D(loop, start, end)` | Varies linearly from `start` to `end` within the loop `loop` |
| `QickSpan(loop, span)` | Varies from 0 to `span` within the loop. Add spans together for multi-dimensional sweeps |
| `prog.get_pulse_param(name, parname, as_array=False)` | Pulse parameter after rounding |
| `prog.get_time_param(tag, parname, as_array=False)` | Time parameter after rounding |

(api-acquire)=
## Run and get data

| Method | Purpose |
|---|---|
| `prog.acquire(soc, rounds=1, load_envelopes=True, start_src="internal", threshold=None, angle=None, progress=True, remove_offset=True)` | Integrated readout that returns the averaged I/Q |
| `prog.acquire_decimated(soc, rounds=1, ...)` | Time trace |
| `prog.run_rounds(soc, rounds=1, ...)` | Plays only |
| `prog.get_raw()` / `prog.get_rounds()` / `prog.get_shots()` | Raw values per shot (with a [transfer defect](#acquire-bug)) / average per round / threshold discrimination results |
| `prog.get_time_axis(ro_index)` / `get_time_axis_ddr4(ro_ch, data)` / `get_time_axis_mr(ro_ch, data)` | Time axis, µs |
| `prog.config_all(soc, load_envelopes=True)` | Writes the program without starting it |
| `prog.config_bufs(soc, enable_avg=True, enable_buf=True)` | Configures the readout buffers |
| `prog.asm()` / `prog.compile()` / `prog.binprog` | Returns assembly text / compiles the program / compiled binary |

(api-units)=
## Unit conversion (soccfg)

| Method | Purpose |
|---|---|
| `us2cycles(us, gen_ch=None, ro_ch=None, as_float=False)` | µs → number of cycles (processor, generator, or readout clock) |
| `cycles2us(cycles, gen_ch=None, ro_ch=None)` | Number of cycles → µs |
| `freq2reg(f, gen_ch=0, ro_ch=None)` / `reg2freq(r, gen_ch=0)` | MHz ↔ frequency register |
| `adcfreq(f, gen_ch=0, ro_ch=0)` | Rounds to the common frequency grid of the generator and readout |
| `deg2reg(deg, gen_ch=0)` / `reg2deg(r, gen_ch=0)` | Degrees ↔ phase register |
| `get_maxv(gen_ch)` | Maximum amplitude code of the generator |
| `dump_cfg()` / `get_cfg()` | Configuration as JSON / dictionary |

(api-helpers)=
## Helper modules in the manual (helpers/)

The source code is in the [appendix](#helpers).

| Call | Purpose |
|---|---|
| `read_accumulated(soc, ro_ch, n)` | Fetches the first `n` values of the accumulated buffer with shape `(n, 2)` after a round ends. See [Get the data of every shot](#acquire-raw) |
| `AccStream(soc, prog, ro, per_shot, ahead=None)` | Reader for continuous readout (`start()`, `poll()`, `stop()`). See [Continuous readout](#stream-reader) |
| `scan_shifts(soc, soccfg, restarts=40, gen=4, ro=0, freq=2870.0)` | Calibrates alignment shift. Measures each of the 28 shifts once and returns one result row per shift. See [Phase repeatability](#phase-shift) |
| `choose_shift(rows)` | Selects the alignment shift from the scan results and returns `(shift, info)` |

(api-soc)=
## Instrument (soc)

These are the methods exposed by qick-server that you call directly, grouped by purpose.

### Processor

| Method | Purpose |
|---|---|
| `start_tproc()` / `stop_tproc()` | Start / stop |
| `tproc.reset()` | Resets the processor. Call this before starting |
| `start_src("internal" or "external")` | Start source <span class="st lib">Experimental</span> |
| `get_tproc_counter(addr)` / `clear_tproc_counter(addr)` | Returns the number of completed shots / clears it to zero and resets the processor |
| `load_bin_program(binprog)` / `load_mem(data, mem_sel="dmem", addr=0)` / `read_mem(length, mem_sel="dmem", addr=0)` / `reload_mem()` | Program and memory. Normally `acquire` and `config_all` call these for you |
| `reset_gens()` | Plays a zero-amplitude pulse on all generators |

### Readout buffers

| Method | Purpose |
|---|---|
| `get_accumulated(ch, address=0, length=N)` | Accumulated buffer, `(N, 2)` int32. The 9th value of every transfer is wrong, so use `read_accumulated` |
| `get_decimated(ch, address=0, length=N)` | Decimated buffer, `(N, 2)` int16 |
| `arm_ddr4(ch, nt, force_overwrite=False)` / `get_ddr4(nt, start=None)` / `clear_ddr4(length=None)` | DDR4 buffer |
| `arm_mr(ch)` / `get_mr(start=None)` | MR buffer |
| `tt_config(blk, threshold, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)` / `tt_arm(blk)` / `tt_disarm(blk)` / `tt_readmem(blk, mem)` / `tt_reset(blk)` | Time tagger <span class="st lib">Experimental</span> |

### RF board

| Method | Purpose |
|---|---|
| `rfb_set_gen_rf(gen_ch, att1, att2)` | RF Out two-stage attenuation, 0–31.75 dB |
| `rfb_set_gen_dc(gen_ch)` | Turns on the DC Out path |
| `rfb_set_ro_rf(ro_ch, att)` | RF In attenuation, 0–31.75 dB |
| `rfb_set_ro_dc(ro_ch, gain)` | DC In gain, −6 to 26 dB |
| `rfb_set_gen_filter(gen_ch, fc, bw=1, ftype="bandpass")` / `rfb_set_ro_filter(ro_ch, fc, bw=1, ftype="bandpass")` | Filter, GHz <span class="st lib">Experimental</span> |
| `rfb_set_rfadc_attenuator(adc_port, att)` | On-chip ADC attenuation, 0–27 dB <span class="st lib">Experimental</span> |
| `rfb_set_bias(bias_ch, v)` / `rfb_get_bias(bias_ch)` / `rfb_enable_bias()` / `rfb_disable_bias()` | 8 bias channels, ±10 V <span class="st lib">Experimental</span> |
| `rfb_set_dac_rf` / `rfb_set_dac_dc` / `rfb_set_dac_filter` / `rfb_set_adc_rf` / `rfb_set_adc_dc` / `rfb_set_adc_filter` | Same as above, addressed by the RF board hardware port number <span class="st lib">Experimental</span> |

### Data converters and clocks

| Method | Purpose |
|---|---|
| `set_nyquist(ch, nqz)` / `set_mixer_freq(ch, f, ro_ch=None)` | Nyquist zone, mixer frequency (`declare_gen` sets them automatically) |
| `get_sample_rates()` / `valid_sample_rates(tiletype, tile)` / `round_sample_rate(tiletype, tile, fs_target)` | Sample rates <span class="st lib">Experimental</span> |
| `clocks_locked()` | Whether all PLLs are locked <span class="st lib">Experimental</span> |
| `set_all_clks(clk_output, external_clk)` / `config_clocks(...)` | Reference clock input and output. Reloads the firmware <span class="st lib">Experimental</span> |
| `set_adc_attenuator(blockname, attenuation)` / `get_adc_attenuator(blockname)` | ADC internal attenuation <span class="st lib">Experimental</span> |
| `freeze_adc_cals(blocknames)` / `unfreeze_adc_cals(blocknames)` | Freezes the ADC background calibration <span class="st lib">Experimental</span> |
| `pl_reset(reinit=True)` | Resets the FPGA logic <span class="st lib">Experimental</span> |

### Methods with no corresponding module in this firmware

| Method | Required module |
|---|---|
| `config_mux_gen(ch, tones)` | Multiplexed generator |
| `load_weights(ch, data, addr=0)` | Accumulated buffer with weights |
| `set_iq(ch, f, i, q)` | Constant IQ module |

`config_mux_readout` is for the 8-channel filter-bank (PFB) readout, and `declare_readout` calls it automatically.
