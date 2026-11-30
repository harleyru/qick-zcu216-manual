# Clocks and time quantization

The instrument has several clocks at different frequencies. They set the smallest steps for timing and pulse length, and determine whether the carrier phase is the same after every load.

(clocks-table)=
## Clock summary

All clocks are locked to the 245.76 MHz reference.

| Clock | Frequency | Period | Used by |
|---|---|---|---|
| Processor time clock | 430.08 MHz | 2.325 ns | tProc timeline and DC Out generators (gen 12–15) |
| Processor execution clock | 215.04 MHz | 4.650 ns | tProc instruction execution |
| RF generator clock | 599.04 MHz | 1.669 ns | gen 4–7 (and gen 0–3, which have no daughter card) |
| Readout clock | 307.2 MHz | 3.255 ns | All readout channels, the time tagger |
| RF DAC sampling | 9584.64 MS/s | 0.104 ns | 16 samples per RF generator clock cycle |
| DC DAC sampling | 6881.28 MS/s | 0.145 ns | One envelope point every 2.325 ns, interpolated to the DAC sampling rate |
| ADC sampling | 2457.6 MS/s | 0.407 ns | 8 samples per readout clock cycle |

The clocks fall into groups, with a fixed phase relationship inside each group:

- The processor clocks and the DC Out card are in one group.
- The RF Out card (DAC tile 1) forms its own group.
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

A rectangular pulse (`const`) can be at most 65535 generator cycles long (about 109 µs for RF, about 152 µs for DC), while a pulse with an envelope is limited by the envelope memory depth. For longer outputs, use periodic mode or play the output in segments. See [Signal generators](#generators-modes).

```python
soccfg.us2cycles(0.1)                 # 0.1 µs = 43 processor cycles
soccfg.us2cycles(0.1, gen_ch=5)       # = 60 RF generator cycles
soccfg.cycles2us(60, gen_ch=5)        # actually 0.10016 µs
soccfg.us2cycles(1.0, ro_ch=0)        # 1 µs = 307 readout cycles
```

(clocks-common)=
## The common period of 65.1 ns

The edges of these three clocks coincide once every 65.104 ns:

| Clock | Cycles in one common period |
|---|---|
| Processor 430.08 MHz | 28 |
| RF generator 599.04 MHz | 39 |
| Readout 307.2 MHz | 20 |

This causes two observable effects:

- The pulse start jitters. The processor issues commands on its own clock grid, and the RF generator executes a command only at its next clock edge. As a result, an RF pulse starts on an RF clock edge, up to one RF clock cycle (1.67 ns) later than the time you set. How much later depends on where the command falls relative to the RF clock edge.
- There are 28 start states. The time when the PC starts the processor is unrelated to these clocks, so the processor's time zero lands at random on one of the 28 cycles. In each state, the RF generator receives a command after a different delay, which gives a different carrier phase. At 2.87 GHz, this makes the phase random on every load.

The phase-alignment module in the firmware solves the second problem. See [Phase repeatability](#phase).

:::{admonition} Keep the start deviation the same in every period
:class: note

If you set the sequence period to an integer multiple of the common period (an integer multiple of 28 processor cycles), the clocks line up the same way in every period. By the clock relationships, the start deviation of each pulse is then the same from period to period. Confirm this with an oscilloscope before you use it.
:::

(clocks-accuracy)=
## Frequency accuracy

All frequencies and times come from the on-board 245.76 MHz reference. Under the conditions listed in [Specifications](#specs-setting), the typical deviation of the carrier frequency and processor time from the oscilloscope timebase does not exceed 0.1 ppm. This is not an absolute accuracy specification.

(clocks-ref)=
## Reference clock

<span class="st lib">Experimental</span>

You can call `soc.set_all_clks(clk_output, external_clk)` to switch to the 10 MHz external reference on J11, or to output 245.76 MHz on J10. Calling it reloads the firmware, with the same effect as when you [restart qick-server](#maintenance-restart). All specifications in this manual were measured with the on-board reference.
