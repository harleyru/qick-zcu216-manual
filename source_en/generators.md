# Signal generators

A generator turns a command specifying the pulse shape, start time, frequency, phase, and amplitude into DAC output. Two kinds are available in this firmware version: the full-speed generators on RF Out (gen 4–7) and the interpolated generators on DC Out (gen 12–15).

(generators-steps)=
## Three steps: declare, define, play

```python
self.declare_gen(ch=5, nqz=1)                                   # 1. declare which generator to use
self.add_pulse(ch=5, name="mw", style="const", freq=2870.0,     # 2. define a named pulse
               phase=0.0, gain=0.8, length=0.1)
self.pulse(ch=5, name="mw", t=5.0)                              # 3. play it on the timeline
```

You can play the same pulse definition any number of times. Each distinct combination of length, frequency, phase and amplitude uses one entry of the waveform memory (1024 entries in total).

### `declare_gen(ch, nqz=1, mixer_freq=None, ro_ch=None)`

| Parameter | Description |
|---|---|
| `ch` | Generator number |
| `nqz` | Nyquist zone, 1 or 2. Use 1 for a carrier below half the sampling rate, and 2 for a carrier between half the sampling rate and the sampling rate; with the correct zone the output power is higher |
| `mixer_freq` | Digital mixer frequency (MHz). **Required for gen 12–15**; use `0.0` for DC and low frequencies. Gen 4–7 have no mixer, so omit `mixer_freq` |
| `ro_ch` | Aligns the mixer frequency with the frequency grid of a readout channel |

The sampling rate of the RF generators is 9584.64 MS/s, so use `nqz=1` below 4792 MHz.

(generators-styles)=
## Pulse styles

| `style` | Shape | Required parameters | Optional parameters |
|---|---|---|---|
| `"const"` | Rectangle | `freq`, `phase`, `gain`, `length` | `ro_ch`, `phrst`, `stdysel`, `mode` |
| `"arb"` | Arbitrary envelope | `freq`, `phase`, `gain`, `envelope` | `ro_ch`, `phrst`, `stdysel`, `mode`, `outsel` |
| `"flat_top"` | Rises with the first half of the envelope, holds a flat top, and falls with the second half | `freq`, `phase`, `gain`, `length`, `envelope` | `ro_ch`, `phrst`, `stdysel` |

| Parameter | Unit | Description |
|---|---|---|
| `freq` | MHz | Absolute carrier frequency |
| `phase` | degrees | Added to the phase of the continuously running carrier |
| `gain` | −1 to 1 | Relative to full scale |
| `length` | µs | Length of the rectangle, or of the flat-top part. 3 to 65535 generator cycles |
| `envelope` | name | An envelope defined with `add_gauss` and similar methods |
| `ro_ch` | readout number | Rounds the frequency to a grid shared with this readout channel; specify it for coherent readout |
| `phrst` | 0 / 1 | 1: reset the carrier phase to zero when the pulse plays. See the warning below |
| `stdysel` | `"zero"` / `"last"` | After the pulse ends, output zero (default) or hold the last value |
| `mode` | `"oneshot"` / `"periodic"` | Play once (default), or repeat until the next pulse |
| `outsel` | `"product"` / `"dds"` / `"input"` / `"zero"` | Output envelope × carrier (default), carrier only, envelope only, zero |

:::{admonition} A pulse with phrst loses its phase
:class: danger

