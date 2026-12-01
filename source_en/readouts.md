# Readouts

A readout channel multiplies the ADC signal by a local oscillator to down-convert it to zero frequency, filters and decimates it to 307.2 MS/s, and then integrates the samples or records a time trace inside the triggered window.

(readouts-channels)=
## Available readout channels

| Readout | Input port | Type | How the frequency is set | Processor can read the result |
|---|---|---|---|---|
| 0 | RF in 0 | Dynamic readout | Set by an instruction in the program | Yes (input 0) |
| 2–9 | RF in 1 | 8-channel filter bank | Set at declaration | 2–7 yes, 8–9 no |
| 10 | DC in 0 | Dynamic readout | Set by an instruction in the program (0 for DC) | No |

(readouts-declare)=
## Declare and configure

Setting up dynamic readouts (0 and 10) takes two steps. First declare the window length, then set the frequency with a processor instruction.

```python
self.declare_readout(ch=0, length=1.0)                                # integration window 1 µs
self.add_readoutconfig(ch=0, name="rx", freq=2870.0, gen_ch=4)        # define a readout configuration
self.send_readoutconfig(ch=0, name="rx", t=0)                         # send it to the readout at t = 0
```

| Method | Parameters |
|---|---|
| `declare_readout(ch, length, edge_counting=False, high_threshold=0, low_threshold=0)` | `length` is in µs. Do not pass `freq`, `phase`, `sel`, or `gen_ch` here for a dynamic readout |
| `add_readoutconfig(ch, name, freq, phase=0, gen_ch=None, phrst=0, outsel="product")` | `freq` is in MHz. `gen_ch` aligns the readout frequency to that generator's frequency grid, and that generator must already be declared with `declare_gen`. Setting `phrst=1` resets the readout oscillator phase |
| `send_readoutconfig(ch, name, t=0)` | Time at which the configuration takes effect |

- A readout configuration stays active until you send the next one. Send it once when the frequency stays fixed, and resend it in every shot during a frequency sweep.
- `outsel` selects which signal the readout outputs. By default it uses `"product"` for the down-converted signal, `"input"` gives the input without down-conversion, and `"dds"` gives the oscillator itself.

(readouts-trigger)=
## Trigger

```python
self.trigger(ros=[0], t=0.94)
```

`trigger(ros=None, tts=None, pins=None, t=0, width=None, ddr4=False, mr=False)` starts all listed targets simultaneously at time `t`.

| Parameter | What it starts |
|---|---|
| `ros` | The readout channel windows |
| `pins` | Pulses on the digital pins, with width `width` |
| `tts` | The time tagger, recording for a duration `width` |
| `ddr4` / `mr` | Recording into the DDR4 / MR buffer |

You can trigger the same readout multiple times in one shot, and each trigger gives one value.

:::{admonition} Open the window one loop latency later
:class: note

