# Pulse sequences

In this tutorial, you write a continuously repeating dynamical decoupling sequence (XY8-n). One program plays the laser gate, the microwave pulses, and the counting sync signal, and the carrier phase stays the same after every load. Once you finish, you can adapt it into your own sequence.

## Wiring and channels

| Signal | Port | Channel | Notes |
|---|---|---|---|
| Laser gate | DC out 1 | gen 13 | DC level, where the gain sets the voltage |
| Microwave | RF out 1 | gen 5 | 2870 MHz |
| Counting sync | SPARE0 | digital pin 0 | One 20 ns pulse per period |

For debugging, connect RF out 1 and DC out 1 to two oscilloscope channels and set the input impedance to 50 Ω.

## Program

```{literalinclude} ../examples_en/xy8.py
:language: python
:caption: examples_en/xy8.py
```

Timeline of one period:

| Time | What happens |
|---|---|
| 0 | The laser gate opens for 14 µs, along with a sync pulse |
| 15 µs | π/2 pulse |
| Starting 99.98 ns after the first π/2, every 199.96 ns | One π pulse, with phases in the order X Y X Y Y X Y X, 8n in total |
| Half a spacing after the last π | π/2 pulse |
| About 2 µs after the final π/2 pulse ends | The next period starts |

## Code details

### Write all times as whole numbers of clock cycles

- Write the **start time** of a pulse as an integer multiple of the processor cycle (`TICK`, 2.325 ns).
- Write the **length** of an RF pulse as an integer multiple of the RF generator cycle (`RFCLK`, 1.669 ns).

The library rounds start times and pulse lengths to these grids. If you write them on the grid directly, the numbers in the program match what the instrument actually plays. For example, a 40 ns π pulse is actually 24 cycles, or 40.06 ns.

### Add a 22.3 ns offset to the microwave command times

When you send commands at the same time, the RF out output arrives about 22 ns earlier than DC out. For microwave pulses timed relative to the laser gate, send their commands later by this offset (`SKEW` in the program). This offset changes with the alignment shift by at most one RF clock cycle (1.67 ns). When you need nanosecond-level alignment, measure it with an oscilloscope as described in [Calibrate the alignment shift](#phase-shift).

### Write the repeated unit as a loop

Eight π pulses form one unit, and `open_loop(n)` repeats it n times. Because the unit length `8 × PITCH` is a whole number of processor cycles, every iteration lands at an exact position. Using a loop keeps the program length independent of n. At n = 8, one period has 66 microwave pulses, yet the program takes only a few dozen words.

### Phase is defined in the rotating frame

A Y pulse with `phase=90.0` and an X pulse with `phase=0.0` differ by 90° relative to the same continuously running carrier. The pulse spacing does not need to be an integer multiple of the carrier period.

### The phase-alignment preamble at the start

The block from the start of the program to just before the first `open_loop` makes the carrier phase the same after every load. Here, `shift` is the [alignment shift from calibration](#phase-shift), an integer from 0 to 27 in processor cycles. The 7 in the example is a sample value, so replace it with your own calibration result. For the principle, see [Phase repeatability](#phase). When you do not need phase repeatability across loads, delete only the statements below the "Phase-alignment preamble" comment and before the "One period" comment, while keeping the channel declarations, pulse definitions, and period calculation.

## Run

```python
soc.rfb_set_gen_rf(5, 20.0, 10.0)
soc.rfb_set_gen_dc(13)
prog.config_all(soc)       # write the program, do not start it
soc.tproc.reset()          # reset the processor before starting
soc.start_tproc()          # the loop count is very large: in practice it plays until stop_tproc
```

Stop:

```python
soc.stop_tproc()
soc.reset_gens()
soc.rfb_set_gen_rf(5, 31.75, 31.75)
```

(tutorial-sequence-check)=
## Expected result on the oscilloscope

Trigger on the rising edge of DC out 1:

| Quantity | Expected |
|---|---|
| Start of the first π/2 pulse | 15 µs after the rising edge of the laser gate, error ≤ 1.9 ns |
| Pulse width | 20.03 ns for π/2, 40.06 ns for π, error ≤ 0.2 ns |
| Spacing of adjacent π pulses | 199.96 ns |
| Phase difference between X and Y pulses | 90°, error ≤ 1.4° |
| Phase of the same pulse after you stop and reload | The same, with an rms spread of about 0.8° |

(tutorial-sequence-next)=
## Sweep a parameter

When you sweep τ or the number of pulses, each point requires a new program. Construct the program again, call `config_all`, reset, and start. Each load and start takes about 10 ms.

```python
SHIFT = 7                      # replace with the alignment shift from your calibration
try:
    for n in (1, 2, 4, 8, 16):
        soc.stop_tproc()
        prog = XY8(soccfg, n=n, shift=SHIFT)
        prog.config_all(soc)
        soc.tproc.reset()
        soc.start_tproc()
        ...                    # acquire the data of this point here
finally:                       # also turn off the outputs on an error or an interruption
    soc.stop_tproc()
    soc.reset_gens()
    soc.rfb_set_gen_rf(5, 31.75, 31.75)
```

If the swept quantity can be written as a linearly varying time, frequency, phase, or amplitude, you can also let the instrument run the sweep itself. See [Parameter sweeps](#tproc-sweeps).

(tutorial-sequence-limits)=
## Limits for long sequences

| Limit | Value | What to do |
|---|---|---|
| Program memory | 4096 words, or about 3900 pulses when written out one by one | Write the repeated unit as a loop |
| Distinct pulse definitions | 1024 | Identical pulses share one definition |
| Loop nesting levels | Each level takes one register, 16 in total | The outer loop over sequence periods uses 2 registers in this example |
| Shortest pulse | 5.0 ns | — |
| Adjacent pulses | Must not overlap after rounding | Leave a gap of at least one processor cycle |
