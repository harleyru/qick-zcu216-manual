# Clocks and time quantization

The instrument has several clocks at different frequencies. They determine the smallest increments for event timing and pulse duration, and whether the carrier phase is the same after every load.

(clocks-table)=
## Clock summary

All clocks are locked to the 245.76 MHz reference.

| Clock | Frequency | Period | Used by |
|---|---|---|---|
| Processor time clock | 430.08 MHz | 2.325 ns | The tProc timeline; the DC Out generators (gen 12–15) |
| Processor execution clock | 215.04 MHz | 4.650 ns | tProc instruction execution |
| RF generator clock | 599.04 MHz | 1.669 ns | gen 4–7 (and gen 0–3, which have no daughter card) |
| Readout clock | 307.2 MHz | 3.255 ns | All readout channels, the time tagger |
| RF DAC sampling | 9584.64 MS/s | 0.104 ns | 16 samples per RF generator clock cycle |
| DC DAC sampling | 6881.28 MS/s | 0.145 ns | One envelope point every 2.325 ns, interpolated to the DAC sampling rate |
| ADC sampling | 2457.6 MS/s | 0.407 ns | 8 samples per readout clock cycle |

The clocks form several groups. Within a group the phase relationship is fixed:

- The processor clocks and the DC Out card are in one group.
- The RF Out card (DAC tile 1) is a group of its own.
- The two ADC tiles are in one group.

(clocks-steps)=
## Smallest steps

| Quantity | Step | Minimum |
|---|---|---|
| Start time of any command on the timeline | 2.325 ns | — |
| RF pulse length | 1.669 ns | 3 cycles = 5.0 ns |
| DC pulse length | 2.325 ns | 3 cycles = 7.0 ns |
| Readout window length (readout 0, 10) | 3.255 ns | 3 cycles |
| Digital pin pulse width | 2.325 ns | — (default 10 cycles, about 23 ns) |
| Carrier frequency | RF: 9584.64 MHz / 2³² ≈ 2.2 Hz | — |

The length of a rectangular pulse (`const`) is limited to 65535 generator cycles (about 109 µs for RF, about 152 µs for DC). A pulse with an envelope is limited by the envelope memory depth. For a longer output, use periodic mode or play the output in segments; see [Signal generators](#generators-modes).

```python
soccfg.us2cycles(0.1)                 # 0.1 µs = 43 processor cycles
soccfg.us2cycles(0.1, gen_ch=5)       # = 60 RF generator cycles
soccfg.cycles2us(60, gen_ch=5)        # actually 0.10016 µs
soccfg.us2cycles(1.0, ro_ch=0)        # 1 µs = 307 readout cycles
```

(clocks-common)=
## The common period of 65.1 ns

The edges of the three clocks below coincide once every 65.104 ns:

| Clock | Cycles in one common period |
|---|---|
| Processor 430.08 MHz | 28 |
| RF generator 599.04 MHz | 39 |
| Readout 307.2 MHz | 20 |

This causes two effects that you can observe:

- **Jitter of the pulse start.** The processor issues commands on its own clock grid, and the RF generator executes a command only at its next clock edge. The start of an RF pulse is therefore quantized to the clock edges of the RF generator, and is up to one RF clock cycle (1.67 ns) later than the set time. The size of the deviation depends on the position of the command time relative to the RF clock edge.
- **28 start states.** The moment at which the PC starts the processor is unrelated to these clocks, so the time zero of the processor falls at random on one of the 28 cycles. In each state the delay with which the RF generator receives a command is different, and so is the carrier phase. At 2.87 GHz, this amounts to a random phase on every load.

The phase-alignment module in the firmware solves the second problem; see [Phase repeatability](#phase).

:::{admonition} Make the start deviation the same in every period
:class: note

When the period of the sequence is an integer multiple of the common period (an integer multiple of 28 processor cycles), the relative positions of the clocks are the same in every period. According to the clock relationships, the deviation of the pulse start is then the same in every period. Confirm this with an oscilloscope before you use it.
:::

(clocks-accuracy)=
## Frequency accuracy

All frequencies and times derive from the on-board 245.76 MHz reference. Under the conditions listed in [Specifications](#specs-setting), the typical deviation of the carrier frequency and of the processor time from the oscilloscope timebase does not exceed 0.1 ppm. This is not an absolute accuracy specification.

(clocks-ref)=
## Reference clock

<span class="st lib">Experimental</span>

`soc.set_all_clks(clk_output, external_clk)` can switch to the 10 MHz external reference on J11, or output 245.76 MHz on J10. It reloads the firmware. The effect is the same as when you [restart qick-server](#maintenance-restart). All specifications in this manual were measured with the on-board reference.