The signal takes time to leave the DAC and return to the readout. Over a loopback cable, the delay is 0.441 µs for RF and 0.452 µs for DC. When a pulse plays at `t`, open the window at `t` plus the loop latency, and keep the entire window inside the signal. External cables and devices increase the latency. See [Find the loop latency](#tutorial-cavity-latency) for how to measure it.
:::

(readouts-accumulated)=
## Integrated readout

On each trigger, the readout sums I and Q separately over all samples in the window and stores the result as one value. Calling `acquire` reads those values back and averages them.

```python
iq = prog.acquire(soc, rounds=1, progress=False)
```

It returns a list with one array per declared readout.

| Program | Array shape |
|---|---|
| No sweep | `(triggers per shot, 2)` |
| With a sweep | `(triggers per shot, points of each loop level..., 2)` |

The last dimension holds I and Q. The values are divided by the number of samples in the window to give the average per sample, and are averaged over `reps`.

To get correct data for every shot, do not call `get_raw()`. Use `read_accumulated` from the helper module instead, as described in [Get the data of every shot](#acquire-raw). About one value in every 800 returned by `get_raw()` is wrong.

For reading noise and stability, see [Specifications](#specs-readout).

(readouts-decimated)=
## Time traces

```python
iq = prog.acquire_decimated(soc, rounds=1, progress=False)
t = prog.get_time_axis(ro_index=0)       # µs; ro_index is the declaration order, not the readout number
```

It returns I and Q for every sample in the window at 307.2 MS/s (3.255 ns per point), without normalization.

| Program | Array shape |
|---|---|
| One shot, one trigger | `(points, 2)` |
| Several shots or several triggers | `(shots × triggers, points, 2)` |

- The decimated buffer holds 4096 points (13.33 µs in total). Samples per window × triggers per shot × total shots in one round (including every sweep point) must not exceed 4096 points. For longer records, use the [DDR4 buffer](#buffers-ddr4).
- A single trace is much noisier than an integrated readout. In loopback, the signal is about 1210 ADC units and the noise is about 110 ADC units per point.

:::{admonition} Averaging over rounds loses amplitude
:class: warning

Setting `rounds=N` sums and averages the traces from N runs. Because each run starts in a different state and with a different carrier phase, the signal partly cancels. After averaging 300 rounds, for example, less than half of the amplitude may remain. To average coherently across rounds, add the [phase-alignment preamble](#phase-preamble) at the start of the program. Shots within one run (`reps`) are coherent with each other.
:::

(readouts-pfb)=
## 8-channel filter-bank (PFB) readout

readout 2–9 share RF in 1. The filter bank splits the input into 64 channels whose centers are 19.2 MHz apart. Each readout takes the channel nearest to its frequency and mixes it down to zero frequency with its own local oscillator, giving data at 38.4 MS/s. The 8 readouts can read 8 frequencies at the same time.

```{literalinclude} ../examples_en/pfb.py
:language: python
:caption: examples_en/pfb.py
```

- The PC sets the frequency of this readout type when loading the program. You cannot change or sweep it while the program runs.
- Each channel is flat within 9.6 MHz of its center, and frequencies more than 19.2 MHz from the center are attenuated by at least 75 dB (computed from the filter coefficients in the firmware). Two frequencies must fall in different channels, and neither may lie within 19.2 MHz of the center of the other's channel. Frequencies more than 28.8 MHz apart always meet this condition. Frequencies fold with a period of 1228.8 MHz, so two frequencies far apart can still land in the same channel. `soccfg.check_pfb_collisions()` warns when frequencies land in the same channel or are too close together, but it does not raise an error.
- The readout local oscillator runs continuously from the moment the firmware loads, and a program cannot reset its phase. So do not reset a generator's phase in every shot, or every shot will read a different phase. If the generators are not reset anywhere in the program, the phase you read stays the same after you reload the program. After a generator reset, the phase is random, except at multiples of 599.04 MHz.
- Set the input attenuation of RF in 1 to 31.75 dB. The reading is then proportional to the signal up to about 6000 ADC units (see [Troubleshooting](#trouble-rfin)).
- The loop latency is about 0.3 µs longer than for readout 0, which is the delay of the filter bank itself.
- The decimated buffer holds 1024 points at 26 ns per point (38.4 MS/s), totaling 26.67 µs.

The figure below is an example in which 5 frequencies each play their own pulse sequence and the filter-bank readouts read them back at the same time.

<figure class="blockfig">
<img src="_static/fig/pfb_readback_en.png" alt="Five frequencies each play their own pulse sequence, and the eight filter-bank readouts read them back in one record, each showing only the sequence of its own frequency">
<figcaption>The multi-tone firmware plays 5 frequencies <i>f</i><sub>1</sub> to <i>f</i><sub>5</sub> on RF out 0 simultaneously, each with a pulse sequence, and the signal loops back to RF in 1, where readout 2–6 read them simultaneously and readout 7–9 sit on third-order intermodulation frequencies. <b>a</b> shows the design response of the 8 channels in use, with grey dashed curves for intermodulation channels. <b>b</b> draws the programmed sequences at their arrival time. <b>c</b> shows 8 readout amplitudes in one record, averaged over 512 runs, and short dips at phase steps are the filter-bank step response. <b>d</b> shows <i>f</i><sub>3</sub> and <i>f</i><sub>5</sub> phases, with set values as dashed lines. <b>e</b> shows crosstalk measured with 100 µs windows, each frequency alone at 4 times gain, and cells with &lt; give the noise floor.</figcaption>
</figure>

For the measured figures, see [Specifications](#specs-pfb).

(readouts-feedback)=
## Let the processor read the result

The integrated results from readout 0–7 connect to the processor inputs, where 0 and 2–7 are available. The program can read them while running and branch on the result, as described in [Branch on a readout result](#tproc-feedback). Because readout 10 (DC in 0) is not connected to the processor, only the PC can read back the edge-counting result.

(readouts-unavailable)=
## Not available

| | Status | Cause |
|---|---|---|
| readout 1 | <span class="st no">Not available</span> | Its ADC port has no daughter card |
| Weighted integration (`weights=`, `soc.load_weights`) | <span class="st no">Not available</span> | The accumulated buffer has no weight memory |
