# Cavity readout

This tutorial sends a probe signal to a microwave cavity (or any two-port device) and reads back the amplitude and phase of the transmitted signal. First run the whole procedure with a loopback cable in place of the cavity, then connect the real device.

## Wiring

```text
RF out 0 (gen 4) ──► attenuation ──► cavity ──► (amplifier) ──► RF in 0 (readout 0)
```

To run the procedure the first time, use a loopback cable with a 15 dB attenuator in place of the cavity.

:::{admonition} Check the level before you connect an amplifier
:class: danger

This manual has no data for the maximum allowed input level of RF In. Check the hardware documentation of the RF board before you connect. When you connect the cavity and the amplifier, start with high attenuation (output 31.75 + 31.75 dB, input 31.75 dB). Reduce the attenuation step by step only after you confirm that the level is within the allowed range. A reading below full scale (about 4840 ADC units) does not prove that the input level is safe, and neither does an `acquire` call that raises no `ADCInterruptError`.
:::

(tutorial-cavity-latency)=
## Step 1: find the loop latency

The signal needs time to travel from the output port to the input port and into the readout block. The readout window must open later by this amount. Measure it first: send one pulse, open a long enough window from t = 0, and see when the pulse appears in the trace.

```{literalinclude} ../examples_en/latency.py
:language: python
:caption: examples_en/latency.py
```

```python
soc.rfb_set_gen_rf(4, 30.0, 10.0)
soc.rfb_set_ro_rf(0, 20.0)
iq = prog.acquire_decimated(soc, rounds=1, progress=False)[0]
t = prog.get_time_axis(ro_index=0)
amp = np.hypot(iq[:, 0], iq[:, 1])
assert amp.max() > 5 * amp[:20].mean(), "No pulse in the window: check the wiring, the attenuation and the window"
latency = t[np.argmax(amp > amp.max() / 2)] - 0.5      # µs; the pulse plays at t = 0.5, take the half-maximum point of the leading edge
```

**Expected result**: with the loopback cable, the trace shows a 1 µs-wide plateau, and `latency` is about 0.44 µs. Measure again after you connect the cavity and the cables: the latency changes, and the leading edge also carries the ring-up of the cavity. All later steps use the value you measured.

(tutorial-cavity-single)=
## Step 2: single-point readout

The program in [Quick start](#quickstart-readout) is a single-point readout: a 2 µs probe pulse, with the window opened in the middle of the pulse. Change `LATENCY` in the example file to the value measured in the previous step and run the file again, so that `prog` becomes the single-point readout program:

```python
exec(open("examples_en/readout_loopback.py", encoding="utf-8").read())
iq = prog.acquire(soc, rounds=1, progress=False)[0][0]     # (I, Q), average of 200 repetitions
amplitude = np.hypot(*iq)
phase = np.degrees(np.arctan2(iq[1], iq[0]))
```

- Amplitude and phase are both relative to the generator. The phase includes a fixed offset from the cable delay.
- The pulse must be longer than the response time of the cavity. Open the window after the signal has settled.
- Specify `ro_ch=` when you define the pulse and `gen_ch=` when you define the readout configuration. Only then are the two frequencies rounded to the same grid point, and the phase you read back does not drift with time. Phase repeatability between program loads is a separate issue; see [Phase repeatability](#phase).

**Expected result**: with the loopback cable and the attenuation settings above, the amplitude is about 890. When you run it repeatedly, the amplitude stays almost the same. The phase is different after every program load unless you use [phase alignment](#phase).

(tutorial-cavity-sweep)=
## Step 3: frequency sweep

Let the instrument sweep the probe frequency itself. The generator frequency and the readout frequency change together. Before running the program, change `latency` in the example's `cfg` to the value measured in step 1. The window starts at `latency + settle`, has the length `window`, and must lie completely inside the probe pulse (length `pulse`). All units are µs:

```{literalinclude} ../examples_en/spectroscopy.py
:language: python
:caption: examples_en/spectroscopy.py
```

```python
iq = prog.acquire(soc, rounds=1, progress=False)[0][0]       # (number of points, 2)
freqs = prog.get_pulse_param("probe", "freq", as_array=True)  # actual frequency points, MHz
s21 = iq[:, 0] + 1j * iq[:, 1]
```

- **Remove the cable delay.** The part of the phase that changes linearly with frequency comes from the delay τ: `s21 * np.exp(2j * np.pi * freqs * tau)`, with τ in µs and the frequency in MHz.
- **Frequency step.** The step is rounded to the frequency grid common to the generator and the readout. Use the values returned by `get_pulse_param`.
- **Normalization.** First sweep without the cavity, with the same frequency points and settings, as a reference for the frequency response of the loop. Then divide the cavity sweep by the reference sweep, point by point. With the loopback cable, the amplitude changes by less than 8 % within 2860–2880 MHz.

(tutorial-cavity-time)=
## Step 4: look at the time response of the cavity

You can see the ring-up and decay of the cavity directly in the trace:

| Time range | Method | Time resolution |
|---|---|---|
| Up to 13 µs | `acquire_decimated` | 3.26 ns |
| Longer, up to 3.5 s | [DDR4 buffer](#buffers-ddr4) | 3.26 ns |
| Fast features in a window of up to 3 µs | [MR buffer](#buffers-mr) | 0.41 ns |

The noise of a single trace is much larger than that of the integrated readout (about 180 ADC units per point in loopback, with a signal of 890 ADC units). To average the I and Q traces over several rounds, add the [phase-alignment preamble](#phase-preamble) at the start of the program and then average with `rounds`. Averaging over several rounds without the preamble [loses amplitude](#readouts-decimated).

(tutorial-cavity-combined)=
## Step 5: combine with spin-control pulses

The probe signal sent to the cavity, the microwave drive for the spins, and the laser gate can be written in the same program and scheduled by the same processor:

```python
def _body(self, cfg):
    self.pulse(ch=13, name="laser", t=0.0)                   # laser initialization
    self.pulse(ch=5, name="pi", t=15.0 + SKEW)               # drive the spins (gen 5), SKEW = 0.0223 µs
    self.pulse(ch=4, name="probe", t=15.2 + SKEW)            # probe signal of the cavity (gen 4)
    self.trigger(ros=[0], t=15.2 + SKEW + cfg["latency"] + cfg["settle"])
```

The `t` in the code is the time of the command. gen 4 and gen 5 are on the same RF Out daughter card and use the same clock, so commands at the same time are output at the same time. When you time them relative to the laser gate (DC out), send both RF commands later by `SKEW` (about 22 ns; see [Pulse sequences](#tutorial_sequence)), and delay the readout-window trigger by the same amount.

(tutorial-cavity-multi)=
## Read several frequencies at the same time

<span class="st lib">Experimental</span>

To read several cavities at the same time:

- **Receive**: connect the signal to RF in 1 and use readout 2–9. Set one frequency for each channel (bandwidth 38.4 MHz); see [8-channel filter-bank (PFB) readout](#readouts-pfb).
- **Transmit**: gen 4–7 each send one frequency, combined externally, so at most 4 probe frequencies are sent at the same time. The 8 receive channels do not increase the number of transmitted frequencies.
