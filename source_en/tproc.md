# Timing processor

The tProc is a small processor. It executes the program in order and sends timestamped commands to the generators, readout channels and pins. It has loops, registers and conditional jumps, so long sequences and sweeps run entirely on the board; the PC does not have to reload the program point by point.

(tproc-spec)=
## Specifications

| Item | Value |
|---|---|
| Type | `qick_processor` (tProc v2), revision 26 |
| Program memory | 4096 words |
| Waveform memory | 1024 entries (one per distinct pulse definition) |
| Data memory | 16384 words |
| Data registers | 16 |
| Time resolution | 2.325 ns (430.08 MHz) |
| Execution speed | 215.04 MHz clock, a few cycles per instruction |
| Outputs | 16 waveform ports (generators 0–15), 19 trigger ports, 1 data port |
| Inputs | 8 (results of readout 0–7; 0 and 2–7 are available) |
| Features | Random-number generation, a divider, an arithmetic unit, and access to the current time |

(tproc-time)=
## Time control

| Method | Effect |
|---|---|
| `delay(t)` | Moves the time reference later by `t` |
| `delay_auto(t=0, gens=True, ros=True)` | Moves the time reference to the end of the last pulse or readout window, plus `t` |
| `wait(t)` | The processor halts until time reaches `t` after the reference |
| `wait_auto(t=0, gens=False, ros=True)` | The processor halts until the end of the last readout window, plus `t` |
| `resync(t=0.05)` | Advances the time reference to at least `t` ahead of the execution time. Use it after waiting for an external signal |

The `t` in `pulse`, `trigger` and `send_readoutconfig` is relative to the time reference. For `pulse`, `t` can also be `"auto"`: immediately after the previous pulse on the same generator.

:::{admonition} Two rules
:class: warning

- **Write commands in time order.** If a window trigger is written after 200 pulse instructions, the window of the first shot opens about 1.8 µs late.
- **When the processor cannot keep up, commands go out late.** With many pulses in one period and a short period, the processor may fall behind the schedule. Use loops to reduce the number of instructions, or leave a margin with `delay` at the start of the sequence.
:::

(tproc-loops)=
## Loops

```python
self.open_loop(1000, name="outer")
self.open_loop(4, name="unit")
self.pulse(ch=5, name="x", t=0.0)
self.delay(0.4)
self.close_loop()
self.close_loop()
```

- Each loop level uses one data register (16 in total). Loop names must be unique.
- The loop count is 32 bits.
- Advance time inside the loop body with `delay`; the time reference accumulates on every iteration.

A sequence that repeats for a long time (the loops in the example total 1 billion periods, about 8 hours; stop it yourself when you want it to stop):

```{literalinclude} ../examples_en/periodic.py
:language: python
:caption: examples_en/periodic.py
```

```python
prog.config_all(soc)        # write the program and envelopes, configure the generators
soc.tproc.reset()           # reset the processor before starting (see Phase repeatability)
soc.start_tproc()
```

To stop:

```python
soc.stop_tproc()            # stop the processor
soc.reset_gens()            # generator outputs return to zero
```

**Why use loops.** The program memory holds 4096 words and each pulse takes about one word, so an unrolled program holds at most about 3900 pulses. A repeated unit written as a loop is stored only once. A sequence with 2052 pulses per period (XY8-128, CPMG-1024) still fits unrolled; XY8-256 (4100 pulses) does not fit unrolled, and written as a loop it takes fewer than 200 words.

:::{admonition} Make the loop unit an integer number of processor cycles long
:class: note

Each loop iteration advances the time reference by the same integer number of cycles. If the unit length is not an integer multiple of 2.325 ns, the rounding error accumulates with every iteration. In the examples, every time is written as `n * TICK`.
:::

(tproc-sweeps)=
## Parameter sweeps

```{literalinclude} ../examples_en/sweep.py
:language: python
:caption: examples_en/sweep.py
```

- `add_loop(name, count)` declares one sweep loop level. The loop added first is the outermost.
- `QickSweep1D(loop, start, end)` is a quantity that varies linearly from `start` to `end` within that loop. You can use it as `freq`, `phase`, `gain` or `length`, and also as a time `t`.
- A quantity that varies with several loop levels: `start + QickSpan("loop1", span1) + QickSpan("loop2", span2)`.
- If the step is smaller than the hardware resolution, compilation raises an error.

