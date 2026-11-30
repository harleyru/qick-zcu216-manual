# Multi-tone output

Normally one generator drives one RF output, which carries one frequency at a time. The multi-tone firmware takes the four full-speed generators that have no daughter card (gen 0–3, called **spare generators** below) and adds their output digitally, in the FPGA, to the four generators of RF Out (gen 4–7). One RF output can then carry up to five frequencies at the same time, each from a complete generator with its own frequency, phase, gain, envelope and timing.

:::{admonition} The multi-tone firmware is required
:class: note

The functions on this page need the firmware `2026-11-30_216_tprocv2r26_rfbv2_v6tile1_palign_sum_a`. To obtain and install it, see [Firmware and maintenance](#maintenance-multitone). With the firmware the rest of this manual describes, gen 0–3 have no output.

Below, the firmware the rest of this manual describes is called the **base firmware**. With the multi-tone firmware everything else in the manual applies as written; only a few numbers differ (see [Differences from the base firmware](#multitone-diff)).
:::

(multitone-how)=
## How it works

<figure class="blockfig">
<svg viewBox="0 0 820 250" role="img" aria-label="The samples of the spare generators gen 0–3 go to a summing block, are added to the output of the RF generators gen 4–7 as the routing word says, and leave through the DAC on RF out 0–3." xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="1.3" font-size="13">
<defs><marker id="mt-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor" stroke="none"/></marker></defs>
<rect x="20" y="20" width="170" height="44" rx="3"/>
<rect x="20" y="186" width="170" height="44" rx="3"/>
<rect x="300" y="98" width="210" height="54" rx="3" stroke="#2980b9" stroke-width="2"/>
<circle cx="405" cy="208" r="15" stroke="#2980b9" stroke-width="2"/>
<rect x="500" y="186" width="130" height="44" rx="3"/>
<path d="M190 42H405V98" marker-end="url(#mt-arrow)"/>
<line x1="405" y1="152" x2="405" y2="191" marker-end="url(#mt-arrow)"/>
<line x1="190" y1="208" x2="388" y2="208" marker-end="url(#mt-arrow)"/>
<line x1="420" y1="208" x2="498" y2="208" marker-end="url(#mt-arrow)"/>
<line x1="630" y1="208" x2="700" y2="208" marker-end="url(#mt-arrow)"/>
<line x1="700" y1="125" x2="512" y2="125" marker-end="url(#mt-arrow)"/>
<g stroke="none" fill="currentColor" text-anchor="middle">
<text x="105" y="39">Spare generators gen 0–3</text><text x="105" y="56" font-size="11">no output port of their own</text>
<text x="105" y="205">RF generators gen 4–7</text><text x="105" y="222" font-size="11">one per RF output</text>
<text x="405" y="121">Summing block</text><text x="405" y="139" font-size="11">select by routing word, add, limit</text>
<text x="405" y="213" font-size="16">+</text>
<text x="565" y="213">DAC</text>
<text x="708" y="213" text-anchor="start">RF out 0–3</text>
<text x="708" y="121" text-anchor="start" font-size="11">routing word</text><text x="708" y="136" text-anchor="start" font-size="11">(processor data port)</text>
</g>
</svg>
<figcaption>The samples of a spare generator are added to the samples of one RF generator, as the routing word says, and the sum goes to the same DAC. The addition is done sample by sample at the full rate of 9.58 GS/s.</figcaption>
</figure>

- You declare a spare generator, define its pulses and play them exactly as for any other generator. Its pulses come out of the RF output it is routed to.
- A generator that is not playing outputs zero and produces no signal, wherever it is routed.
- The sum passes through the attenuators and the filter of the RF output, so attenuation and filtering act on all the frequencies together.

(multitone-use)=
## Steps

1. **Write the routing word.** At the start of `_initialize`, write the routing word to the processor's data port with one instruction, and then move the time reference 1 µs later so that the word is in effect before the first pulse.
2. **Declare and define.** Call `declare_gen` and `add_pulse` for the spare generator as you do for gen 4–7, without `mixer_freq`.
3. **Play.** Use `pulse(ch=..., name=..., t=...)`. To start together with a pulse of gen 4, write the time of the spare generator 2 processor cycles later; see [Timing and phase](#multitone-timing).

```{literalinclude} ../examples_en/multitone.py
:language: python
:caption: examples/multitone.py
```

**Expected result**: RF out 0 carries 2870 MHz and 2890 MHz at the same time, with the same amplitude. `acquire` returns the amplitude at the readout frequency, 2870 MHz; the other frequency is 20 MHz away and averages out over the 1 µs window. To see both frequencies, take a time trace with `acquire_decimated` and compute its spectrum: it shows two lines of the same height, 20 MHz apart. Or connect RF out 0 to a spectrum analyzer.

(multitone-route)=
## The routing word

The routing word has 8 bits, 2 for each spare generator. The value is the RF output the generator is added to:

| Bits | Spare generator | Value 0 / 1 / 2 / 3 |
|---|---|---|
| 1:0 | gen 0 | added to RF out 0 / 1 / 2 / 3 (that is, gen 4 / 5 / 6 / 7) |
| 3:2 | gen 1 | same |
| 5:4 | gen 2 | same |
| 7:6 | gen 3 | same |

```python
route = 0 | (0 << 2) | (1 << 4) | (1 << 6)      # gen 0 and 1 are added to RF out 0; gen 2 and 3 to RF out 1
self.asm_inst({"CMD": "DPORT_WR", "DST": "0", "SRC": "imm", "DATA": str(route), "TIME": "@0"})
```

- **The routing word resets to 0 every time a program starts**; that is, all four spare generators are added to RF out 0. For another routing, every program must write the word itself.
- The routing word must not change while pulses are playing. Write it once at the start of the program; do not change it in the middle of a sequence.
- Several spare generators can be routed to the same output; one spare generator goes to one output only.
- Routing to RF out 1–3 <span class="st lib">Experimental</span>: it is confirmed that a signal routed to another output disappears from RF out 0; that it appears on RF out 1–3 has not been checked with a signal.

(multitone-amplitude)=
## Amplitude

- For pulses that play at the same time, **keep the sum of the gains at or below 1**. A sum beyond full scale is limited to full scale; it does not wrap around, but limiting distorts the signal.
- A spare generator has no attenuators and no filter of its own. Set the output level with the settings of the RF output it is routed to, for example `soc.rfb_set_gen_rf(4, att1, att2)` when it is routed to RF out 0. Do not call `rfb_set_gen_rf` for gen 0–3.
- A spare generator and an RF generator go through the same DAC and the same analog path: the same gain gives the same output amplitude.

(multitone-timing)=
## Timing and phase

**To line up with gen 4, play 2 processor cycles later.** On their way, the commands the processor sends to gen 4 pass through one more block (gen 4 shares one output port of the processor with the configuration of the readout channels). They arrive 2 processor cycles, 4.65 ns, later than the commands to the other generators. So of two pulses written at the same time, the pulse from the spare generator comes out about 4.65 ns before the one from gen 4. Write the time of the spare generator 2 cycles later and the two start together:

```python
late = self.soccfg.cycles2us(2)                  # 2 processor cycles
self.pulse(ch=4, name="a", t=t0)
self.pulse(ch=0, name="b", t=t0 + late)
```

Between spare generators this correction is not needed. The commands to gen 5–7 do not pass through that block either, so by design they do not need it; this has not been checked with a signal.

**After the correction the two can still be one generator clock cycle apart.** When a command passes from the processor clock (430.08 MHz) to the generator clock (599.04 MHz), the generator clock cycle it lands in depends on where it falls in the 65.1 ns common period of the two clocks (see [Clocks and time quantization](#clocks-common)). The two groups of generators each have their own conversion circuit, and the two decide slightly differently: for about four fifths of the time the two pulses start in the same cycle; for the rest, the spare generator is one cycle (1.669 ns) late.

**The phase relation is set by the phase reset.** The oscillator inside a generator runs all the time, and the phase of a pulse is added to it. To give two generators a definite phase relation, play a zero-amplitude `phrst=1` pulse on each of them; the pulses after that carry no `phrst`. Offset the reset pulses in the same way: write the pulse for the spare generator 2 processor cycles later than the one for gen 4. With one reset at the start of the program, the phase relation between the two generators stays the same for the whole run; the one-cycle difference described above only moves the envelope of the individual pulses.

:::{admonition} The phase-alignment preamble and the spare generators
:class: note

The [phase-alignment preamble](#phase-preamble) makes the phase of the RF generators the same after every load. Whether the phase of a spare generator added to the preamble is repeatable in the same way has not been checked <span class="st lib">Experimental</span>.
:::

(multitone-diff)=
## Differences from the base firmware

The multi-tone firmware reports exactly the same channels as the base firmware, and the same program compiles to the same instructions. Existing programs run without change. Keep the following in mind:

| | Base firmware | Multi-tone firmware |
|---|---|---|
| Time of the RF outputs | — | All RF outputs are 10 ns later (6 generator clock cycles) |
| Lead of RF out relative to DC out | About 22 ns | About 12 ns |
| Loop latency (RF out 0 → RF in 0, short cable) | 0.441 µs | 0.451 µs |
| gen 0–3 | No output | Added to the RF outputs, RF out 0 by default |
| Data port of the processor | Not used | Routing word |

- Subtract 10 ns from any fixed time compensation between RF and DC written into a program.
- After changing the firmware, [calibrate the alignment shift](#phase-shift) again, as always.
- Anything that used to be played on gen 0–3 had no output. Now it appears on RF out 0.
- If a daughter card is installed in DAC slot 0 later, gen 0–3 come out of both that card and the RF output they are routed to.

For the measured figures, see [Specifications](#specs-multitone).

(multitone-limits)=
## Notes

- When you look at a signal with several frequencies through RF In, the receive chain affects the height of the lines and adds intermodulation products; see [Amplitude jumps in the RF readout](#trouble-rfin). To judge the linearity of the output itself, look at the RF output directly with a spectrum analyzer or an oscilloscope.
- The frequency step, the shortest pulse and the envelope memory of each spare generator are the same as for gen 4–7; see [Signal generators](#generators-int4).
- The four spare generators each have their own envelope memory; they do not use that of the RF generators.
