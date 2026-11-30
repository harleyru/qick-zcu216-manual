(tutorial-spin)=
# Common spin-experiment sequences

This section lists the seven pulse sequences most commonly used in optically detected spin experiments (for example NV centers) and shows how they look on this instrument, measured on an oscilloscope. They are written the same way as in the [Pulse sequences](tutorial_sequence.md) tutorial: laser gate on DC out 1 (gen 13), microwave on RF out 1 (gen 5, 2.87 GHz), counting sync on SPARE0.

## Structure of one period

Each period has two blocks, and each block starts with a laser gate:

1. The laser gate is on for about 14 µs. Its first 4 µs are the readout window of the previous block; the rest of the light re-initializes the spin.
2. The first microwave pulse starts 200 ns after the laser turns off, and the next laser gate opens 200 ns after the last pulse ends. This 200 ns gap covers the switching of the AOM and the tail of the light; with your own AOM, set it from the measured rise and fall times.
3. The first 4 µs of the next laser gate read out this block.

The microwave part of the two blocks is almost the same and differs only in the last step. Subtracting the two readouts removes drifts of laser power and collection efficiency:

- **Signal block**: the sequence you want to measure.
- **Reference block**: the last π/2 with its phase flipped by 180° (Ramsey, echo, CPMG, XY8), or no microwave at all (pulsed ODMR, Rabi). T1 is the other way around: the reference block has the π pulse, and the signal block only waits.

The longer block sets the period. In the examples on this page it is 30–32 µs.

## The seven sequences

| Experiment | Signal block | Reference block | Scanned |
|---|---|---|---|
| Pulsed ODMR | one long pulse (1 µs in the example) | no microwave | microwave frequency |
| Rabi | one X pulse of length τ | no microwave | τ |
| Ramsey | π/2(X) – τ – π/2(φ), φ = 360° × detuning × τ | last π/2 plus 180° | τ |
| Hahn echo | π/2(X) – τ – π(X) – τ – π/2(X) | last π/2 at −X | τ |
| CPMG-N | π/2(X) – [τ – π(Y) – τ]×N – π/2(X) | last π/2 at −X | N or τ |
| XY8-N | π/2(X) – [τ – π – τ]×8N – π/2(X), π axes X Y X Y Y X Y X | last π/2 at −X | τ |
| T1 | wait τ | π(X), then wait τ | τ |

In the examples π/2 is 20 ns and π is 40 ns. τ is the gap between the edges of neighboring pulses. The Ramsey detuning is 2 MHz: at τ = 300 ns the last π/2 has phase 216° in the signal block and 36° in the reference block.

<figure class="blockfig">
<img src="_static/fig/seq_timelines_en.png" alt="Microwave pulse positions and phases of the seven sequences in the signal and reference blocks, followed by the readout laser gate">
<figcaption>The designed timelines. One row per experiment: signal block on the left, reference block on the right. Blue and orange bars are microwave pulses, the letters above them their phase axis (X = 0°, Y = 90°, −X = 180°), and green is the next laser gate. The horizontal axis is time within the period.</figcaption>
</figure>

## Measured waveforms on the oscilloscope

RF out 1 and DC out 1 are connected directly to the oscilloscope (50 Ω, 25 GSa/s, 4 GHz bandwidth), which triggers on the rising edge of the laser gate. Each experiment is loaded with one scan point and one full period is recorded. The figure shows the block that contains microwave, with time counted from the rising edge of the laser gate before it.

<figure class="blockfig">
<img src="_static/fig/seq_waves_en.png" alt="Oscilloscope records of the seven sequences: the microwave pulse train and the following laser-gate edge">
<figcaption>Oscilloscope records. Blue is the raw RF out 1 signal; the 2.87 GHz carrier is too dense to resolve and shows as solid blocks. Green is the DC out 1 laser gate. The number, length and spacing of the pulses match the design above: the first pulse starts 200 ns after the laser turns off, and the laser gate opens 200 ns after the last pulse. Output settings: gain 0.8, RF attenuation 20 + 10 dB, about 0.17 V peak at the scope.</figcaption>
</figure>

