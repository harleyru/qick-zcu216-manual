(tutorial-spin)=
# Common spin-experiment sequences

This section lists the seven pulse sequences most commonly used in optically detected spin experiments, for example on NV centers, and shows their measured oscilloscope waveforms on this instrument. They are written the same way as in the [Pulse sequences](tutorial_sequence.md) tutorial, using DC out 1 (gen 13) for the laser gate, RF out 1 (gen 5, 2.87 GHz) for the microwave, and SPARE0 for counting sync.

## Structure of one period

Each period consists of two blocks, and both start with a laser gate.

1. The laser gate stays on for about 14 µs. Its first 4 µs form the readout window of the previous block, and the remaining light re-initializes the spin.
2. The first microwave pulse starts 200 ns after the laser turns off, and the next laser gate opens 200 ns after the last pulse ends. This 200 ns gap covers AOM switching and the tail of the light. With your own AOM, set this delay from the measured rise and fall times.
3. The first 4 µs of the next laser gate read out this block.

The microwave sequence in the two blocks differs only in the last step, so subtracting the two readouts cancels drifts in laser power and collection efficiency.

- **Signal block**: the sequence you want to measure.
- **Reference block**: the last π/2 with its phase flipped by 180° (Ramsey, echo, CPMG, XY8), or no microwave at all (pulsed ODMR, Rabi). T1 is the other way around. The reference block carries the π pulse, and the signal block only waits.

The longer block sets the period, which is 30–32 µs in the examples on this page.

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

In these examples, π/2 is 20 ns, π is 40 ns, and τ is the gap between the edges of neighboring pulses. With the Ramsey detuning set to 2 MHz, at τ = 300 ns the last π/2 has phase 216° in the signal block and 36° in the reference block.

<figure class="blockfig">
<img src="_static/fig/seq_timelines_en.png" alt="Microwave pulse positions and phases of the seven sequences in the signal and reference blocks, followed by the readout laser gate">
<figcaption>Designed timelines, with one row per experiment, the signal block on the left, and the reference block on the right. Blue and orange bars show the microwave pulses with their phase axis labeled above (X = 0°, Y = 90°, −X = 180°), and green shows the next laser gate. The horizontal axis gives time within the period.</figcaption>
</figure>

## Measured waveforms on the oscilloscope

RF out 1 and DC out 1 are connected directly to the oscilloscope (50 Ω, 25 GSa/s, 4 GHz bandwidth), which triggers on the rising edge of the laser gate. Each experiment runs at one scan point while the scope records one full period. The figure shows the block that contains microwave pulses, with time measured from the rising edge of the preceding laser gate.

<figure class="blockfig">
<img src="_static/fig/seq_waves_en.png" alt="Oscilloscope records of the seven sequences: the microwave pulse train and the following laser-gate edge">
<figcaption>Oscilloscope records. Blue shows the raw RF out 1 signal, where the 2.87 GHz carrier is too dense to resolve and appears as solid blocks, and green shows the DC out 1 laser gate. Pulse count, length, and spacing match the design above, with the first pulse starting 200 ns after the laser turns off and the next laser gate opening 200 ns after the last pulse. The output uses gain 0.8 and 20 + 10 dB RF attenuation, giving about 0.17 V peak on the scope.</figcaption>
</figure>

Here is a zoomed view of the carrier.

<figure class="blockfig">
<img src="_static/fig/seq_zoom_en.png" alt="Zoomed carrier: the start of the Rabi pulse, and the phase of the X pulse end compared with the Y pulse start in XY8">
<figcaption>On the left is the start of the Rabi pulse, where the carrier reaches full amplitude within one sample because there is no envelope on the rectangular pulse. In the middle and on the right are the end of the first π(X) in XY8 and the start of the π(Y) immediately after it. The dashed line is a cosine continuing the X-pulse phase, and the Y pulse leads it by 89.9° against a 90° setting.</figcaption>
</figure>

(tutorial-spin-envelopes)=
## Comparing pulse envelopes

All sequences above use rectangular pulses (`style="const"`). Next, the same 40 ns π pulse with the same peak amplitude is played using several common envelopes so you can compare their waveforms and spectra on the oscilloscope.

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

Each envelope is a custom waveform of 384 samples (24 RF generator cycles, 40.06 ns), loaded with `add_envelope` and played with `style="arb"`. The program plays one pulse every 1 µs, ending with a `const` pulse of the same length and gain for comparison.

<figure class="blockfig">
<img src="_static/fig/seq_envelopes_en.png" alt="Measured waveforms and power spectra of five envelopes: smoother edges give lower side lobes and a wider main lobe">
<figcaption>The top panels show the oscilloscope records, with the raw carrier in color and the demodulated envelope in black. The bottom panels show the power spectrum of each pulse, referenced to 0 dB at the peak of the rectangular pulse, with the oscilloscope noise floor near −40 dB.</figcaption>
</figure>

The measured waveforms and spectra show several practical differences.

