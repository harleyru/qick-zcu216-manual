# Photon counting

This tutorial opens two counting windows (signal and reference) in each sequence period and accumulates counts over many periods to get the total counts of the two windows and the contrast. The detector outputs one electrical pulse for each photon it detects. Connect the detector output to DC in 0.

## Wiring

| Signal | Port | Channel |
|---|---|---|
| Pulse output of the detector | DC in 0 | readout 10 |
| Laser gate | DC out 1 | gen 13 |

Without a detector, connect DC out 0 (gen 12) to DC in 0 and generate test pulses with the [edge counting example](#counting-edge).

:::{admonition} Check the level before you connect a detector
:class: danger

This manual has no data for the maximum allowed input level of DC In. Before you connect the detector, check the hardware documentation of the RF board, check the detector's peak pulse voltage under the actual load (including overshoot) against the specified maximum input level, and add attenuation if necessary. The examples in this manual use a 0.19 V pulse. This is not the input limit.
:::

(tutorial-counting-look)=
## Step 1: look at the pulse and set the thresholds

First use trace mode to see how high and how wide the detector pulses are and how large the baseline noise is. The program below only opens one 10 µs window and sends no pulse. With the detector connected, acquire several times until the trace contains one complete pulse and a section of baseline without a pulse. Do not use a trace without a pulse to set the thresholds. To test with a loopback cable, use the [edge counting example](#counting-edge) instead. It sends its own test pulses.

```{literalinclude} ../examples_en/look.py
:language: python
:caption: examples_en/look.py
```

```python
soc.rfb_set_ro_dc(10, 0.0)                    # input gain 0 dB; increase it for a small signal (maximum 26 dB)
trace = prog.acquire_decimated(soc, rounds=1, progress=False)[0][:, 0]     # I column, ADC units
```

Read three numbers from the trace: baseline, pulse height, noise (rms). Then choose:

| Threshold | Value | Do not |
|---|---|---|
| `high_threshold` | baseline + 50 % of the pulse height | Set it less than 10 % of the pulse height above the baseline (ringing is counted); set it less than 5 times the noise above the baseline (false counts) |
| `low_threshold` | baseline + 25 % of the pulse height | Set it above `high_threshold` |

Typical values with the test pulse: baseline −81 ADC units, pulse height 2662 ADC units, noise 3.7 ADC units. The corresponding thresholds are 1250 and 585. These are example values. After you change the detector, the termination or the gain, calculate them again from your own trace and enter them in `cfg["high"]` and `cfg["low"]` of the program.

(tutorial-counting-program)=
## Step 2: counting program with two windows

```{literalinclude} ../examples_en/signal_reference.py
:language: python
:caption: examples_en/signal_reference.py
```

- `delay` is the time (µs) by which the counting window opens later than the laser gate command. It should equal the sum of the delays of the optical path, the detector, the cables and the instrument itself. With the loopback cable it is 0.452 µs. Determine it again after you connect the real optical path.
- Window 1 reads the result of the dark time at the end of the previous shot (the reference section). Window 2 reads the result between the two laser pulses of this shot (the signal section). Window 1 of the first shot of every round is not preceded by a microwave pulse; for a strict comparison, discard the count from that window.
- Write the commands in order of their `t`, from early to late. After you add microwave pulses, check that they fall after the previous laser turn-off and before the next laser turn-on. If they do not fit, increase `block`.
- `final_delay=None, final_wait=0`: no extra wait is inserted between repetitions. The length of one repetition is exactly `2 × block`.

(tutorial-counting-read)=
## Step 3: run in rounds and fetch the counts

One round has at most 4095 repetitions (the buffer holds 8191 values, 2 per repetition). After each round, fetch the counts of each window with `read_accumulated`:

```python
import numpy as np
from readback import read_accumulated         # helper module of the manual, see "Installation and connection"

REPS = 4000                                   # same as reps when the program was constructed
total = np.zeros(2, dtype=np.int64)
for _ in range(250):                          # 250 rounds × 4000 repetitions = one million repetitions
    prog.acquire(soc, rounds=1, progress=False)
    counts = read_accumulated(soc, 10, REPS * 2)[:, 0]
    total += counts.reshape(REPS, 2).sum(axis=0)

reference, signal = total                     # window 1 is the reference, window 2 is the signal
contrast = (signal - reference) / (signal + reference)     # the denominator is zero when neither window has counts: check the thresholds and windows first
```

:::{admonition} Do not use the return value of acquire for counting
:class: warning

In the data that `acquire` itself returns, about one value in every 800 is replaced by a neighboring value. With two windows per repetition, the replacement value comes from the other window, so signal and reference mix. `read_accumulated` does not have this problem. For the cause, see [Get the data of every shot](#acquire-raw).
:::

**Speed**: in this example each repetition takes 32 µs. The sequence run time for one million repetitions is 32 s, plus the time to fetch the data in each round.

(tutorial-counting-live)=
## Watch the count rate live

When you align the optics or look for the sample, you need an uninterrupted count-rate curve. Use [continuous readout](#stream): the windows follow one another, with a 13 ns gap between windows during which no pulses are counted, and the PC fetches the data in batches while the program runs.

(tutorial-counting-limits)=
## Limits

| Limit | Description |
|---|---|
| Narrowest pulse | The narrowest pulse that is counted accurately is 7 ns (typical value). The readout channel has one sample every 3.26 ns, so narrower pulses can be missed |
| Pulse spacing | Two pulses are separated when they are at least 7 ns apart and the signal returns below the low threshold. At shorter spacings, some pulses are missed |
| Fluorescence trace versus time | Edge counting gives only the total within the window. For a trace, move the window position point by point, or use the [time tagger](#counting-tagger) |
| Accumulation on the board | The processor cannot read the result of readout 10. The counts can only be accumulated after the PC fetches them |
