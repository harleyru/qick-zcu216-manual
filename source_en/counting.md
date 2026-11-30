# Counting and time tagging

The two ports of the DC In daughter card are intended for "one pulse per event" signals such as those of a single-photon detector. They are connected differently:

| Port | Module | What it gives |
|---|---|---|
| DC in 0 | Edge counter of readout 10 | Number of pulses in each window |
| DC in 1 | Time tagger <span class="st lib">Experimental</span> | Arrival time of each pulse |

:::{admonition} Check the signal level before you connect a detector
:class: danger

This manual has no data on the maximum allowed input level of DC In. Before you connect a detector, consult the hardware documentation of the RF board, verify that the detector's peak pulse voltage under the actual load (including overshoot) is within the specified input limit, and add attenuation if necessary. The examples in the manual use 0.19 V pulses; this is not the input limit.
:::

(counting-edge)=
## Edge counting

When you declare a readout channel with `edge_counting=True`, it no longer integrates inside the window; instead, it counts the number of times the signal crosses the threshold.

```{literalinclude} ../examples_en/edge_count.py
:language: python
:caption: examples_en/edge_count.py
```

The example generates test pulses on DC out 0 and sends them through a loopback cable to DC in 0. Run it and read back the count of each window:

```python
from readback import read_accumulated         # the manual's helper module

soc.rfb_set_gen_dc(12)                        # for the test pulses: enable DC out 0
soc.rfb_set_ro_dc(10, 0.0)                    # input gain of DC in 0: 0 dB
prog.acquire(soc, rounds=1, progress=False)
counts = read_accumulated(soc, 10, 1000)[:, 0]    # one window per shot: 1000 count values
```

**Expected result**: all 1000 values are 5. If not, first look at the input pulses in time trace mode, then adjust the thresholds; the thresholds in the example are set for the loopback test pulses.

(counting-thresholds)=
### Two thresholds

| Parameter | Effect |
|---|---|
| `high_threshold` | When the signal rises above it, one count is registered |
| `low_threshold` | When the signal falls below it, the counter re-arms |

The hysteresis between the two thresholds prevents one pulse from being counted twice. The thresholds are given in the ADC units of the readout channel output, the same scale as the trace you see with `acquire_decimated`.

Steps to set the thresholds:

1. Use `acquire_decimated` to look at the pulse height, the baseline and the noise; for the method, see the tutorial [Photon counting](#tutorial-counting-look).
2. Set `high_threshold` to the baseline plus 30 %–60 % of the pulse height. It must be at least five times the noise level above the baseline, and not lower than 10 % of the pulse height.
3. Set `low_threshold` midway between the baseline and `high_threshold` (when the baseline is close to zero, that is about half of `high_threshold`), and confirm that the signal returns below it after the pulse ends.

| Position of `high_threshold` | Result |
|---|---|
| 10 %–90 % of the pulse height | Counts are accurate |
| 2 %–5 % of the pulse height | Overcounting: the ringing after the pulse edge is counted |
| 5 times the noise above the baseline or higher (no pulses) | No false counts |
| 3 times the noise above the baseline (no pulses) | False counts |

(counting-rules)=
### Rules of use

- **Write commands in time order.** First call `trigger` to open the window, then write the pulses that come after it.
- **Read the data with `read_accumulated`**, not from the return value of `acquire`; for the reason, see [Get the data of every shot](#acquire-raw).
- **The processor cannot read the result of readout 10.** The counter counts the pulses in each window on the board, but the timing processor cannot read this result: you cannot add up the counts of the windows on the board or use them for a conditional jump; only the PC can read them back.
- The count of each window is a 32-bit value.
- You can open several windows in one shot; each one counts separately. Leave a gap of 4 samples between adjacent windows; see [Window gap](#trouble-gap).

For the performance, see [Specifications](#specs-dcin): pulses 7 ns apart are resolved, and all 200 pulses in one window are counted.

(counting-tagger)=
## Time tagger

<span class="st lib">Experimental</span> The interface can be called, but the event detection and the unit of the time tags have not been checked against a signal. Before use, feed a pair of pulses with a known spacing into DC in 1 and check the number of detected events and the time interval.

The time tagger compares the input with a threshold and records the time of every threshold crossing.

| Item | Value |
|---|---|
| Input | DC in 1 |
| Time tag memory | 4096 tags |
| Sample memory | 16384 points (trace segments around each event) |
| Start | `trigger(tts=[0], t=..., width=...)` in the program |
| ADC sample interval | 0.407 ns |
| Interpolation | Up to 4 bits |

```{literalinclude} ../examples_en/timetagger.py
:language: python
:caption: examples_en/timetagger.py
```

```python
soc.tt_config(0, threshold=1500, wr_smp=32, filt=False, slope=False, invert=False, interp=4, deadtime=5)
soc.tt_arm(0)
prog.run_rounds(soc, progress=False)
tags = soc.tt_readmem(0, "TAG0")          # int32 array; reading clears the memory
soc.tt_disarm(0)
```

`tt_config(blk, threshold, wr_smp=32, filt=False, slope=False, invert=False, interp=0, deadtime=5)`:

| Parameter | Description |
|---|---|
| `threshold` | Threshold, ADC units, −32768 to 32767 |
| `wr_smp` | Number of sample groups saved per event (8 points per group), 1–32 |
| `filt` | Smooths the input over 2 points before the comparison |
| `slope` | Triggers on the difference between two adjacent points. This firmware version does not have this comparator; setting it to `True` raises an error |
| `invert` | Inverts the input (negative pulses) |
| `interp` | Number of interpolation bits, 0–4 |
| `deadtime` | Dead time, 5–255 clock cycles (3.255 ns per cycle). The value is a compromise between two limits: too short, and one pulse triggers twice; too long, and adjacent events are missed |

Values of `mem` in `tt_readmem(blk, mem)`:

| `mem` | Contents |
|---|---|
| `"TAG0"` | Time tags |
| `"ARM"` | Number of events in each armed interval, one entry per interval |
| `"SMP"` | Samples |

When a memory is full, a warning says that data may be lost.

:::{admonition} Two points not yet confirmed
:class: warning

- **The unit of the time tags.** Inferred from the library source code, it is `ADC sampling interval / 2^(number of interpolation bits)`, that is, about 25 ps per unit with 4-bit interpolation. Before use, check it with pulses of a known spacing.
- **`tt_reset`.** It only clears the readable memories; the register reset in the driver is commented out.
:::

(counting-compare)=
## On-board counting or an external time tagger

| | On-board edge counting | External time tagger |
|---|---|---|
| Extra instrument and sync cable | Not needed | Needed |
| Timing between the window and the pulse sequence | Timed by the same processor, fixed | Aligned through a sync signal |
| Data you get | One count per window | Full arrival-time histogram |
| Time trace of the fluorescence | Move the window position point by point | Obtained directly |

With an external time tagger, give it a sync signal from the digital pins (SPARE 0–3); see [Digital pins](#tproc-pins).
