# Readouts

A readout channel multiplies the ADC signal by a local oscillator (down-conversion to zero frequency), filters and decimates it to 307.2 MS/s, and then integrates it or records a time trace inside the triggered window.

(readouts-channels)=
## Available readout channels

| Readout | Input port | Type | How the frequency is set | Processor can read the result |
|---|---|---|---|---|
| 0 | RF in 0 | Dynamic readout | Set by an instruction in the program | Yes (input 0) |
| 2–9 | RF in 1 | 8-channel filter bank | Set at declaration | 2–7 yes, 8–9 no |
| 10 | DC in 0 | Dynamic readout | Set by an instruction in the program; use 0 for DC | No |

(readouts-declare)=
## Declare and configure

Dynamic readouts (0 and 10) take two steps: declare the window length, then set the frequency with a processor instruction.

```python
self.declare_readout(ch=0, length=1.0)                                # integration window 1 µs
self.add_readoutconfig(ch=0, name="rx", freq=2870.0, gen_ch=4)        # define a readout configuration
self.send_readoutconfig(ch=0, name="rx", t=0)                         # send it to the readout at t = 0
```

| Method | Parameters |
|---|---|
| `declare_readout(ch, length, edge_counting=False, high_threshold=0, low_threshold=0)` | `length`: µs. A dynamic readout does not accept `freq`, `phase`, `sel` or `gen_ch` here |
| `add_readoutconfig(ch, name, freq, phase=0, gen_ch=None, phrst=0, outsel="product")` | `freq`: MHz. `gen_ch`: aligns the readout frequency to the selected generator's frequency grid; this generator must already be declared with `declare_gen`. `phrst=1`: resets the phase of the readout oscillator |
| `send_readoutconfig(ch, name, t=0)` | Time at which it takes effect |

- A readout configuration stays in effect after you send it, until you send the next one. If the frequency does not change, send it once; in a frequency sweep, send it again in every shot.
- `outsel`: `"product"` is the down-converted signal (default), `"input"` is the input without down-conversion, `"dds"` is the oscillator itself.

(readouts-trigger)=
## Trigger

```python
self.trigger(ros=[0], t=0.94)
```

`trigger(ros=None, tts=None, pins=None, t=0, width=None, ddr4=False, mr=False)` starts everything listed at time `t`, simultaneously:

| Parameter | What it starts |
|---|---|
| `ros` | The windows of the readout channels |
| `pins` | Pulses on the digital pins, of width `width` |
| `tts` | The time tagger, which records for a duration `width` |
| `ddr4` / `mr` | Recording into the DDR4 / MR buffer |

You can trigger the same readout several times in one shot; each trigger gives one value.

:::{admonition} Open the window one loop latency later
:class: note

The signal takes time to leave the DAC and come back to the readout: 0.441 µs (RF) and 0.452 µs (DC) over a loopback cable. If the pulse plays at `t`, open the window at `t` plus the loop latency, and keep the whole window inside the signal. Cables and devices make the latency longer; to measure it, see [Find the loop latency](#tutorial-cavity-latency).
:::

(readouts-accumulated)=
## Integrated readout

On each trigger, the readout sums I and Q separately over all samples in the window and stores the result as one value. `acquire` reads these values back and averages them:

```python
iq = prog.acquire(soc, rounds=1, progress=False)
```

It returns a list with one array per declared readout:

| Program | Array shape |
|---|---|
| No sweep | `(triggers per shot, 2)` |
| With a sweep | `(triggers per shot, points of each loop level..., 2)` |

The last dimension is I and Q. The values are divided by the number of samples in the window (giving the average per sample) and averaged over `reps`.

To get correct data for every shot, do not use `get_raw()`. Use `read_accumulated` from the helper module; see [Get the data of every shot](#acquire-raw). In the data that `get_raw()` returns, about one value in every 800 is wrong.

For the noise and stability of the readings, see [Specifications](#specs-readout).

(readouts-decimated)=
## Time traces

```python
iq = prog.acquire_decimated(soc, rounds=1, progress=False)
t = prog.get_time_axis(ro_index=0)       # µs; ro_index is the declaration order, not the readout number
```

It returns I and Q for every sample in the window (307.2 MS/s, 3.255 ns per point), not normalized.

| Program | Array shape |
|---|---|
| One shot, one trigger | `(points, 2)` |
| Several shots or several triggers | `(shots × triggers, points, 2)` |

- The decimated buffer holds 4096 points: samples per window × triggers per shot × total shots in one round (including every sweep point) must not exceed 4096 points (13.33 µs in total). For longer records, use the [DDR4 buffer](#buffers-ddr4).
- A single trace is much noisier than an integrated readout: in loopback, the signal is about 890 ADC units and the noise is about 180 ADC units per point.

:::{admonition} Averaging over rounds loses amplitude
:class: warning

`rounds=N` sums and averages the traces of N runs. Each run starts in a different state and with a different carrier phase, so the signal partly cancels: for example, after averaging 300 rounds, less than half of the amplitude may remain. For coherent averaging over rounds, add the [phase-alignment preamble](#phase-preamble) at the start of the program. The shots within one run (`reps`) are coherent with each other.
:::

(readouts-pfb)=
## 8-channel filter-bank (PFB) readout

<span class="st lib">Experimental</span> The example below runs and returns data, but the readings have not been checked against a signal yet.

readout 2–9 share RF in 1. The filter bank splits the input by frequency into several sub-bands. Each readout selects one frequency, with a bandwidth of 38.4 MHz, so you can read 8 frequencies at the same time.

```{literalinclude} ../examples_en/pfb.py
:language: python
:caption: examples_en/pfb.py
```

- The PC sets the frequency of this type of readout when the program is loaded. You cannot change it or sweep it while the program runs.
- Two frequencies in the same sub-band raise an error; two frequencies at the boundary between adjacent sub-bands trigger a crosstalk warning. You can check for collisions in advance with `soccfg.check_pfb_collisions()`.
- The decimated buffer holds 1024 points at 26 ns per point (38.4 MS/s), 26.67 µs in total.

(readouts-feedback)=
## Let the processor read the result

The integrated results of readout 0–7 are connected to the processor inputs (of these, 0 and 2–7 are available). The program can read them while it runs and branch on the result; see [Branch on a readout result](#tproc-feedback). readout 10 (DC in 0) is not connected, so only the PC can read back the edge-counting result.

(readouts-unavailable)=
## Not available

| | Status | Cause |
|---|---|---|
| readout 1 | <span class="st no">Not available</span> | Its ADC port has no daughter card |
| Weighted integration (`weights=`, `soc.load_weights`) | <span class="st no">Not available</span> | The accumulated buffer has no weight memory |