A pulse with `phrst=1` is not output with the `phase` you set: the three pulses X, Y and −X with `phrst` have the same phase. To reset the phase, play a separate zero-amplitude pulse with `phrst=1`, and omit `phrst` from all later pulses. The preamble in [Phase repeatability](#phase) does exactly this.
:::

(generators-envelopes)=
## Envelopes

```{literalinclude} ../examples_en/envelopes.py
:language: python
:caption: examples_en/envelopes.py
```

| Method | Shape | Parameters |
|---|---|---|
| `add_gauss(ch, name, sigma, length, maxv=None, even_length=False)` | Gaussian | `sigma`, `length` in µs |
| `add_cosine(ch, name, length, maxv=None, even_length=False)` | Raised cosine | |
| `add_triangle(ch, name, length, maxv=None, even_length=False)` | Triangle <span class="st lib">Experimental</span> | |
| `add_DRAG(ch, name, sigma, length, delta, alpha=0.5, det=0, maxv=None, even_length=False)` | DRAG <span class="st lib">Experimental</span> | `delta`, `det` in MHz |
| `add_envelope(ch, name, idata=None, qdata=None)` | Custom | Arrays, in DAC samples |

- The length of a custom envelope must be an integer multiple of the number of samples per cycle (16 for gen 4–7, 1 for gen 12–15), and the amplitude must not exceed `self.get_maxv(ch)`.
- `flat_top` splits the envelope in half, so the envelope must have an even number of cycles: set `even_length=True`.
- Envelope memory per generator: 16384 samples (1.709 µs) for gen 4–7, 8192 samples (19.05 µs) for gen 12–15. All envelopes are stored one after another, and the total length must not exceed this number. The library does not check this, and loading fails when it is exceeded.

Reference values for checking the envelope shape with a loopback cable (traces read back through RF in 0):

| Envelope | Setting | FWHM read back |
|---|---|---|
| Gaussian | sigma 50 ns (theoretical FWHM 118 ns) | 107 ns |
| Flat top | flat top 400 ns + 100 ns raised-cosine edges | 446 ns |
| Linear ramp | 200 ns | 98 ns (the second half is above half maximum) |

(generators-modes)=
## Continuous output: periodic mode

A rectangular pulse (`const`) is at most 65535 generator cycles long (about 109 µs for RF); a pulse with an envelope is limited by the depth of the envelope memory. To output continuously for longer, there are three methods:

| Method | How to write it | Description |
|---|---|---|
| Periodic mode | `add_pulse(..., mode="periodic")` | The pulse repeats until the same generator plays the next pulse. It keeps outputting after the program ends |
| Loop | Play a pulse of finite length repeatedly in `open_loop` | The pulses can follow each other without a gap; see [Loops](#tproc-loops) |
| Hold last value <span class="st lib">Experimental</span> | `add_pulse(..., stdysel="last")` | After the pulse ends, the last value is held |

```python
self.add_pulse(ch=4, name="cw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=1.0, mode="periodic")
self.pulse(ch=4, name="cw", t=0.5)          # outputs continuously from here on
```

To stop the output of periodic mode, play a zero-amplitude one-shot pulse on the same generator, or call `soc.reset_gens()`. Stopping the processor (`soc.stop_tproc()`) does not stop it.

(generators-int4)=
## Differences between the two kinds of generator

| | gen 4–7 (RF Out) | gen 12–15 (DC Out) |
|---|---|---|
| Type | Full-speed `axis_signal_gen_v6` | 4× interpolated `axis_sg_int4_v2` |
| Envelope sampling rate | 9584.64 MS/s | 430.08 MS/s (interpolated to 6881.28 MS/s at the output) |
| Carrier | DDS directly up to 9.58 GHz | DDS ±860 MHz, plus a digital mixer |
| `declare_gen` | Omit `mixer_freq` | `mixer_freq` is required |
| Shortest pulse | 5.0 ns | 7.0 ns |
| Clock | 599.04 MHz, in a separate clock domain | 430.08 MHz, the same clock as the processor |
| DC level output | Not possible | `freq=0.0`, `mixer_freq=0.0` |

The DC Out generators use the same clock as the processor, so their output time does not have the one-cycle jitter of the RF generators. They are well suited for gating signals such as a laser gate. When DC Out outputs a carrier and you use the phase-alignment preamble, its phase relative to the RF generators is also fixed between program loads; see [Phase repeatability](#phase-cross).

(generators-unavailable)=
## Not available

| | Status | Cause |
|---|---|---|
| 8-channel multiplexed generator | <span class="st no">Not available</span> | Not in this firmware version. To send several tones at the same time, combine several generators externally, or use the multi-tone firmware; see [Multi-tone output](#multitone) |
| gen 0–3, gen 8–11 | <span class="st no">Not available</span> | The corresponding slots have no daughter card. The multi-tone firmware adds gen 0–3 to the RF outputs; see [Multi-tone output](#multitone) |
| `soc.set_iq()` constant IQ output | <span class="st no">Not available</span> | The firmware does not have this block |