Zoomed in on the carrier:

<figure class="blockfig">
<img src="_static/fig/seq_zoom_en.png" alt="Zoomed carrier: the start of the Rabi pulse, and the phase of the X pulse end compared with the Y pulse start in XY8">
<figcaption>Left: the start of the Rabi pulse. The carrier reaches full amplitude within one sample; there is no envelope (rectangular pulse). Middle and right: the end of the first π(X) of XY8 and the start of the π(Y) right after it. The dashed line is a cosine that continues the phase of the X pulse. The Y pulse leads it by 89.9°; the setting is 90°.</figcaption>
</figure>

(tutorial-spin-envelopes)=
## Comparing pulse envelopes

All sequences above use rectangular pulses (`style="const"`). Below, the same 40 ns π pulse with the same peak amplitude is played with several common envelopes, and the waveforms and spectra are compared on the oscilloscope:

| Envelope | Shape |
|---|---|
| Rectangular | all ones |
| Linear edges 2 ns | 2 ns linear rise at the start and 2 ns linear fall at the end, flat in between |
| Cosine edges 2 ns / 5 ns | 2 ns or 5 ns raised-cosine (sin²) edges at each end, flat in between |
| Gaussian | σ = 6.7 ns (1/6 of the pulse length), truncated at both ends |

```{literalinclude} ../examples_en/envelope_compare.py
:language: python
:caption: examples/envelope_compare.py
```

Each envelope is a custom waveform of 384 samples (24 RF generator cycles, 40.06 ns), loaded with `add_envelope` and played with `style="arb"`. The program plays one pulse every 1 µs; the last one is a `const` pulse of the same length and gain, for comparison.

<figure class="blockfig">
<img src="_static/fig/seq_envelopes_en.png" alt="Measured waveforms and power spectra of five envelopes: smoother edges give lower side lobes and a wider main lobe">
<figcaption>Top: oscilloscope records (color: raw carrier; black: envelope from demodulation). Bottom: power spectrum of each pulse, 0 dB at the peak of the rectangular pulse; the floor near −40 dB is the oscilloscope noise.</figcaption>
</figure>

What the figure shows:

- **2 ns edges hardly change the spectrum.** Linear and cosine 2 ns edges have about the same side lobes as the rectangular pulse (first side lobe about −18 dB). 2 ns is only a little longer than one generator cycle (1.67 ns), and the edges of the DAC output itself are of that order.
- **5 ns cosine edges** lower the side lobes beyond ±100 MHz by about 10 dB, at the cost of about 12% of the pulse area.
- **The Gaussian** shows no side lobes above the noise floor and has the widest main lobe. Its area is 42% of a rectangular pulse with the same peak, so its spectral peak is 7.6 dB lower. For the same rotation angle the Gaussian needs about 2.4 times the peak amplitude, or a longer pulse.
- **Pulses with an envelope have half the amplitude.** The QICK library plays `arb` and `flat_top` pulses at half the full scale of a `const` pulse with the same gain (`flat_scale = 1/2` in the library), with a measured peak of 0.079 V versus 0.176 V. To get the same output, lower the RF attenuation by 6 dB instead of raising the gain, and then calibrate the π pulse length or gain again.

(tutorial-spin-envelope-sequences)=
## Using envelopes in the sequences

All seven sequences above work with shaped pulses. Pulse starts, spacings, phases and loop structure are written the same way; only the shape of each pulse changes. The results below use 5 ns cosine edges, with the same convention as rectangular pulses: the pulse length is the full width at half maximum, and a 5 ns edge is added on each side. Each pulse therefore plays for its length plus 5 ns, reaches half maximum 2.5 ns later than a rectangular pulse, and τ is still the gap between the half-maximum edges.

