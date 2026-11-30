# Quick start

Four steps: send a pulse and see it on an oscilloscope; read back a signal; look at a time trace; turn off the outputs. Before you start, complete the [connection](#install-connect) to get `soc` and `soccfg`.

(quickstart-pulse)=
## Step 1: Send a pulse

**Wiring**: Connect RF out 1 to oscilloscope CH1 and DC out 1 to CH2, with both oscilloscope inputs set to 50 Ω. The synchronization pulse on digital pin 0 is available at the panel's SPARE0 connector (1.8 V logic); you can leave it unconnected if you do not need to observe it.

The program below sends a 100 ns pulse at 2.87 GHz on RF out 1, a 3 µs level on DC out 1 and a sync pulse on digital pin 0, and repeats 1000 times.

```{literalinclude} ../examples_en/pulse_const.py
:language: python
:caption: examples_en/pulse_const.py
```

A program has two parts: `_initialize` declares the channels to use and defines the pulses; `_body` describes one repetition in time order. Time is in microseconds, frequency is in MHz, and gain is from −1 to 1.

The example files in the manual all assume that `soccfg` already exists, and they end with `prog = ...`. Run the file contents after the connection code:

```python
exec(open("examples_en/pulse_const.py", encoding="utf-8").read())      # replace the path with the location of your examples directory
```

Before enabling the outputs, set the RF attenuators and open the DC path, and then run:

```python
soc.rfb_set_gen_rf(5, 20.0, 10.0)      # the two attenuator stages of gen 5: 20 dB + 10 dB
soc.rfb_set_gen_dc(13)                 # open the DC output path of gen 13
prog.run_rounds(soc, progress=False)   # returns after playing 1000 times
```

**Expected result**: With the oscilloscope triggered on the rising edge of CH2, CH2 shows a 3 µs level (about 0.2 V), and CH1 shows a 100 ns microwave pulse about 5 µs after the start of the level, about 0.3 V peak to peak (about −6.6 dBm).

(quickstart-readout)=
## Step 2: Read back a signal

**Wiring**: First [turn off the outputs](#quickstart-stop), then connect RF out 0 to RF in 0 through a 15 dB attenuator. 15 dB is the configuration of this example, not a safety threshold: before you connect another signal source, read [Confirm the level before you connect a signal source](#hardware-cards).

The program sends a 2 µs pulse on RF out 0 (gen 4) and opens a 1 µs integration window in the middle of the pulse. The signal takes 0.44 µs to travel from the output back to the readout channel (the loop latency). The window opens 0.5 µs after the signal arrives, so the trigger is at `t = 0.44 + 0.5`. After you change the cable or connect a device, measure the loop latency again.

```{literalinclude} ../examples_en/readout_loopback.py
:language: python
:caption: examples_en/readout_loopback.py
```

Run this example file in the same Python session. It defines the `Loopback` class and replaces `prog` with an instance of it:

```python
import numpy as np

exec(open("examples_en/readout_loopback.py", encoding="utf-8").read())
soc.rfb_set_gen_rf(4, 30.0, 10.0)      # the two attenuator stages of gen 4: 30 dB + 10 dB
soc.rfb_set_ro_rf(0, 20.0)             # input attenuation of readout 0: 20 dB
iq = prog.acquire(soc, rounds=1, progress=False)
i, q = iq[0][0]                        # readout index 0, window index 0: the average of 200 repetitions
print(np.hypot(i, q))
```

`acquire` returns one pair of I, Q values (the in-phase and quadrature components) for each readout window, not a point-by-point trace. This example first averages the samples within the window and then averages over the 200 repetitions; the result is in ADC units.

**Expected result**: With the wiring and attenuation settings above, the amplitude is about 890. With different attenuation or cables, the reading changes accordingly.

(quickstart-trace)=
## Step 3: Look at the time trace

Use a different acquisition method to get I and Q for every sample in the window. In this example each window has about 307 points, and the total number of points for 200 repetitions exceeds the 4096-point decimated buffer, so change `reps` to 1. Keep the wiring and the `Loopback` class from step 2:

```python
prog1 = Loopback(soccfg, reps=1, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
iq = prog1.acquire_decimated(soc, rounds=1, progress=False)[0]     # shape (number of points, 2)
t = prog1.get_time_axis(ro_index=0)                                # µs
amp = np.hypot(iq[:, 0], iq[:, 1])
print(len(t), (t[1] - t[0]) * 1e3, amp.mean(), amp.std())         # number of points, point spacing (ns), mean and fluctuation of the amplitude
```

**Expected result**: 307 points, 3.26 ns between adjacent points, a mean amplitude around 890, and a standard deviation across points of about 150–180. The zero of `t` is the moment the window opens. Plot `amp` against `t` with matplotlib to see the trace directly. To see the leading and trailing edges of the pulse, make the window in the program longer and open it earlier; see [Find the loop latency](#tutorial-cavity-latency).

(quickstart-stop)=
## Step 4: Turn off the outputs

After a program finishes playing, the generators return to zero output automatically (except a pulse in periodic mode, which keeps playing). After you finish an experiment, or if the program is running in an infinite loop or an error occurs partway through, finish with the three steps below:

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

- The structure of a program and how times are calculated: [Software overview](#software).
- Complete examples: [Tutorials](#tutorials).
- The parameters of every method: [Programming interface](#api).
