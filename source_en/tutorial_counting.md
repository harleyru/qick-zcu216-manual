# Photon counting

In this tutorial, you open two counting windows (signal and reference) in each sequence period and accumulate counts over many periods to get the total counts and contrast. The detector outputs one electrical pulse for each photon it detects. Connect its output to DC in 0.

## Wiring

| Signal | Port | Channel |
|---|---|---|
| Detector pulse output | DC in 0 | readout 10 |
| Laser gate | DC out 1 | gen 13 |

If you do not have a detector, connect DC out 0 (gen 12) to DC in 0 and generate test pulses with the [edge counting example](#counting-edge).

:::{admonition} Check the level before you connect a detector
:class: danger

This manual does not list the maximum allowed input level for DC In. Before you connect a detector, look up the limit in the RF board hardware documentation, compare it against the detector's peak pulse voltage under the actual load (including overshoot), and add attenuation if necessary. The examples in this manual use a 0.19 V pulse, which is not the input limit.
:::

(tutorial-counting-look)=
## Step 1: look at the pulse and set the thresholds

First use trace mode to check the detector pulse height, pulse width, and baseline noise. The program below opens only one 10 µs window and sends no pulse. With the detector connected, acquire several times until a trace captures one complete pulse and a pulse-free section of baseline. Do not set the thresholds from a trace without a pulse. If you test with a loopback cable, use the [edge counting example](#counting-edge) instead, because it sends its own test pulses.

```{literalinclude} ../examples_en/look.py
:language: python
:caption: examples_en/look.py
```

```python
soc.rfb_set_ro_dc(10, 0.0)                    # input gain 0 dB; increase it for a small signal (maximum 26 dB)
trace = prog.acquire_decimated(soc, rounds=1, progress=False)[0][:, 0]     # I column, ADC units
```

Read the baseline, pulse height, and noise (rms) from the trace, then choose the thresholds:

| Threshold | Value | Do not |
|---|---|---|
| `high_threshold` | baseline + 50 % of the pulse height | Set it less than 10 % of the pulse height above the baseline, which counts ringing, or less than 5 times the noise above the baseline, which causes false counts |
| `low_threshold` | baseline + 25 % of the pulse height | Set it above `high_threshold` |

With the test pulse, typical values are a baseline of −81 ADC units, a pulse height of 2662 ADC units, and 3.7 ADC units of noise, giving thresholds of 1250 and 585. These are example values. After you change the detector, termination, or gain, recalculate them from your own trace and enter them in `cfg["high"]` and `cfg["low"]` of the program.

(tutorial-counting-program)=
## Step 2: counting program with two windows

```{literalinclude} ../examples_en/signal_reference.py
:language: python
:caption: examples_en/signal_reference.py
```

- `delay` is the time in µs from the laser gate command to the opening of the counting window. It should equal the sum of the delays from the optical path, detector, cables, and instrument. With the loopback cable it is 0.452 µs. Determine it again after you connect the real optical path.
- Window 1 reads the dark time at the end of the previous shot (the reference section), and window 2 reads the interval between the two laser pulses of this shot (the signal section). Because no microwave pulse precedes window 1 of the first shot in each round, discard that count for a strict comparison.
- Write the commands in order of `t`, from early to late. After you add microwave pulses, check that they fall after the previous laser turn-off and before the next laser turn-on. Increase `block` if they do not fit.
- Setting `final_delay=None, final_wait=0` inserts no extra wait between repetitions, so one repetition is exactly `2 × block` long.

(tutorial-counting-read)=
## Step 3: run in rounds and fetch the counts

One round can have at most 4095 repetitions because the buffer holds 8191 values and each repetition uses 2. After each round, fetch the counts of each window with `read_accumulated`:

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

In the data returned directly by `acquire`, about one value in every 800 is replaced by a neighboring value. When each repetition has two windows, that neighbor comes from the other window, so signal and reference mix. `read_accumulated` does not have this problem. See [Get the data of every shot](#acquire-raw) for the cause.
:::

In this example, each repetition takes 32 µs. The sequence runs for 32 s over one million repetitions, plus the time to fetch the data in each round.

(tutorial-counting-live)=
## Watch the count rate live

When you align the optics or look for the sample, you need an uninterrupted count-rate curve. Use [continuous readout](#stream), where windows follow one another with a 13 ns non-counting gap between them, and the PC fetches the data in batches while the program runs.

(tutorial-counting-limits)=
## Limits

| Limit | Description |
|---|---|
| Narrowest pulse | The narrowest pulse that the channel counts accurately is 7 ns (typical value). Because the readout channel samples once every 3.26 ns, it can miss narrower pulses |
| Pulse spacing | The readout resolves two pulses when they are at least 7 ns apart and the signal returns below the low threshold. At shorter spacings, the readout misses some pulses |
| Fluorescence trace versus time | Edge counting returns only the total within the window. To get a trace, move the window position point by point, or use the [time tagger](#counting-tagger) |
| Accumulation on the board | The processor cannot read the result of readout 10, so you can only accumulate the counts after the PC fetches them |