The two ways to play a shaped pulse behave differently:

| Method | How | Use for |
|---|---|---|
| One `arb` envelope | edges and flat part stored as one waveform, played at once | pulses up to 1 µs (π/2, π, Rabi) |
| `flat_top` | only the two edges stored; the generator makes the flat part; three segments played in turn | longer pulses (pulsed ODMR, CW ODMR) |

- **Use one `arb` envelope for short pulses.** On this instrument a `flat_top` pulse plays its flat part one generator cycle longer than set, and on about one play in seven, one cycle more again (1.67 ns), at random. For a 40 ns π pulse that is a 4% area error. One `arb` envelope does not have this problem: the width error of all 54 measured pulses was within ±0.5 ns.
- **Envelope memory is limited.** Each RF generator stores 16384 samples (1.71 µs), shared by all envelopes of different lengths. Sequences like XY8 have only two lengths, π/2 and π, together 576 samples; X and Y differ only in phase and share one envelope.
- **`flat_top` takes three instructions.** Each `flat_top` pulse compiles to three waveform instructions, so long sequences need about three times the program words; an `arb` pulse takes one, like a rectangular pulse.
- **Make up the 6 dB.** The shaped-pulse results below use 4 dB instead of 10 dB on the second RF attenuator. At half amplitude, the oscilloscope noise near the half-maximum points adds 0.1–0.4 ns to the measured width error, and a few points then exceed the 0.5 ns limit.

## Timing and phase of every pulse

For every experiment the oscilloscope check measures each pulse: its start (against the laser rising edge), its width at half maximum, and its carrier phase (against the first pulse of the same block), and compares them with the design. The figure shows the nine scans (each dot is the worst error over all pulses of one scan point) and two long sequences with 2052 pulses, once with rectangular pulses and once with 5 ns cosine edges.

<figure class="blockfig">
<img src="_static/fig/seq_checks_en.png" alt="Largest start, width and phase errors of nine experiments and two long sequences, with rectangular and cosine-edged pulses">
<figcaption>Largest error per scan point. Blue: rectangular pulses, 0.8 µs between microwave and laser. Orange: 5 ns cosine edges, 200 ns gap, RF attenuation 20 + 4 dB. The long sequences are XY8-128 and CPMG-1024 (2052 pulses per period, 102–205 µs long). Dashed lines are the pass limits: start 2.5 ns, width 0.5 ns, phase 5°. Each ODMR scan has one point whose pulse is 1.6 ns too long (drawn at the axis end): their pulses are 5 µs and 25 µs long and use `flat_top`, with the extra cycle described above.</figcaption>
</figure>

| Quantity | Rectangular | 5 ns cosine edges | Origin |
|---|---|---|---|
| Start error | 1.9 ns | 2.0 ns | mostly rounding to the RF generator clock period (1.67 ns) |
| Width error | 0.3 ns | 0.44 ns (except long `flat_top` pulses) | |
| Phase error | 1.9° | 1.3° | grows with the pulse spacing |

Blocks without microwave and blocks with a single pulse (Rabi, ODMR, T1) have no phase to check; their phase error shows as 0. The gap between microwave and laser only moves the whole block of pulses and does not change these errors.

## Writing these sequences yourself

To turn the XY8 program of the [Pulse sequences](tutorial_sequence.md) tutorial into another experiment, replace only the microwave part of the two blocks:

- Keep pulse starts on whole processor cycles and pulse lengths on whole RF generator cycles.
- For the reference block, change only the `phase` of the last π/2; the other pulses share one definition.
- When scanning τ, reload the program for every point. If the period changes with τ (T1), the laser gates move with it.
- For shaped pulses, follow [Using envelopes in the sequences](#tutorial-spin-envelope-sequences): one `arb` envelope per length for short pulses, `flat_top` for long ones, 6 dB less RF attenuation, and then calibrate the π pulse again.
