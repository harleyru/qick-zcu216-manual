# Specifications

The values below are typical values under the stated conditions, not guaranteed values or factory specifications of QICK. They vary with a different board, different cables, or a change in temperature. Output measurements use an oscilloscope (4 GHz bandwidth, 50 Ω input), and input measurements use a loopback cable.

See [Chassis and ports](#hardware-channels) for fixed channel parameters such as sampling rate and memory depth, and [Clocks and time quantization](#clocks-steps) for time steps.

(specs-levels)=
## Output levels

| Parameter | Conditions | Value |
|---|---|---|
| RF out output power | 2.87 GHz, gain 0.8, attenuation 20 + 10 dB | −6.6 dBm |
| RF out amplitude linearity | Gain 0.05–1.0 | 0.186 V (peak) per unit gain, deviation from a straight line ≤ 0.07 % of full scale, under the same conditions as the row above |
| DC out level | Gain 1.0, 50 Ω | 0.25 V |
| DC out level linearity | Gain 0.1–1.0 | Deviation from a straight line ≤ 0.13 % of full scale |
| DC out plateau noise | Gain 0.1–1.0 | About 1 mV rms (including the oscilloscope) |
| Digital outputs | | 1.8 V logic |

(specs-rf)=
## RF output versus frequency

RF out 1 (gen 5), gain 0.5, attenuation 20 + 10 dB.

| Frequency (MHz) | Power (dBm) | Spurious-free dynamic range (dB) |
|---|---|---|
| 10 | −72.1 | — |
| 50 | −28.6 | 29 |
| 100 | −15.7 | 41 |
| 200 | −7.3 | 41 |
| 500 | −2.7 | 41 |
| 1000 | −3.4 | 42 |
| 1500 | −5.9 | 43 |
| 2000 | −8.5 | 52 |
| 2500 | −9.0 | 50 |
| 2750 | −10.1 | 50 |
| 3000 | −11.3 | 49 |
| 3500 | −13.8 | 45 |
| 4000 | −17.8 | 44 |
| 4250 | −33.8 | 23 |
| 4500 | −53.9 | — |

- Below 100 MHz the output drops sharply because the RF Out front end does not pass low frequencies. Use DC out for DC and low-frequency signals.
- The drop above 4 GHz is partly due to the oscilloscope bandwidth.
- From 100 to 1500 MHz the dynamic range is 41–43 dB, limited by the second harmonic, and at 50 MHz it is lower (29 dB).

(specs-spectrum)=
## Spectral purity at 2.87 GHz

RF out 1, gain 0.8, attenuation 20 + 10 dB, 20 µs pulse.

| Parameter | Value |
|---|---|
| Carrier power | −6.58 dBm |
| Largest spur | −50.5 dBc (3845 MHz) |
| Next-largest spurs | −52.7 dBc (1562 MHz), −56.8 dBc (3380 MHz), −57.7 dBc (391 MHz) |
| Noise floor | −141 dBm/Hz (−135 dBc/Hz, including the oscilloscope) |
| Phase noise within a pulse (25 MHz bandwidth) | 0.20° rms |
| Amplitude noise within a pulse (25 MHz bandwidth) | 0.17 % rms |

(specs-setting)=
## Frequency and phase setting accuracy

| Parameter | Conditions | Value |
|---|---|---|
| Carrier frequency deviation | 2.0, 2.87, 3.5 GHz, relative to the oscilloscope timebase | +0.04 to +0.08 ppm |
| Processor timebase deviation | Relative to the oscilloscope timebase | −0.05 ppm |
| Frequency resolution | RF out | 2.2 Hz |
| Phase setting error | 10° steps, 0–350° | 0.05° rms, 0.12° maximum |
| Phase setting error | 0.5° steps | 0.03° rms, 0.07° maximum |

(specs-timing)=
## Pulse timing

Each pulse is measured individually on an oscilloscope using the rising edge of DC out 1 as the time reference. The error is the difference between the measured value and the value set in the program.

| Parameter | Value |
|---|---|
| Pulse start error | ≤ 1.9 ns, with up to 1.7 ns from quantizing the start time to the RF generator clock edges |
| Pulse width error | ≤ 0.2 ns |
| Single-pulse phase error | ≤ 1.4° |
| Phase spread across pulses in a long sequence | About 0.3° for tested sequences of up to 2052 pulses per period |
| RF out lead relative to DC out | About 22 ns, depending on the alignment shift. See [Phase repeatability](#phase-shift) |

(specs-phase)=
## Phase repeatability

2.87 GHz, with [phase alignment](#phase).

| Parameter | Value (rms) |
|---|---|
| Between repetitions in one run | 0.69° |
| Between loads (loopback) | 0.15° |
| Between loads (oscilloscope) | 0.76° |
| RF out versus DC out between loads (both outputting 100 MHz) | 0.01° |
| Between loads without phase alignment | 74°–93°, essentially random from load to load |

(specs-readout)=
## RF readout (RF in 0)

Loopback conditions: 2870 MHz, gen 4 gain 0.8, output attenuation 30 + 10 dB, external 45 dB attenuation, input attenuation 31.75 dB, and the RF In filter set to band-pass (`fc=3.05`, `bw=0.7`, that is 2.70–3.40 GHz).

| Parameter | Value |
|---|---|
| Amplitude √(I² + Q²) returned by `acquire` | About 1210 ADC units (full scale about 4840 ADC units) |
| Single-sample noise (307.2 MS/s) | About 110 ADC units |
| Amplitude linearity (gain 0.05–1.0) | Deviation from a straight line within 0.15 % of full scale |
| Single-shot amplitude and phase fluctuation (0.8 µs window) | 0.46 % and 0.32° |
| Continuous-readout amplitude and phase fluctuation (10 µs window) | 0.14 % and 0.09° |
| Drift over 110 s (peak to peak) | Amplitude 0.11 %, phase 0.14° |
| Phase setting error (loopback) | 0.05° rms, 0.09° maximum |
| Loop latency (RF out 0 → RF in 0, short cable) | 0.441 µs |

The receive chain has high gain. When the input attenuation is below 31.75 dB, the reading is not proportional to the signal (see [Troubleshooting](#trouble-rfin)). With the filter bypassed under the same conditions, the reading is about 2590 ADC units and the amplitude fluctuation is about 0.37 % in a 10 µs window.

(specs-pfb)=
## Filter-bank readout (RF in 1)

Test conditions: multi-tone firmware, RF out 0 connected to RF in 1 through 15 dB of attenuation, output attenuation 31.75 + 31.75 dB, input attenuation 31.75 dB, filter bypassed. RF out 0 plays 5 frequencies at the same time (2873.52, 2901.60, 2967.12, 3098.16 and 3201.12 MHz) at gain 0.04 each, read at the same time by readout 2–6 with a 10 µs integration window.

| Parameter | Value |
|---|---|
| Reading per unit gain | About 37600 ADC units |
| Linearity | Within 0.6 % of a straight line from 750 to 6000 ADC units, 2.5 % low at 11700, saturating near 18000 |
| Single-sample noise (38.4 MS/s) | 730–920 ADC units |
| Noise in a 10 µs window | About 47 ADC units |
| 5 frequencies played together, relative to each played alone | Within 0.62 % in amplitude and 0.53° in phase |
| Phase of one frequency increased by 90° | Reads 89.65°–90.12°, and the other readouts change by at most 0.68 % and 0.34° |
| Gain of one frequency halved | Reads 0.4945–0.5030 times as much |
| One frequency alone, residue in the other readouts | Below −45 dB (limited by the readout noise) |
| Third-order intermodulation products | Below −47 dBc (limited by the readout noise) |
| Continuous reading for 0.4 s | Fluctuation at the noise level, with no jumps |
| 20 program loads, generators not reset | Phase within 0.3°–0.5°, amplitude within 0.4 %–0.8 % |
| 20 program loads, generators reset at every load | Random phase, except at 2995.2 MHz (5 times 599.04 MHz), where it stays within 0.36° |
| Loop latency (RF out 0 → RF in 1, short cable) | 0.751 µs (measured on the multi-tone firmware, which is 10 ns later than the firmware this manual describes) |

With 45 dB of attenuation in the loop, reduce the output attenuation by about 30 dB.

(specs-dcin)=
## DC readout and edge counting (DC in 0)

Loopback conditions: gen 12 gain 0.8, input gain 0 dB.

| Parameter | Value |
|---|---|
| Pulse step | 2662 ADC units |
| Noise | 3.7 ADC units rms |
| Integrated reading fluctuation | 0.02 % |
| Loop latency (DC out 0 → DC in 0, short cable) | 0.452 µs |
| Narrowest countable pulse | 7 ns (narrower pulses are not specified) |
| Smallest resolvable pulse spacing | 7 ns |
| Count in one window | Exact for all tested cases of 0–200 pulses |
| Usable high-threshold range | 10 %–90 % of the pulse height |
| False counts without pulses | 0 when the threshold is five times the noise level above the baseline |

(specs-stream)=
## Continuous readout

| Parameter | Value |
|---|---|
| Window period | Integer multiple of 16.28 ns, settable from about 1 µs to 1 s |
| Dead time between windows | 13 ns |
| Rate without data loss (long runs) | 200 000 windows/s |
| Rate without data loss (up to a few seconds) | 850 000 windows/s |
| Time per poll | About 3 ms |

(specs-multitone)=
## Multi-tone output

These values require the multi-tone firmware. See [Multi-tone output](#multitone). They are loopback measurements under the conditions of [RF readout](#specs-readout), at 2870, 2900 and 2950 MHz with gen 4 and one spare generator at gain 0.4 each, where the spare generator receives its commands 2 processor cycles later.

| Parameter | Value |
|---|---|
| Amplitude of a spare generator alone, relative to gen 4 | Within 0.3 % |
| Phase difference between a spare generator and gen 4 (when both start in the same clock cycle) | Within ±0.2°, equivalent to 0.2 ps |
| Two generators added in phase, relative to one generator at twice the gain | Within 0.1 % |
| Residue of two generators added in antiphase | Below −35 dB (limited by the readout noise) |
| Residue on the original output when routed to another output | Below −46 dB (limited by the readout noise) |
| Change in each line when two frequencies 20 MHz apart play together | Less than 0.05 dB |
| Third-order intermodulation when two frequencies 20 MHz apart play together | At most −37 dBc (limited by the measurement floor) |
| Fraction of pulses that start with gen 4 | About 80 %, with the rest one generator clock cycle (1.669 ns) late |
| RF output timing relative to the firmware described in this manual | 10 ns later |
| RF out lead relative to DC out | About 12 ns, depending on the alignment shift |

(specs-speed)=
## Speed

| Operation | Time |
|---|---|
| Load and start a program | About 10 ms |
| Reset the processor | About 9 ms |
| One remote call | About 0.8 ms |
| Edge counting with 20 000 repetitions (20.2 µs each), including data retrieval | 0.61 s (about 32 500 repetitions/s) |
| Alignment shift calibration (28 shifts, 40 restarts each) | About 10 s |