- 2 ns edges barely change the spectrum. Both linear and cosine 2 ns edges leave the side lobes close to those of a rectangular pulse, with the first side lobe near −18 dB. 2 ns is only slightly longer than one generator cycle (1.67 ns), and the DAC output edges themselves are on that order.
- 5 ns cosine edges lower side lobes beyond ±100 MHz by about 10 dB, at the cost of about 12% of the pulse area.
- The Gaussian envelope leaves no side lobes above the noise floor and produces the widest main lobe. Its area is 42% of a rectangular pulse with the same peak, which drops its spectral peak by 7.6 dB. To get the same rotation angle, you need about 2.4 times the peak amplitude or a longer pulse.
- Pulses with an envelope have half the amplitude. When the QICK library plays `arb` and `flat_top` pulses, they play at half the full scale of a `const` pulse at the same gain (`flat_scale = 1/2` in the library), giving a measured peak of 0.079 V versus 0.176 V. To get the same output, lower the RF attenuation by 6 dB instead of raising the gain, and then calibrate the π pulse length or gain again.

(tutorial-spin-envelope-sequences)=
## Using envelopes in the sequences

All seven sequences work with shaped pulses. You write pulse starts, spacings, phases, and loop structure the same way, and only each pulse shape changes. The results below use 5 ns cosine edges with the same timing convention as rectangular pulses, where the pulse length is the full width at half maximum and a 5 ns edge is added to each side. Each pulse therefore plays for its length plus 5 ns, reaches half maximum 2.5 ns later than a rectangular pulse, and τ is still the gap between the half-maximum edges.

The two ways to play a shaped pulse behave differently.

| Method | How | Use for |
|---|---|---|
| One `arb` envelope | edges and flat part stored as one waveform, played at once | pulses up to 1 µs (π/2, π, Rabi) |
| `flat_top` | only the two edges stored; the generator makes the flat part; three segments played in turn | longer pulses (pulsed ODMR, CW ODMR) |

- Use one `arb` envelope for short pulses. On this instrument, a `flat_top` pulse plays its flat segment one generator cycle longer than set, and on about one play in seven it adds another cycle (1.67 ns) at random. For a 40 ns π pulse, that causes a 4% area error. One `arb` envelope avoids this problem, and all 54 measured pulses stayed within ±0.5 ns in width error.
- Envelope memory is limited. Each RF generator stores 16384 samples (1.71 µs), shared across all envelopes of different lengths. Sequences like XY8 have only two lengths, π/2 and π, totaling 576 samples, because X and Y pulses differ only in phase and share one envelope.
- `flat_top` takes three instructions. Each `flat_top` pulse compiles into three waveform instructions, so long sequences need about three times the program words, whereas an `arb` pulse takes one just like a rectangular pulse.
- Make up the 6 dB drop. The shaped-pulse results below set the second RF attenuator to 4 dB instead of 10 dB. At half amplitude, oscilloscope noise near the half-maximum points adds 0.1–0.4 ns to the measured width error, pushing a few points past the 0.5 ns limit.

## Timing and phase of every pulse

The oscilloscope check measures every pulse in each experiment and compares it against the design. For each pulse, it records the start time relative to the laser rising edge, the width at half maximum, and the carrier phase relative to the first pulse of the same block. The figure plots nine scans, where each dot marks the worst error across all pulses of one scan point, and two long sequences with 2052 pulses. Each is shown once with rectangular pulses and once with 5 ns cosine edges.

<figure class="blockfig">
<img src="_static/fig/seq_checks_en.png" alt="Largest start, width and phase errors of nine experiments and two long sequences, with rectangular and cosine-edged pulses">
<figcaption>Largest error per scan point. Blue points show rectangular pulses with 0.8 µs between microwave and laser, and orange points show 5 ns cosine edges with a 200 ns gap and 20 + 4 dB RF attenuation. The long sequences are XY8-128 and CPMG-1024, with 2052 pulses per period and a period of 102–205 µs. Dashed lines mark the pass limits at 2.5 ns for start, 0.5 ns for width, and 5° for phase. Each ODMR scan has one point whose pulse is 1.6 ns too long, drawn at the end of the axis, because those 5 µs and 25 µs pulses use `flat_top` and pick up the extra cycle described above.</figcaption>
</figure>

| Quantity | Rectangular | 5 ns cosine edges | Origin |
|---|---|---|---|
| Start error | 1.9 ns | 2.0 ns | mostly rounding to the RF generator clock period (1.67 ns) |
| Width error | 0.3 ns | 0.44 ns (except long `flat_top` pulses) | |
| Phase error | 1.9° | 1.3° | grows with the pulse spacing |

Blocks without microwave and blocks with a single pulse (Rabi, ODMR, T1) have no phase to check, so their phase error shows as 0. The gap between microwave and laser only moves the whole pulse block and does not change these errors.

## Writing these sequences yourself

To turn the XY8 program of the [Pulse sequences](tutorial_sequence.md) tutorial into another experiment, replace only the microwave part of the two blocks.

- Keep pulse starts on whole processor cycles and pulse lengths on whole RF generator cycles.
- For the reference block, change only `phase` on the last π/2 pulse. The other pulses share one definition.
- When scanning τ, reload the program for every point, and update the laser gates as well if the period changes with τ as in T1.
- For shaped pulses, follow [Using envelopes in the sequences](#tutorial-spin-envelope-sequences) by using one `arb` envelope per length for short pulses, `flat_top` for long ones, 6 dB less RF attenuation, and recalibrating the π pulse afterward.
