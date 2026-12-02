# Troubleshooting

Find the symptom in the table below, then read the matching entry.

(trouble-index)=
## Find by symptom

| Symptom | Possible cause | See |
|---|---|---|
| Compilation reports `to_int has not been called on this QickParam` | Most likely NumPy 2 is in use | [Environment](#trouble-numpy) |
| Using readout 1 reports "not connected to an RF signal chain" | readout 1 has no daughter card | [Channels that are not available](#trouble-channels) |
| `acquire` raises `ADCInterruptError` | The input signal is too large | [Input overload](#trouble-overload) |
| `get_accumulated()` or `get_decimated()` raises an error as soon as it is called | `length` was not given | [Where the library documentation differs from the actual behavior](#trouble-library) |
| No output, or the output is much smaller than expected | The attenuators are still at 31.75 dB, the DC path is not turned on, or RF out is used below 100 MHz | [No output](#trouble-nooutput) |
| No signal is read | The window opens too early, the readout frequency does not match the generator, or the input attenuation is too large | [No signal is read](#trouble-nosignal) |
| The RF In reading is not proportional to the signal, or its amplitude occasionally changes suddenly | Too little input attenuation, or external interference | [Amplitude jumps in the RF readout](#trouble-rfin) |
| In the shot-by-shot data, a value occasionally equals its neighbor | Transfer defect in the accumulated buffer | [Errors in the shot-by-shot data](#trouble-ninth) |
| The phase changes after every load | Phase alignment was not done | [Phase is not repeatable](#trouble-phase) |
| The signal gets smaller after averaging over several rounds | The phase differs between rounds | [Phase is not repeatable](#trouble-phase) |
| All channels shift in time together by a few tens of nanoseconds | The processor was not reset before starting | [Start state](#trouble-start) |
| A pulse with `phrst=1` has the wrong phase | A `phrst` pulse is not output at the set phase | [Phase reset](#trouble-phrst) |
| The first shot's readout window is in the wrong position | The commands are not written in time order | [Command order](#trouble-order) |
| Continuous readout data shifts from some point onward | The gap between windows is too small | [Window gap](#trouble-gap) |
| Results change after restarting qick-server | Calibration becomes invalid and the RF board resets | [After a restart](#trouble-restart) |
| The count is higher or lower than expected | The thresholds are not suitable | [The two thresholds](#counting-thresholds) |

(trouble-defects)=
## Known defects

This problem lies in this version of the firmware and library. It has not been fixed yet, so you can only work around it.

(trouble-ninth)=
### Errors in the shot-by-shot data: transfer defect of the accumulated buffer

**Symptom**: In the shot-by-shot data returned by `acquire` (`get_raw()`), about one value in every 800 equals the value after it. With two windows per shot, one shot shows the same reading for both windows.

**Cause**: Every transfer from the accumulated buffer replaces the 9th value with the next value. The data in the buffer is correct.

**What to do**: Fetch shot-by-shot data with `read_accumulated` from the helper modules, and use `AccStream` for continuous readout. Both work around this defect. See [Get the data of every shot](#acquire-raw).

(trouble-rules)=
## Rules of use

The items below are not defects, but rules you must follow when using the instrument. If you break one, the instrument reports no error, yet the result is wrong.

(trouble-phase)=
### Phase is not repeatable

- **Symptom**: Loading the same program twice gives different carrier phases. When you average traces across several rounds with `rounds`, the amplitude is noticeably smaller than for a single round, for example less than half after 300 rounds.
- **Cause**: The processor clock and the RF generator clocks coincide once every 28 processor cycles. On each start, the program's time zero can fall on any of these 28 cycles, and you cannot predict which.
- **What to do**: First calibrate the alignment shift, then add the phase-alignment preamble at the start of the program. See [Phase repeatability](#phase). If you do not need to compare across loads, repeat with `reps` only and keep `rounds` at 1.

(trouble-start)=
### Start state: reset the processor before starting

- **Symptom**: When you call `soc.start_tproc()` yourself, all channels shift together by 10, 11, or 21 processor cycles (23–49 ns) in about one third of starts.
- **What to do**: Call `soc.tproc.reset()` before every `soc.start_tproc()`. Waiting alone between stopping and starting does not help. `acquire`, `acquire_decimated`, and `run_rounds` already include this reset.

(trouble-phrst)=
### Phase reset: use a separate zero-amplitude pulse

- **Symptom**: A pulse with `phrst=1` is not output at the set `phase`. If you reset the phase in the middle of the sequence, the phase between the generator and the readout channel changes on every shot.
- **What to do**: Reset the phase only once, at the start of the program, with a zero-amplitude `phrst=1` pulse so that the generators and readout channels reset at the same moment. Leave `phrst` off all other pulses.

(trouble-order)=
### Command order: write in time order

- **Symptom**: The first shot's readout window opens later than expected. For example, if you place the window trigger after 200 pulse instructions, the first shot's window opens about 1.8 µs late.
- **Cause**: The processor executes instructions one by one, so a command written later also goes out later.
- **What to do**: Write the commands in `_body` in time order.

(trouble-gap)=
### Window gap: leave 4 samples between back-to-back windows

- **Symptom**: During continuous readout, the data shifts from some point onward.
- **Cause**: If the next trigger arrives less than 4 samples (13 ns) after a readout window ends, that trigger is dropped.
- **What to do**: Make the window length no more than the window period minus 4 readout sample periods (4 × 3.255 ns). See [Continuous readout](#stream-how).

(trouble-restart)=
### After restarting qick-server

- The alignment shift calibration becomes invalid, so you must [calibrate again](#phase-shift). Wait a few minutes before calibrating.
- The first program after a restart may return meaningless data. If you do not calibrate, first run one program whose result you do not need.
- The RF board resets. Both attenuator stages on RF Out return to 31.75 dB, the RF In attenuator returns to 31.75 dB, and the DC In amplifier turns off. You must set them again.

For the complete steps, see [Firmware and maintenance](#maintenance-restart).

(trouble-common)=
## Common situations

(trouble-numpy)=
### Environment

The QICK library paired with this manual (0.2.422) needs NumPy 1.26. Compiling a program with NumPy 2 reports `to_int has not been called on this QickParam`. See [Installation and connection](#install-need).

(trouble-channels)=
### Channels that are not available

| Channel | Cause |
|---|---|
| readout 1 | The ADC port it connects to has no daughter card, so using it reports "not connected to an RF signal chain" |
| gen 0–3, gen 8–11 | The corresponding slots have no daughter card |
| Digital pin 4 | Used by the phase-alignment module, so `soccfg` lists only digital pins 0–3 |

(trouble-overload)=
### Input overload

Before each round starts, `acquire` checks whether the ADC reports an overload. An `ADCInterruptError` usually means the input signal is too large. After you confirm that, increase the RF In input attenuation, lower the DC In gain, or add an external attenuator in series.

(trouble-nooutput)=
### No output

Check in order:

1. Check the attenuators. After qick-server restarts, the RF Out attenuators sit at 31.75 + 31.75 dB. Set them with `soc.rfb_set_gen_rf(gen, att1, att2)` and check the return value.
2. Turn on the DC path. You must first enable DC out with `soc.rfb_set_gen_dc(gen)`.
3. Check `mixer_freq`. You must declare gen 12–15 with `mixer_freq=0.0`.
4. Check the frequency range. RF out has almost no output below 100 MHz, so use DC out for DC and low frequencies.
5. Check the channel numbers. Your program takes generator numbers, not the port numbers on the panel. Check the [channel map](#hardware-map).

(trouble-nosignal)=
### No signal is read

1. Check the window position. The window must open one loop latency after the pulse (0.44 µs on the loopback cable). First locate the signal with a long window and `acquire_decimated`. See [Find the loop latency](#tutorial-cavity-latency).
2. Check the readout configuration. For a dynamic readout (readout 0, 10), define a configuration with `add_readoutconfig` first, then send it with `send_readoutconfig` before the first window trigger. Otherwise the readout frequency is not set.
3. Match the frequencies. Pass `ro_ch=` to the pulse and `gen_ch=` to the readout configuration. Only then do both sides round to the same frequency.
4. Check the input front end. For RF In, set the attenuation with `soc.rfb_set_ro_rf`. For DC In, turn on the amplifier with `soc.rfb_set_ro_dc`.

(trouble-rfin)=
### Amplitude jumps in the RF readout

**Symptom**

- The reading is not proportional to the signal. Large signals read too high, and small signals see too little gain. With a still larger signal, the reading stops at a value far below full scale and does not change any more.
- When several frequencies arrive at the same time, each reads lower than it does alone, and the intermodulation products are strong.
- The amplitude changes suddenly and intermittently, together with a phase shift, for a fraction of a millisecond to a few milliseconds each time. If this repeats every 102.4 ms, the source is the beacon of a nearby Wi-Fi access point.

**Possible cause**

- The receive chain has high gain. When the input attenuation is below 31.75 dB, the chain's own noise fills its later stages, and the ratio between the reading and the signal changes with the signal size.
- Wireless signals bypass the external attenuators and enter the receive chain. When the input attenuation is too small, they make the reading jump up. With the input attenuation at 31.75 dB, their effect drops to a few percent.

**How to confirm**

- Measure an input-output curve. Keep the attenuation fixed, halve the generator gain step by step starting from 0.8, and check whether the reading halves each time.
- Read continuously for a few seconds with one window every 100 µs, and check whether the amplitude changes repeat every 102.4 ms.
- Turn off all outputs, record raw RF In data with the [MR buffer](#buffers-mr), and compute the spectrum. If a strong spectral line remains with no input signal, the chain has self-oscillation or external interference. Next, replace the input with a 50 Ω load and record once more. If the line stays, the problem is inside the instrument. If it disappears, the problem relates to the external cables or components.

**What to do**

- Set the RF In input attenuation to 31.75 dB, and adjust the level with the output attenuators and external attenuators. Under the loopback conditions of this manual, the reading of readout 0 is proportional to the signal up to about 2500 ADC units, and that of readout 2–9 up to about 6000.
- Set the RF In filter to a band-pass covering the operating frequency (see [Filters](#rfboard-filter)). At 2870 MHz with a 2.70–3.40 GHz band-pass, the fluctuation from the beacons drops from 2 %–3 % to about 0.1 %, and the noise is lower as well.
- After changing the level or the wiring, measure an input-output curve before measuring amplitudes.

(trouble-remote)=
### You need direct access to the FPGA registers

The PC can only call methods provided by qick-server, along with methods on `soc.tproc` and `soc.streamer`. It cannot read or write the FPGA registers directly. When you need this, work in Jupyter on the board.

(trouble-library)=
## Where the library documentation differs from the actual behavior

Watch out for these mismatches when reading the QICK library docstrings:

| Place | Actual behavior |
|---|---|
| `soc.get_accumulated()`, `soc.get_decimated()` | You must pass `length`, and it must be less than the buffer length. Without it, the call always raises an error |
| `op` of `cond_jump` | The documentation says `"AND"`, `"ASR"`, whereas the code accepts only `"&"`, `">>"` |
| Documentation of `rfb_set_dac_filter` / `rfb_set_adc_filter` | "ADC" and "DAC" are swapped |
| `soc.poll_data()` | The documentation says it returns `(data, stats)`, but it actually returns `(length, data)` |
| `soc.set_iq()` | The documentation says `ch` is the generator number, while it is actually the constant-IQ block number. This firmware does not have this block |
| Register reset of the time tagger | Commented out in the driver |
| `interp` parameter of `tt_config` | When set to 2 or 4, on average one tag in 8 comes out exactly 8 samples (3.26 ns) late. With 0, 1, or 3, the tags are correct. See [Time tagger](#counting-tagger) |
