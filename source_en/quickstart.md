# Quick start

This chapter takes you through four steps: send a pulse and see it on an oscilloscope, read back a signal, view a time trace, and turn off the outputs. Before you start, complete the [connection](#install-connect) to get `soc` and `soccfg`.

(quickstart-pulse)=
## Step 1: Send a pulse

**Wiring**: Connect RF out 1 to oscilloscope CH1 and DC out 1 to CH2, and set both inputs to 50 Ω. The synchronization pulse from digital pin 0 appears on the panel's SPARE0 connector (1.8 V logic). Leave it unconnected if you do not need to observe it.

This program sends a 100 ns pulse at 2.87 GHz on RF out 1, a 3 µs level on DC out 1, and a sync pulse on digital pin 0, repeating 1000 times.

```{literalinclude} ../examples_en/pulse_const.py
:language: python
:caption: examples_en/pulse_const.py
```

Every program has two parts. You declare the channels and define the pulses in `_initialize`, and write one repetition in time order inside `_body`. Time is in microseconds, frequency is in MHz, and gain runs from −1 to 1.

All example files in this manual assume `soccfg` already exists and end with `prog = ...`. Run the file right after your connection code:

```python
exec(open("examples_en/pulse_const.py", encoding="utf-8").read())      # replace the path with the location of your examples directory
```

Before enabling the outputs, set the RF attenuators and open the DC path, then run:

```python
soc.rfb_set_gen_rf(5, 20.0, 10.0)      # the two attenuator stages of gen 5: 20 dB + 10 dB
soc.rfb_set_gen_dc(13)                 # open the DC output path of gen 13
prog.run_rounds(soc, progress=False)   # returns after playing 1000 times
```

**Expected result**: Trigger the oscilloscope on the rising edge of CH2. CH2 shows a 3 µs level (about 0.2 V), and CH1 shows a 100 ns microwave pulse about 5 µs after the level starts, at about 0.3 V peak to peak (about −6.6 dBm).

(quickstart-readout)=
## Step 2: Read back a signal

**Wiring**: [Turn off the outputs](#quickstart-stop) first, then connect RF out 0 to RF in 0 through 45 dB of attenuation. This 45 dB value only applies to this example and is not a safety threshold. Before connecting another signal source, read [Confirm the level before you connect a signal source](#hardware-cards).

The program sends a 2 µs pulse on RF out 0 (gen 4) and opens a 1 µs integration window in the middle of it. The signal takes 0.44 µs to travel from the output back to the readout channel (the loop latency). Because the window opens 0.5 µs after the signal arrives, the trigger sits at `t = 0.44 + 0.5`. Measure the loop latency again after you change cables or connect a device.

```{literalinclude} ../examples_en/readout_loopback.py
:language: python
:caption: examples_en/readout_loopback.py
```

Run this example file in the same Python session. It defines the `Loopback` class and replaces `prog` with an instance of it:

```python
import numpy as np

exec(open("examples_en/readout_loopback.py", encoding="utf-8").read())
soc.rfb_set_gen_rf(4, 30.0, 10.0)      # the two attenuator stages of gen 4: 30 dB + 10 dB
soc.rfb_set_ro_rf(0, 31.75)            # input attenuation of readout 0: 31.75 dB
soc.rfb_set_ro_filter(0, fc=3.05, bw=0.7, ftype="bandpass")   # RF In filter, 2.70-3.40 GHz band-pass
iq = prog.acquire(soc, rounds=1, progress=False)
i, q = iq[0][0]                        # readout index 0, window index 0: the average of 200 repetitions
print(np.hypot(i, q))
```

`acquire` returns a single I, Q pair (in-phase and quadrature components) for each readout window rather than a point-by-point trace. This example averages the samples within the window first and then averages across all 200 repetitions. The result is in ADC units.

**Expected result**: With the wiring and attenuation above, the amplitude is about 1210. Changing the attenuation or cables changes the reading.

(quickstart-trace)=
## Step 3: Look at the time trace

Switch to a different acquisition method to capture I and Q for every sample in the window. Each window here has about 307 points, so 200 repetitions would exceed the 4096-point decimated buffer. Change `reps` to 1 while keeping the wiring and the `Loopback` class from step 2:

```python
prog1 = Loopback(soccfg, reps=1, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
iq = prog1.acquire_decimated(soc, rounds=1, progress=False)[0]     # shape (number of points, 2)
t = prog1.get_time_axis(ro_index=0)                                # µs
amp = np.hypot(iq[:, 0], iq[:, 1])
print(len(t), (t[1] - t[0]) * 1e3, amp.mean(), amp.std())         # number of points, point spacing (ns), mean and fluctuation of the amplitude
```

**Expected result**: You get 307 points with 3.26 ns between adjacent points, a mean amplitude around 1210, and a standard deviation across points of about 80. Zero on `t` marks the moment the window opens. Plot `amp` against `t` with matplotlib to see the trace directly. To capture the leading and trailing edges of the pulse, lengthen the window and open it earlier, as shown in [Find the loop latency](#tutorial-cavity-latency).

(quickstart-stop)=
## Step 4: Turn off the outputs

Generators return to zero output automatically once a program finishes, though any pulse in periodic mode keeps playing. When you finish an experiment, or if a program runs in an infinite loop or fails partway through, run these three cleanup steps:

```python
soc.stop_tproc()                       # stop the processor
soc.reset_gens()                       # play a zero-amplitude pulse on every generator; the outputs return to zero
for gen in (4, 5):                     # the RF generators you used: leave the attenuators at maximum
    soc.rfb_set_gen_rf(gen, 31.75, 31.75)
```

:::{admonition} Reset the processor before you start it yourself
:class: warning

When you start a program yourself with `soc.start_tproc()`, call `soc.tproc.reset()` first. Without the reset, about one start in three shifts the timing of all channels together by tens of nanoseconds. `acquire` and `run_rounds` already include this step.
:::

## Next steps

- Read [Software overview](#software) for program structure and how times are calculated.
- Browse complete examples in [Tutorials](#tutorials).
- Check method parameters in [Programming interface](#api).
