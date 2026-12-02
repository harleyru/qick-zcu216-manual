# Counting and time tagging

The two ports on the DC In daughter card accept "one pulse per event" signals, such as those from a single-photon detector, and each port connects differently.

| Port | Module | What it gives |
|---|---|---|
| DC in 0 | Edge counter of readout 10 | Number of pulses in each window |
| DC in 1 | Time tagger <span class="st lib">Experimental</span> | Arrival time of each pulse |

:::{admonition} Check the signal level before you connect a detector
:class: danger

This manual does not list the maximum allowed input level for DC In. Before you connect a detector, check the RF board hardware documentation and verify that the detector's peak pulse voltage under the actual load (including overshoot) stays within the specified input limit, and add attenuation if needed. The examples in this manual use 0.19 V pulses, which is not the input limit.
:::

(counting-edge)=
## Edge counting

If you declare a readout channel with `edge_counting=True`, it skips integration inside the window and instead counts how many times the signal crosses the threshold.

```{literalinclude} ../examples_en/edge_count.py
:language: python
:caption: examples_en/edge_count.py
```

The example generates test pulses on DC out 0 and sends them through a loopback cable to DC in 0. Run it and read back the count for each window.

```python
from readback import read_accumulated         # the manual's helper module

soc.rfb_set_gen_dc(12)                        # for the test pulses: enable DC out 0
soc.rfb_set_ro_dc(10, 0.0)                    # input gain of DC in 0: 0 dB
prog.acquire(soc, rounds=1, progress=False)
counts = read_accumulated(soc, 10, 1000)[:, 0]    # one window per shot: 1000 count values
```

**Expected result**: All 1000 values are 5. If not, inspect the input pulses in time trace mode first and then adjust the thresholds. The thresholds in the example are set for the loopback test pulses.

(counting-thresholds)=
### Two thresholds

| Parameter | Effect |
|---|---|
| `high_threshold` | Registers one count when the signal rises above it |
| `low_threshold` | Re-arms the counter when the signal falls below it |

Hysteresis between the two thresholds prevents a pulse from being counted twice. Both thresholds use the ADC units of the readout channel output, on the same scale as the trace returned by `acquire_decimated`.

To set the thresholds:

1. Use `acquire_decimated` to inspect the pulse height, baseline, and noise. See the tutorial [Photon counting](#tutorial-counting-look) for the method.
2. Set `high_threshold` to the baseline plus 30 %–60 % of the pulse height. It must sit at least five times the noise above the baseline and no lower than 10 % of the pulse height.
3. Set `low_threshold` midway between the baseline and `high_threshold`, which is about half of `high_threshold` when the baseline is close to zero. Confirm that the signal drops back below it after the pulse ends.

| Position of `high_threshold` | Result |
|---|---|
| 10 %–90 % of the pulse height | Accurate counts |
| 2 %–5 % of the pulse height | Overcounting, because ringing after the pulse edge is counted |
| 5 times the noise above the baseline or higher (no pulses) | No false counts |
| 3 times the noise above the baseline (no pulses) | False counts |

(counting-rules)=
### Rules of use

- Write commands in time order. Call `trigger` to open the window first, then write the pulses that follow it.
- Read the data with `read_accumulated` instead of using the return value of `acquire`, for the reason explained in [Get the data of every shot](#acquire-raw).
- The timing processor (tProc) cannot read the result of readout 10. While the counter tallies the pulses in each window on the board, the timing processor has no access to that count. You cannot add window counts together on the board or use them for a conditional jump, and only the PC can read them back.
- Each window count is a 32-bit value.
- You can open several windows in one shot, and each counts separately. Leave a gap of 4 samples between adjacent windows, as noted in [Window gap](#trouble-gap).

Pulses 7 ns apart are resolved, and all 200 pulses in one window are counted. Full results are in [Specifications](#specs-dcin).

(counting-tagger)=
## Time tagger

<span class="st lib">Experimental</span> You can call the interface, but event detection and the time tag unit have not been checked against a signal. Before use, feed a pair of pulses with a known spacing into DC in 1 and check the number of detected events and the time interval.

The time tagger compares the input against a threshold and records the time of every threshold crossing.

| Item | Value |
|---|---|
| Input | DC in 1 |
| Time tag memory | 4096 tags |
| Sample memory | 16384 points (trace segments around each event) |
| Start | `trigger(tts=[0], t=..., width=...)` in the program |
| ADC sample interval | 0.407 ns |
| Interpolation | Up to 4 bits, 0 recommended |

```{literalinclude} ../examples_en/timetagger.py
:language: python
:caption: examples_en/timetagger.py
```

```python
soc.tt_config(0, threshold=1500, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)
soc.tt_arm(0)
prog.run_rounds(soc, progress=False)
tags = soc.tt_readmem(0, "TAG0")          # int32 array; reading clears the memory
soc.tt_disarm(0)
```

Parameters of `tt_config(blk, threshold, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)`:

| Parameter | Description |
|---|---|
| `threshold` | Threshold in ADC units, −32768 to 32767 |
| `wr_smp` | Number of sample groups saved per event (8 points per group), 1–32 |
| `filt` | Smooths the input over 2 points before comparison |
| `slope` | Triggers on the difference between two adjacent points. This firmware version lacks that comparator, so setting it to `True` raises an error |
| `invert` | Inverts the input (negative pulses) |
| `interp` | Number of interpolation bits, 0–4, set it to 0 (see the note below) |
| `deadtime` | Dead time, 5–255 clock cycles (3.255 ns per cycle). If it is too short, one pulse triggers twice, and if it is too long, adjacent events are missed |

Values of `mem` in `tt_readmem(blk, mem)`:

| `mem` | Contents |
|---|---|
| `"TAG0"` | Time tags |
| `"ARM"` | Number of events in each armed interval, one entry per interval |
| `"SMP"` | Samples |

When a memory fills up, a warning states that data may be lost.

:::{admonition} About the interpolation bits
:class: warning

Time tags count ADC samples on DC in 1, where one sample is 0.407 ns. When `interp` is set to n bits, each sample is split into 2^n units, so one unit is 0.407 ns / 2^n. In this firmware version, however, the interpolation bits do not give the time between two samples. The interpolation divides the threshold by a sample taken after the crossing instead of by the samples on both sides of it, so the value of these bits follows the threshold and the pulse height and not the arrival time. The resolution is therefore one ADC sample, 0.407 ns.

With `interp` = 2 or 4, when the threshold crossing falls on the first sample of a clock cycle (the module handles 8 samples per clock cycle), a tag comes out exactly 8 samples (3.26 ns) late, which on average is one tag in 8. With `interp` = 0, 1, or 3, the tags are correct. The cause is one line in the tag calculation of the module (file `qtt_tag_calc.sv`), where the condition `cfg_inter_i & enc_zero` tests only the lowest bit of `interp`. It is reported to the QICK developers as issue [openquantumhardware/qick#453](https://github.com/openquantumhardware/qick/issues/453).

Setting `interp=0` is recommended, so the tags count ADC samples directly. Tags already recorded with `interp` = 2 or 4 can be corrected.

```python
# Subtract 8 samples from tags whose 3 bits above the interpolation bits are 7
interp = 4
word = 8 << interp
tags = tags - (((tags >> interp) & 7) == 7) * word
```
:::

:::{admonition} One point not yet confirmed
:class: warning

- **`tt_reset`.** It only clears the readable memories, and the register reset in the driver is commented out.
:::

(counting-compare)=
## On-board counting or an external time tagger

| | On-board edge counting | External time tagger |
|---|---|---|
| Extra instrument and sync cable | Not needed | Needed |
| Timing between the window and the pulse sequence | Fixed, timed by the same processor | Aligned through a sync signal |
| Data you get | One count per window | Full arrival-time histogram |
| Time trace of the fluorescence | Move the window position point by point | Obtained directly |

If you use an external time tagger, send it a sync signal from the digital pins (SPARE 0–3). See [Digital pins](#tproc-pins).
