# Timing processor

The timing processor (tProc) is a small processor that executes a program in order and sends timestamped commands to the generators, readout channels, and digital pins. Because it has loops, registers, and conditional jumps, long sequences and sweeps run entirely on the board, and the PC does not have to reload the program point by point.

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
| Inputs | 8 (results of readout 0–7, of which 0 and 2–7 are available) |
| Features | Random-number generation, a divider, an arithmetic unit, and access to the current time |

(tproc-time)=
## Time control

| Method | Effect |
|---|---|
| `delay(t)` | Moves the time reference later by `t` |
| `delay_auto(t=0, gens=True, ros=True)` | Moves the time reference to the end of the last pulse or readout window plus `t` |
| `wait(t)` | Halts the processor until time reaches `t` after the reference |
| `wait_auto(t=0, gens=False, ros=True)` | Halts the processor until the end of the last readout window plus `t` |
| `resync(t=0.05)` | Advances the time reference to at least `t` ahead of the execution time. Call it after waiting for an external signal |

The `t` argument in `pulse`, `trigger`, and `send_readoutconfig` is relative to the time reference. For `pulse`, you can also set `t` to `"auto"` to place the pulse immediately after the previous one on the same generator.

:::{admonition} Two rules
:class: warning

- **Write commands in time order.** If you place a window trigger after 200 pulse instructions, the window of the first shot opens about 1.8 µs late.
- **Commands go out late when the processor cannot keep up.** If a short period contains many pulses, the processor may fall behind schedule. Use loops to reduce the number of instructions, or leave a margin with `delay` at the start of the sequence.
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

- Each loop level uses one of the 16 data registers, and loop names must be unique.
- The loop count is a 32-bit integer.
- Advance time inside the loop body with `delay` so the time reference accumulates on every iteration.

The example below runs a sequence that repeats for a long time. Its loops total 1 billion periods, or about 8 hours, so stop it yourself when you are done.

```{literalinclude} ../examples_en/periodic.py
:language: python
:caption: examples_en/periodic.py
```

```python
prog.config_all(soc)        # write the program and envelopes, configure the generators
soc.tproc.reset()           # reset the processor before starting (see Phase repeatability)
soc.start_tproc()
```

To stop the sequence:

```python
soc.stop_tproc()            # stop the processor
soc.reset_gens()            # generator outputs return to zero
```

Loops save program memory. Program memory holds 4096 words and each pulse takes about one word, so an unrolled program fits at most about 3900 pulses, whereas a repeated unit written as a loop is stored only once. A sequence with 2052 pulses per period (XY8-128 or CPMG-1024) still fits unrolled. By contrast, XY8-256 has 4100 pulses and does not fit unrolled, yet written as a loop it takes fewer than 200 words.

:::{admonition} Make the loop unit an integer number of processor cycles long
:class: note

Each loop iteration advances the time reference by the same integer number of processor cycles. If the unit length is not an integer multiple of 2.325 ns, the rounding error accumulates with every iteration. In the examples, every time is written as `n * TICK`.
:::

(tproc-sweeps)=
## Parameter sweeps

```{literalinclude} ../examples_en/sweep.py
:language: python
:caption: examples_en/sweep.py
```

- `add_loop(name, count)` declares one sweep loop level, with the first loop you add on the outside.
- `QickSweep1D(loop, start, end)` defines a value that varies linearly from `start` to `end` within that loop. You can use it for `freq`, `phase`, `gain`, `length`, or time `t`.
- To vary a value across several loop levels, write `start + QickSpan("loop1", span1) + QickSpan("loop2", span2)`.
- If the step is smaller than the hardware resolution, compilation raises an error.

The array returned by `acquire` gains extra dimensions for the sweeps. In the example above, its shape is `(1, 21, 11, 2)` for 1 trigger × 21 frequencies × 11 gains × (I, Q).

Read the actual rounded sweep points with:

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

`read_and_jump(ro_ch, component, threshold, test, label)` reads the accumulated value from the most recent window on readout channel `ro_ch`. Set `component` to `"I"` or `"Q"` and `test` to `">="` or `"<"`. When the condition is true, the program jumps to `label`.

- `threshold` is the **unnormalized accumulated sum** over the samples, stored as a 24-bit signed integer.
- Before reading, you must call `wait_auto` to wait until the window ends and the result reaches the processor.
- Only readout 0–7 are connected to the processor, and of these, 0 and 2–7 are available. readout 10 (DC in 0) is not connected and cannot be used for a conditional test.
- Arrange the jump so it skips only the pulse commands, and put the `delay_auto()` that advances the time reference after the label so both paths advance the time reference by the same amount.

The threshold `100000` in the example is only an example value, so determine it for your own signal. First call `read_accumulated` to measure the accumulated I value with and without the probe pulse, paying attention to the sign, and set the threshold midway between the two. With that threshold, the following pulse plays when the probe pulse is present and is skipped when it is absent.

Lower-level instructions <span class="st lib">Experimental</span>:

| Method | Effect |
|---|---|
| `read_input(ro_ch)` | Reads the accumulated I and Q values into the special registers `s_port_l` and `s_port_h` |
| `cond_jump(label, arg1, test, op=None, arg2=None)` | General conditional jump. `test` takes `"Z"`/`"NZ"` (zero/non-zero), `"S"`/`"NS"` (negative/non-negative), or `"F"`/`"NF"` (external flag), and `op` takes `"+"`, `"-"`, `">>"`, or `"&"` |
| `jump(label)`, `label(name)` | Unconditional jump and label |
| `call(label)`, `ret()` | Subroutine |

(tproc-registers)=
## Registers and data memory

<span class="st lib">Experimental</span>

| Method | Effect |
|---|---|
| `add_reg(name=None, addr=None, init=None)` | Allocates a data register |
| `write_reg(dst, src)` | Writes a constant or the value of another register |
| `inc_reg(dst, src)` | Adds a constant or the value of a source register to the destination register |
| `read_dmem(dst, addr)`, `write_dmem(addr, src)` | Reads and writes data memory |
| `read_wmem(name)`, `write_wmem(name)` | Reads a waveform into the waveform registers or writes it back to modify pulse parameters while the program runs |

Read and write memory from the PC with `soc.load_mem(data, mem_sel="dmem", addr=0)` and `soc.read_mem(length, mem_sel="dmem", addr=0)`.

Special registers use the aliases `s_rand` for a random number, `s_usr_time` for the current time, `s_div_q` and `s_div_r` for the quotient and remainder of division, and `s_arith_l` for the arithmetic result. The library has no Python methods for them, so write raw instructions with `asm_inst()`.

(tproc-pins)=
## Digital pins

```python
self.trigger(pins=[0], t=0.0, width=0.02)      # 20 ns pulse on SPARE0
```

- Pins 0–3 are available (SPARE0–SPARE3, 1.8 V).
- `width` defaults to 10 processor cycles (23 ns).
- Trigger port 4 is reserved for [phase alignment](#phase).

(tproc-external)=
## External start

<span class="st lib">Experimental</span>

```python
prog.acquire(soc, start_src="external")        # each round waits for one pulse on SPARE5
```

External start is level-sensitive. A periodic signal on SPARE5 restarts the program once per period, so send only one pulse per round.

(tproc-inspect)=
## Inspect and export the program

| Method | Effect |
|---|---|
| `print(prog.asm())` | Assembly text |
| `len(prog.binprog["pmem"])` | Number of program words used |
| `prog.get_time_param(tag, "t")` | Rounded time of the command tagged `tag` |
| `prog.get_pulse_param(name, "length")` | Rounded value of a pulse parameter, with `"total_length"` always available |