The array that `acquire` returns has additional dimensions for the sweeps. In the example above it is `(1, 21, 11, 2)`: 1 trigger × 21 frequencies × 11 gains × (I, Q).

Get the actual sweep points (after rounding) as follows:

```python
freqs = prog.get_pulse_param("probe", "freq", as_array=True)     # MHz
gains = prog.get_pulse_param("probe", "gain", as_array=True)
```

(tproc-feedback)=
## Branch on a readout result

```{literalinclude} ../examples_en/feedback.py
:language: python
:caption: examples_en/feedback.py
```

`read_and_jump(ro_ch, component, threshold, test, label)`: reads the accumulated value of the most recent window of readout `ro_ch`. `component` is `"I"` or `"Q"`, `test` is `">="` or `"<"`. If the condition is true, the program jumps to `label`.

- `threshold` is the **unnormalized accumulated sum** (the sum over the samples), a 24-bit signed integer.
- Before reading, you must call `wait_auto` to wait until the window ends and the result reaches the processor.
- Only readout 0–7 are connected to the processor; of these, 0 and 2–7 are available. readout 10 (DC in 0) is not connected and cannot be used for a conditional test.
- Arrange the jump so that it skips only the pulse commands. Put the `delay_auto()` that advances the time reference after the label, so that both paths advance the time reference by the same amount.

The threshold `100000` in the example is an example value; set it again for your signal. First use `read_accumulated` to see the accumulated value of I with the probe pulse and without it (mind the sign), then set the threshold midway between the two. Then the following pulse plays when the probe pulse is present and is skipped when it is absent.

Lower-level instructions <span class="st lib">Experimental</span>:

| Method | Effect |
|---|---|
| `read_input(ro_ch)` | Reads the accumulated I and Q values into the special registers `s_port_l`, `s_port_h` |
| `cond_jump(label, arg1, test, op=None, arg2=None)` | General conditional jump. `test`: `"Z"`/`"NZ"` (zero/non-zero), `"S"`/`"NS"` (negative/non-negative), `"F"`/`"NF"` (external flag). `op`: `"+"`, `"-"`, `">>"`, `"&"` |
| `jump(label)`, `label(name)` | Unconditional jump, label |
| `call(label)`, `ret()` | Subroutine |

(tproc-registers)=
## Registers and data memory

<span class="st lib">Experimental</span>

| Method | Effect |
|---|---|
| `add_reg(name=None, addr=None, init=None)` | Allocates a data register |
| `write_reg(dst, src)` | Writes a constant or the value of another register |
| `inc_reg(dst, src)` | Adds a constant or the value of a source register to the destination register |
| `read_dmem(dst, addr)`, `write_dmem(addr, src)` | Read and write the data memory |
| `read_wmem(name)`, `write_wmem(name)` | Read a waveform into the waveform registers and write it back (to modify pulse parameters while the program runs) |

To read and write the memories from the PC: `soc.load_mem(data, mem_sel="dmem", addr=0)`, `soc.read_mem(length, mem_sel="dmem", addr=0)`.

Aliases of the special registers: `s_rand` (random number), `s_usr_time` (current time), `s_div_q` / `s_div_r` (quotient and remainder of the division), `s_arith_l` (arithmetic result). The library has no Python methods for them; write raw instructions with `asm_inst()`.

(tproc-pins)=
## Digital pins

```python
self.trigger(pins=[0], t=0.0, width=0.02)      # 20 ns pulse on SPARE0
```

- Available pins: 0–3 (SPARE0–SPARE3, 1.8 V).
- `width` defaults to 10 processor cycles (23 ns).
- Trigger port 4 is reserved for [phase alignment](#phase).

(tproc-external)=
## External start

<span class="st lib">Experimental</span>

```python
prog.acquire(soc, start_src="external")        # each round waits for one pulse on SPARE5
```

The external start is level-sensitive: a periodic signal on SPARE5 restarts the program once per period, so give only one pulse per round.

(tproc-inspect)=
## Inspect and export the program

| Method | Effect |
|---|---|
| `print(prog.asm())` | Assembly text |
| `len(prog.binprog["pmem"])` | Number of program words used |
| `prog.get_time_param(tag, "t")` | Rounded time of the command tagged `tag` |
| `prog.get_pulse_param(name, "length")` | Rounded value of a pulse parameter; `"total_length"` is always available |
