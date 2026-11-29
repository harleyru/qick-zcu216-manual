# Troubleshooting

First find the symptom in the table below, then read the matching entry.

(trouble-index)=
## Find by symptom

| Symptom | Possible cause | See |
|---|---|---|
| Compilation reports `to_int has not been called on this QickParam` | Most likely NumPy 2 is in use | [Environment](#trouble-numpy) |
| Using readout 1 reports "not connected to an RF signal chain" | readout 1 has no daughter card | [Channels that are not available](#trouble-channels) |
| `acquire` raises `ADCInterruptError` | The input signal is too large | [Input overload](#trouble-overload) |
| `get_accumulated()` or `get_decimated()` raises an error as soon as it is called | `length` was not given | [Where the library documentation differs from the actual behavior](#trouble-library) |
| No output, or the output is much smaller than expected | The attenuators are still at 31.75 dB; the DC path is not turned on; RF out is used below 100 MHz | [No output](#trouble-nooutput) |
| No signal is read | The window opens too early; the readout frequency does not match the generator; the input attenuation is too large | [No signal is read](#trouble-nosignal) |
| The amplitude of the RF In readings occasionally changes suddenly | Possibly self-oscillation of the receive chain | [Amplitude jumps in the RF readout](#trouble-rfin) |
| In the shot-by-shot data, a value is occasionally equal to its neighbor | Transfer defect of the accumulated buffer | [Errors in the shot-by-shot data](#trouble-ninth) |
| The phase is different after every load | Phase alignment was not done | [Phase is not repeatable](#trouble-phase) |
| The signal becomes smaller after averaging over several rounds | The phase differs between rounds | [Phase is not repeatable](#trouble-phase) |
| The timing of all channels is shifted together by a few tens of nanoseconds | The processor was not reset before starting | [Start state](#trouble-start) |
| A pulse with `phrst=1` has the wrong phase | A `phrst` pulse is not output with the set phase | [Phase reset](#trouble-phrst) |
| The readout window of the first shot is in the wrong position | The commands are not written in time order | [Command order](#trouble-order) |
| The continuous readout data is all shifted from some point on | The gap between windows is too small | [Window gap](#trouble-gap) |
| The results changed after restarting qick-server | The calibration is invalid and the RF board is reset | [After a restart](#trouble-restart) |
| The count is higher or lower than expected | The thresholds are not suitable | [The two thresholds](#counting-thresholds) |

(trouble-defects)=
## Known defects

This item is a problem of this version of the firmware and the library. It is not fixed at present; you can only work around it.

(trouble-ninth)=
### Errors in the shot-by-shot data: transfer defect of the accumulated buffer

**Symptom**: in the shot-by-shot data that `acquire` returns (`get_raw()`), about one value in every 800 is equal to the value after it. With two windows per shot, this shows up as a shot whose two window readings are the same.

**Cause**: the 9th value of every transfer from the accumulated buffer is replaced by the next value. The data in the buffer is correct.

**What to do**: fetch the shot-by-shot data with `read_accumulated` from the helper modules, and use `AccStream` for continuous readout. Both work around this defect. See [Getting the data of every shot](#acquire-raw).

(trouble-rules)=
## Rules of use

The following are not defects. They are rules you must follow when you use the instrument. When you break one, the instrument reports no error, but the result is wrong.

(trouble-phase)=
### Phase is not repeatable

- **Symptom**: when the same program is loaded twice, the carrier phase is different; when you average traces over several rounds with `rounds`, the amplitude is clearly smaller than for a single round (for example, less than half after 300 rounds).
- **Cause**: the clocks of the processor and of the RF generators coincide once every 28 processor cycles. At every start, which of these 28 cycles the time zero of the program falls on is not determined.
- **What to do**: first calibrate the alignment shift, then add the phase-alignment preamble at the start of the program; see [Phase repeatability](#phase). When you do not need to compare across loads, repeat with `reps` only and leave `rounds` at 1.

(trouble-start)=
### Start state: reset the processor before starting

- **Symptom**: when you call `soc.start_tproc()` yourself, in about one third of the starts all channels shift together by 10, 11 or 21 processor cycles (23–49 ns).
- **What to do**: call `soc.tproc.reset()` before every `soc.start_tproc()`. Only waiting a while between stopping and starting does not help. `acquire`, `acquire_decimated` and `run_rounds` already include the reset.

(trouble-phrst)=
### Phase reset: use a separate zero-amplitude pulse

- **Symptom**: a pulse with `phrst=1` is not output with the set `phase`. After a phase reset in the middle of the sequence, the phase between the generator and the readout channel changes on every shot.
- **What to do**: do the phase reset only once, at the start of the program, with a zero-amplitude pulse with `phrst=1`, and reset the generators and the readout channels at the same moment. No other pulse carries `phrst`.

(trouble-order)=
### Command order: write in time order

- **Symptom**: the readout window of the first shot opens later than expected. For example, when the window trigger is written after 200 pulse instructions, the window of the first shot opens about 1.8 µs late.
- **Cause**: the processor executes the instructions one by one, so a command written later is also issued later.
- **What to do**: write the commands in `_body` in the order of their times.

(trouble-gap)=
### Window gap: leave 4 samples between back-to-back windows

- **Symptom**: in continuous readout, the data is all shifted from some point on.
- **Cause**: if the next trigger comes less than 4 samples (13 ns) after a readout window ends, this trigger is dropped.
- **What to do**: make the window length no more than the window period minus 4 readout sample periods (4 × 3.255 ns); see [Continuous readout](#stream-how).

(trouble-restart)=
### After restarting qick-server

- The calibration of the alignment shift becomes invalid; you must [calibrate again](#phase-shift). Wait a few minutes before you calibrate.
- The first program after a restart may read back meaningless data: if you do not calibrate, first run a program once whose result you do not care about.
- The RF board is reset: the two attenuator stages of RF Out each return to 31.75 dB, the attenuator of RF In returns to 31.75 dB, and the DC In amplifier is off. You must set them again.

For the complete steps, see [Firmware and maintenance](#maintenance-restart).

(trouble-common)=
## Common situations

(trouble-numpy)=
### Environment

The QICK library that goes with this manual (0.2.422) needs NumPy 1.26. Compiling a program with NumPy 2 reports `to_int has not been called on this QickParam`. See [Installation and connection](#install-need).

(trouble-channels)=
### Channels that are not available

| Channel | Cause |
|---|---|
| readout 1 | The ADC port it is connected to has no daughter card; using it reports "not connected to an RF signal chain" |
| gen 0–3, gen 8–11 | The corresponding slots have no daughter card |
| Digital pin 4 | Taken by the phase alignment module; the digital pins in `soccfg` are only 0–3 |

(trouble-overload)=
### Input overload

Before each round starts, `acquire` checks whether the ADC reports an overload. An `ADCInterruptError` usually means that the input signal is too large: after you confirm this, increase the input attenuation of RF In, or lower the gain of DC In, or add an attenuator in series externally.

(trouble-nooutput)=
### No output

Check in order:

1. **Attenuators.** After qick-server restarts, the attenuators of RF Out are at 31.75 + 31.75 dB. Set them with `soc.rfb_set_gen_rf(gen, att1, att2)` and check the return value.
2. **DC path.** DC out must first be turned on with `soc.rfb_set_gen_dc(gen)`.
3. **`mixer_freq`.** gen 12–15 must be declared with `mixer_freq=0.0`.
4. **Frequency range.** RF out has almost no output below 100 MHz; use DC out for DC and low frequencies.
5. **Channel numbers.** The program uses generator numbers, not the port numbers on the panel; compare with the [channel map](#hardware-map).

(trouble-nosignal)=
### No signal is read

1. **Window position.** The window must open one loop latency later than the pulse (0.44 µs on the loopback cable). First find the signal with a long window and `acquire_decimated`; see [Find the loop latency](#tutorial-cavity-latency).
2. **Readout configuration.** A dynamic readout (readout 0, 10) needs a configuration defined with `add_readoutconfig` first, and then sent with `send_readoutconfig` before the first window trigger; otherwise the readout frequency is not set.
3. **Matching frequencies.** Give `ro_ch=` to the pulse and `gen_ch=` to the readout configuration; only then are both sides rounded to the same frequency.
4. **Input front end.** For RF In, set the attenuation with `soc.rfb_set_ro_rf`; for DC In, turn on the amplifier with `soc.rfb_set_ro_dc`.

(trouble-rfin)=
### Amplitude jumps in the RF readout

**Symptom**

- For a continuous signal measured on RF In, the amplitude changes suddenly and intermittently; each event lasts from tens of microseconds to a few milliseconds, and the phase shifts at the same time.
- The gain for small signals is lower than for large signals; the amplitude response is not linear.
- The raw data recorded with the DDR4 or MR buffer contains a very strong fixed spectral line, which is there whether or not a signal is present.

**Possible cause**

The receive chain is in self-oscillation. The oscillation and the signal compete for the gain of the amplifier; as soon as the state of the oscillation changes, the amplitude of the signal jumps.

**How to confirm**

Turn off all outputs, record the raw data of RF In with the [MR buffer](#buffers-mr), and compute the spectrum. If there is still a strong spectral line with no input signal, the chain contains an oscillation or external interference. Then replace the input with a 50 Ω load and record once more: if the line is still there, the problem is inside the instrument; if the line disappears, the problem is related to the external cables or components.

**What to do**

- **Average over many shots.** The jumps are intermittent; after averaging their effect is smaller, but it does not disappear completely.
- **Do not rely on the amplitude of a single reading.** For single-shot discrimination or amplitude linearity measurements, the result is not reliable.
- **Identify and reject the jumps.** When the signal under test should be stable, you can treat windows whose amplitude clearly deviates from the median as jumps and reject them; keep the raw data as well.
- **Changing the receive attenuation and the filter settings does not necessarily remove it.**

(trouble-remote)=
### You need direct access to the FPGA registers

The PC can only call the methods that qick-server provides, and methods exposed through `soc.tproc` and `soc.streamer`; it cannot read or write the FPGA registers directly. When you need this, work in Jupyter on the board.

(trouble-library)=
## Where the library documentation differs from the actual behavior

Note these when you consult the docstrings of the QICK library:

| Place | Actual behavior |
|---|---|
| `soc.get_accumulated()`, `soc.get_decimated()` | `length` must be given, and must be less than the buffer length. Without it, the call always raises an error |
| `op` of `cond_jump` | The documentation says `"AND"`, `"ASR"`; the code accepts only `"&"`, `">>"` |
| Documentation of `rfb_set_dac_filter` / `rfb_set_adc_filter` | "ADC" and "DAC" are swapped |
| `soc.poll_data()` | The documentation says it returns `(data, stats)`; it actually returns `(length, data)` |
| `soc.set_iq()` | The documentation says `ch` is the generator number; it is actually the number of the constant-IQ block (this firmware does not have this block) |
| Register reset of the time tagger | Commented out in the driver |
