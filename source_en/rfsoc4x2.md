# RFSoC 4x2

The rest of this manual covers the ZCU216. QICK also runs on the Real Digital RFSoC 4x2. This board costs much less and has fewer channels, but its processor and generators share the same clock, so one phase reset at the start of your program keeps the carrier phase consistent after every load. This chapter explains what differs when you use QICK on the 4x2. Programming, pulse definitions, and data acquisition work just as in the rest of the manual, so this chapter covers only the differences.

(rfsoc4x2-compare)=
## Comparison with the ZCU216

| | ZCU216 + RF board v2 | RFSoC 4x2 |
|---|---|---|
| Chip | XCZU49DR | XCZU48DR |
| RF outputs | 4 RF out with attenuators and filters, plus 4 DC out | 2 (DAC A, DAC B), AC coupled through baluns, no attenuators |
| Inputs | 2 RF in, 2 DC in | 4 (ADC A–D), AC coupled through baluns |
| DAC sample rate | 9.58 GS/s (RF out) | 7.86432 GS/s |
| ADC sample rate | 2.4576 GS/s (RF in) | 4.42368 GS/s |
| Processor time step | 2.325 ns (430.08 MHz) | 2.035 ns (491.52 MHz) |
| Generator clock | 599.04 MHz, different from the processor | 491.52 MHz, the same as the processor |
| Digital pins | 4 (pins 0–3) | 8 PMOD pins (0–7), 3.3 V logic |
| Phase across loads | Needs the phase alignment module and the preamble, see [Phase repeatability](#phase) | One phase reset at program start, no alignment module, see [Carrier phase](#rfsoc4x2-phase) |

The 4x2 has no DC outputs. Where the manual uses DC out for a laser gate or a marker, use a trigger output on a PMOD pin instead.

(rfsoc4x2-fw)=
## Firmware

Both firmware builds below use tProc v2. They load at runtime and do not change the system image on the SD card.

| Firmware | Contents | Use |
|---|---|---|
| `qick_4x2_v2` | The official QICK 4x2 tProc v2 standard design (`qick_tprocv2_4x2_standard`), built from the official sources | Basic functions, as in the official documentation |
| `qick_4x2_mt` | The design above plus 4 generators (multi-tone output), a 64-channel filter-bank (PFB) readout (multi-tone readback) and a fix for an error in the time tagger | Multi-tone output and multi-tone readback |

Neither build is part of the official QICK releases. To get them, contact Shihao Ru (shihao.ru@ntu.edu.sg). `qick_4x2_mt` comes with a server program, `serve_mt.py`. When it starts the QICK server on the board, it lets the QICK drivers recognize the added blocks without changing the installed QICK package.

The processor in both builds is tProc v2 revision 27.

(rfsoc4x2-channels)=
## Channel map

| Channel on the ZCU216 | Channel on the 4x2 | Note |
|---|---|---|
| RF out 1 (gen 5) | gen 0, DAC B | |
| RF out 0 (gen 4) | gen 1, DAC A | |
| RF in 0 (readout 0) | readout 1, ADC C | |
| DC in 0 (readout 10) | readout 1, ADC C, frequency set to 0 | The input is AC coupled and has no DC response |
| DC in 1 (time tagger) | time tagger, ADC A | |
| DC out (gen 12–15) | none, use PMOD pins 0–7 | |
| Digital pins 0–3 | PMOD pins 0–7 | 3.3 V high level |

The 4x2 also has readout 0 (ADC D) and readout 2 (ADC B, with a weighted buffer). `qick_4x2_mt` adds gen 2–5 and readout 3–10. See [Multi-tone output](#rfsoc4x2-multitone) and [Multi-tone readback](#rfsoc4x2-pfb).

(rfsoc4x2-port)=
## Porting examples from this manual

The example programs in this manual run on the 4x2 after you make these changes.

- Replace the channel numbers using the table in the previous section.
- Remove every call that sets attenuators and filters (`rfb_set_gen_rf`, `rfb_set_ro_rf` and so on). The 4x2 has no RF board.
- Replace gates and markers on DC out with `trigger(pins=[...], t=..., width=...)`.
- Replace the [phase-alignment preamble](#phase-preamble) with one phase reset at program start (see [Carrier phase](#rfsoc4x2-phase)). The 4x2 firmware has no phase alignment module.
- All times are quantized to the 2.035 ns processor cycle, and pulse lengths to the 2.035 ns generator cycle.

Below is the simplest program. It resets the phase of DAC B once at the start, then plays one microwave pulse on DAC B, outputs a 3 µs gate on PMOD pin 0, and sends a sync pulse on PMOD pin 1.

```python
from qick.asm_v2 import AveragerProgramV2

MW = 0          # gen 0, DAC B
GATE_PIN = 0    # PMOD pin 0
SYNC_PIN = 1    # PMOD pin 1


class OnePulse(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=MW, nqz=1)
        self.add_pulse(ch=MW, name="rst", style="const", freq=2870.0, phase=0.0, gain=0.0, length=0.01, phrst=1)
        self.add_pulse(ch=MW, name="mw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.1)
        self.pulse(ch=MW, name="rst", t=0.0)   # zero-amplitude pulse, resets the carrier phase once
        self.delay(1.0)

    def _body(self, cfg):
        self.trigger(pins=[SYNC_PIN], t=0.0, width=0.02)
        self.trigger(pins=[GATE_PIN], t=0.0, width=3.0)
        self.pulse(ch=MW, name="mw", t=5.0)


prog = OnePulse(soccfg, reps=1000, final_delay=10.0)
```

`qick_4x2_v2` has no hardware for the [Multi-tone output](#multitone) and [filter-bank readout](#specs-pfb) sections of this manual. `qick_4x2_mt` has both functions, but you use them differently from the ZCU216. See the two sections below.

(rfsoc4x2-phase)=
## Carrier phase

On the ZCU216, the processor and generators run on different clocks. Which generator cycle a command lands in depends on the relative position of the two clocks, so even with a phase reset at program start, the carrier phase can differ after every load and you need [phase alignment](#phase). On the 4x2, both share the same 491.52 MHz clock, so this issue does not occur, though you still need to reset the phase once.

Each generator's oscillator runs continuously from the moment the firmware loads, so your program start has no fixed relation to it. Without a phase reset, the carrier phase against the pulse envelope is random after every load, at about 100° rms over 20 loads. At the start of your program, play one zero-amplitude `phrst=1` pulse on each generator you use, and leave `phrst` off all later pulses so the carrier phase stays the same after every load. A pulse with `phrst` loses its programmed phase (see [Pulse styles](#generators-styles)). The example in the previous section does this.

- After one reset at the start, the carrier phase against the pulse envelope measured 0.47° rms at 1 GHz and 1.35° rms at 2.87 GHz across 20 loads (`qick_4x2_mt`, measured on an oscilloscope).
- Pulse starts do not jitter by one generator cycle.
- Apart from this one reset, you need no alignment module, preamble, or calibration.

(rfsoc4x2-timing)=
## Output timing

A PMOD trigger and a generator pulse written at the same processor time do not reach the board connectors at the same time. The pulse on DAC B comes out later than the PMOD trigger.

| Firmware | Delay of DAC B after PMOD pin 0 |
|---|---|
| `qick_4x2_v2` | 101.3 ns |
| `qick_4x2_mt` | 114.1 ns |

When a PMOD pin drives the laser gate, move the microwave pulse earlier in your program by this amount so that the microwave and the gate reach the sample with the designed spacing. Both DAC outputs on `qick_4x2_mt` appear 12.2 ns later than on `qick_4x2_v2`. The summing circuit adds these 6 generator cycles.

(rfsoc4x2-clock)=
## Reference clock

By default the 4x2 uses its on-board reference clock. On the board we measured, it ran 9.3 ppm slow against the time base of an oscilloscope. This does not matter for a single pulse, but in a long sequence it adds up to a sizable phase difference, for example a frequency offset of 26.7 kHz at 2.87 GHz, or 62° of phase after 6.4 µs. When you compare times or frequencies directly with another instrument, either account for this offset or run both from the same reference clock.

(rfsoc4x2-multitone)=
## Multi-tone output

`qick_4x2_mt` has 4 extra generators (gen 2–5). They have no DAC of their own, and a routing word adds their outputs digitally to gen 0 (DAC B) or gen 1 (DAC A). You declare, define and play them like any other generator.

Write the routing word to data port 0 of the processor. Each extra generator takes 2 bits, bits 1:0 for gen 2, bits 3:2 for gen 3, and so on. Write the routing word at the start of `_initialize`, then move the time reference 1 µs later so that it takes effect before the first pulse. The routing word resets to 0 every time a program starts.

| Value | Added to |
|---|---|
| 0 | DAC B, the default after a reset |
| 1 | DAC A |
| 2 | both DACs |
| 3 | neither |

```python
route = 1 | (1 << 2) | (1 << 4) | (1 << 6)        # gen 2–5 all added to DAC A
self.asm_inst({"CMD": "DPORT_WR", "DST": "0", "SRC": "imm", "DATA": str(route), "TIME": "@0"})
self.delay(1.0)
```

These points differ from the ZCU216 multi-tone firmware.

- You can add an extra generator to both DACs at once (value 2).
- Commands to the extra generators arrive at the same time as commands to gen 0 and gen 1. Pulses written at the same time start together within 0.33 ns, and their carrier phases agree within 0.1°. You do not add 2 processor cycles as on the ZCU216.
- Each extra generator has half the envelope memory of gen 0 and gen 1, 32768 samples, or 4.17 µs at 7.86 GS/s. All pulse envelopes on one generator share this memory. When an envelope does not fit, QICK reports the error only at load time.

When several pulses overlap on one DAC, keep the sum of their gains at or below 1. Beyond full scale, the output saturates.

(rfsoc4x2-pfb)=
## Multi-tone readback

`qick_4x2_mt` copies the ADC C data, mixes it down digitally by 1658.88 MHz, decimates it by 4 and feeds it to a 64-channel filter bank. The filter-bank channels are spaced by 17.28 MHz, and its 8 outputs are readout 3–10. Each output has its own numerically controlled oscillator, accumulated buffer and decimated buffer. Readout 1 still reads ADC C directly and remains unaffected.

- The usable bands are about 1219–2099 MHz in the first Nyquist zone and about 2325–3205 MHz in the second.
- You pass the frequency of a filter-bank readout in `declare_readout(ch, length, freq, gen_ch)` instead of calling `add_readoutconfig`.
- The numerically controlled oscillator phase of each filter-bank readout stays fixed within one firmware load and changes when you reload the firmware.
- A filter-bank readout has 0.6 µs more latency than readout 1. From DAC A to the readout seeing a pulse, readout 1 takes 0.33 µs and a filter-bank readout takes 0.93 µs.

```python
PFB = list(soccfg["multitone_readouts"])           # [3, 4, ..., 10]
freqs = [1800.0, 1850.0, 1900.0, 1950.0, 2000.0]
for ro, f in zip(PFB, freqs):
    self.declare_readout(ch=ro, length=1.0, freq=f, gen_ch=1)
```

(rfsoc4x2-tagger)=
## Time tagger

The official QICK time tagger has an error. With an even number of interpolation bits, one time tag in 8 is one word late (see [About the interpolation bits](#counting-tagger)). `qick_4x2_mt` fixes this error, so tags taken with an even number of interpolation bits need no correction. The interpolation bits still reflect pulse height rather than time, so `interp=0` is still recommended.

`qick_4x2_v2` uses the official time tagger. Correct its tags as described in [About the interpolation bits](#counting-tagger).

(rfsoc4x2-specs)=
## Specifications

| Item | `qick_4x2_v2` | `qick_4x2_mt` |
|---|---|---|
| Carrier phase against the pulse envelope across loads, rms (20 loads, 1 GHz / 2.87 GHz, one phase reset at the start) | Not measured | 0.47° / 1.35°, about 100° without a reset |
| Delay of DAC B after PMOD pin 0 | 101.3 ns | 114.1 ns |
| Loop latency, DAC A through 30 dB to ADC C, readout 1 | 0.33 µs | 0.33 µs |
| Loop latency, filter-bank readout | | 0.93 µs |
| PMOD pin high level | 3.26 V | 3.26 V |
| Amplitude per tone with five tones playing, relative to playing alone | | 0.993–1.002 (DAC B, oscilloscope) |
| Phase step error of an extra generator | | 1.78° rms (oscilloscope), 0.03–0.09° rms (readback) |
| Gain linearity of an extra generator, deviation from a line | | within 0.30–0.37 % of full scale |
| Residual of two generators added in antiphase at the same frequency | | −67 dB |
| Crosstalk between filter-bank channels, worst / median | | −54 dB / −60 dB |
| Time tag jitter | | 8 ps rms |

(rfsoc4x2-limits)=
## Notes

- All inputs and outputs are AC coupled through baluns. The flat top of a long pulse droops, and you cannot measure DC levels. For edge counting, set the thresholds for the pulse shape after AC coupling <span class="st lib">Experimental</span>.
- You must use `qick_4x2_mt` with `serve_mt.py`. Loading it with the server program that comes with QICK fails.
- After switching to the other firmware, update the hard-coded timing compensation between the gate and the microwave in your programs using the table in [Output timing](#rfsoc4x2-timing).
