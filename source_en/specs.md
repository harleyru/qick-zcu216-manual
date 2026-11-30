# Specifications

This page lists typical values under the stated conditions. They are not guaranteed values, and they are not factory specifications of QICK. They differ with another board, other cables or a change in temperature. The output side is measured with an oscilloscope (4 GHz bandwidth, 50 Ω input), and the input side with a loopback cable.

For the fixed parameters of the channels, such as sampling rate and memory depth, see [Chassis and ports](#hardware-channels). For the time steps, see [Clocks and time quantization](#clocks-steps).

(specs-levels)=
## Output levels

| Quantity | Conditions | Value |
|---|---|---|
| RF out output power | 2.87 GHz, gain 0.8, attenuation 20 + 10 dB | −6.6 dBm |
| RF out amplitude linearity | Gain 0.05–1.0 | 0.186 V (peak) per unit gain, deviation from a straight line ≤ 0.07 % of full scale; conditions as in the row above |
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

- Below 100 MHz the output drops sharply: the front end of RF Out does not pass low frequencies. Use DC out for DC and low-frequency signals.
- The drop above 4 GHz includes the contribution of the oscilloscope bandwidth.
- From 100 to 1500 MHz the dynamic range is 41–43 dB, limited by the second harmonic. At 50 MHz it is lower (29 dB).

(specs-spectrum)=
## Spectral purity at 2.87 GHz

RF out 1, gain 0.8, attenuation 20 + 10 dB, 20 µs pulse.

| Quantity | Value |
|---|---|
| Carrier power | −6.58 dBm |
| Largest spur | −50.5 dBc (3845 MHz) |
| Next spurs | −52.7 dBc (1562 MHz), −56.8 dBc (3380 MHz), −57.7 dBc (391 MHz) |
| Noise floor | −141 dBm/Hz (−135 dBc/Hz, including the oscilloscope) |
| Phase noise within a pulse (25 MHz bandwidth) | 0.20° rms |
| Amplitude noise within a pulse (25 MHz bandwidth) | 0.17 % rms |

(specs-setting)=
## Setting accuracy of frequency and phase

| Quantity | Conditions | Value |
|---|---|---|
| Carrier frequency deviation | 2.0, 2.87, 3.5 GHz, relative to the oscilloscope timebase | +0.04 to +0.08 ppm |
| Processor timebase deviation | Relative to the oscilloscope timebase | −0.05 ppm |
| Frequency resolution | RF out | 2.2 Hz |
| Phase setting error | 10° steps, 0–350° | 0.05° rms, 0.12° maximum |
| Phase setting error | 0.5° steps | 0.03° rms, 0.07° maximum |

(specs-timing)=
## Pulse timing

The rising edge of DC out 1 is the time reference. Each pulse is measured individually with an oscilloscope. The error is the difference between the measured value and the value set in the program.

| Quantity | Value |
|---|---|
| Pulse start error | ≤ 1.9 ns (of which up to 1.7 ns comes from the quantization of the start time to the clock edges of the RF generator) |
| Pulse width error | ≤ 0.2 ns |
| Phase error of a single pulse | ≤ 1.4° |
| Phase spread of the pulses in a long sequence | About 0.3° (the tested sequences have up to 2052 pulses per period) |
| Lead of RF out relative to DC out | About 22 ns, varies with the alignment shift; see [Phase repeatability](#phase-shift) |

(specs-phase)=
## Phase repeatability

2.87 GHz, with [phase alignment](#phase).

| Quantity | Value (rms) |
|---|---|
| Within one run, between repetitions | 0.69° |
| Between loads, measured in loopback | 0.15° |
| Between loads, measured with an oscilloscope | 0.76° |
| RF out versus DC out (both output 100 MHz), between loads | 0.01° |
| Without phase alignment, between loads | 74°–93° (the phase of each load is essentially random) |

(specs-readout)=
## RF readout (RF in 0)

Loopback conditions: 2870 MHz, gen 4 gain 0.8, output attenuation 30 + 10 dB, external 15 dB attenuator, input attenuation 20 dB.

| Quantity | Value |
|---|---|
| Amplitude √(I² + Q²) returned by `acquire` | About 890 ADC units (full scale about 4840 ADC units) |
| Noise of a single sample (307.2 MS/s) | About 180 ADC units |
| Amplitude fluctuation in continuous readout, window 2.3 / 20 / 100 µs | 0.54 % / 0.34 % / 0.18 % |
| Phase fluctuation in continuous readout, window 2.3 / 20 / 100 µs | 0.43° / 0.20° / 0.14° |
| Phase setting error (measured in loopback) | 0.07° rms, 0.12° maximum |
| Loop latency (RF out 0 → RF in 0, short cable) | 0.441 µs |

(specs-dcin)=
## DC readout and edge counting (DC in 0)

Loopback conditions: gen 12 gain 0.8, input gain 0 dB.

| Quantity | Value |
|---|---|
| Pulse step | 2662 ADC units |
| Noise | 3.7 ADC units rms |
| Fluctuation of the integrated reading | 0.02 % |
| Loop latency (DC out 0 → DC in 0, short cable) | 0.452 µs |
| Narrowest pulse that can be counted | 7 ns (narrower pulses are not specified) |
| Smallest pulse spacing that can be resolved | 7 ns |
| Count in one window | Exact for all tested cases of 0–200 pulses |
| Usable range of the high threshold | 10 %–90 % of the pulse height |
| False counts without pulses | 0 when the threshold is set above the baseline by five times the noise level |

(specs-stream)=
## Continuous readout

| Quantity | Value |
|---|---|
| Window period | Integer multiple of 16.28 ns; settable range about 1 µs to 1 s |
| Dead time between windows | 13 ns |
| Rate without data loss, long runs | 200 000 windows/s |
| Rate without data loss, up to a few seconds | 850 000 windows/s |
| Time of one poll | About 3 ms |

(specs-multitone)=
## Multi-tone output

These values require the multi-tone firmware; see [Multi-tone output](#multitone). They are loopback measurements at 2870, 2900 and 2950 MHz, with gen 4 and one spare generator at gain 0.4 each; the commands of the spare generator are 2 processor cycles later.

| Quantity | Value |
|---|---|
| Amplitude of a spare generator alone, relative to gen 4 | Within 1 % |
| Phase difference between a spare generator and gen 4 (when the two start in the same clock cycle) | Within ±0.3°, equivalent to 0.3 ps |
| Two generators added in phase, relative to one generator at twice the gain | Within 1 % |
| Residue of two generators added in antiphase | Below −27 dB (limited by the readout noise) |
| Residue on the original output when routed to another output | Below −46 dB (limited by the readout noise) |
| Fraction of pulses that start together with gen 4 | About 80 %; the rest are one generator clock cycle (1.669 ns) late |
| Time of the RF outputs, relative to the firmware this manual describes | 10 ns later |
| Lead of RF out relative to DC out | About 12 ns, varies with the alignment shift |

(specs-speed)=
## Speed

| Operation | Time |
|---|---|
| Load a program and start it | About 10 ms |
| Reset the processor | About 9 ms |
| One remote call | About 0.8 ms |
| Edge counting with 20 000 repetitions (20.2 µs each), including data retrieval | 0.61 s (about 32 500 repetitions/s) |
| Alignment shift calibration (28 shifts, 40 restarts each) | About 10 s |
