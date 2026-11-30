# Acquisition and data readback

The three ways to run a program, what each one returns, and how to get the data of every shot.

(acquire-entry)=
## Three entry points

| Method | Purpose | Returns |
|---|---|---|
| `prog.acquire(soc, ...)` | Integrated readout, accumulated shot by shot and then averaged | One array per readout, I/Q divided by the number of points in the window |
| `prog.acquire_decimated(soc, ...)` | Time trace inside the window | One array per readout, not normalized |
| `prog.run_rounds(soc, ...)` | Plays only, reads no data | `None` |

Common parameters:

| Parameter | Default | Description |
|---|---|---|
| `rounds` | 1 | Number of times the whole program runs; the results are averaged on the PC |
| `load_envelopes` | `True` | Whether to write the envelopes again |
| `start_src` | `"internal"` | `"external"`: each round waits for an external trigger |
| `progress` | `True` | Progress bar. Set it to `False` when you run from a script |
| `remove_offset` | `True` | Subtracts the intrinsic DC offset of the readout |

`acquire` also has `threshold` and `angle`: with a threshold given, the returned I is the "fraction of shots above the threshold", and `prog.get_shots()` returns 0/1 for each shot.

(acquire-reps)=
## The difference between reps and rounds

| | `reps` (set when you construct the program) | `rounds` (set at acquisition) |
|---|---|---|
| Where it repeats | On the board, in a loop of the processor | On the PC, by restarting the program |
| Interval between two repetitions | `final_delay` | On the order of 10 ms |
| Carrier phase | Continuous, coherent between shots | Each round starts in a different state, with a different phase |

:::{admonition} Averaging IQ over rounds loses amplitude
:class: warning

For example, after averaging 300 rounds, the amplitude of the loopback signal may be less than half of that of a single round. For coherent averaging over rounds, add the [phase-alignment preamble](#phase-preamble) at the start of the program; or use only `reps` and leave `rounds` at 1.
:::

(acquire-raw)=
## Get the data of every shot

`acquire` returns averages. To get the data of every shot, read it directly from the accumulated buffer with `read_accumulated` from the manual's helper module:

```python
from readback import read_accumulated          # helpers/readback.py, see "Installation and connection"

ro_ch, reps, n = 0, 200, 1                    # readout channel, the reps given when constructing the program, number of windows opened on this channel per shot

prog.acquire(soc, rounds=1, progress=False)    # run one round
raw = read_accumulated(soc, ro_ch, reps * n)
raw = raw.reshape(reps, n, 2)                  # accumulated I and Q sums for each shot and each window
```

The code above applies to programs without sweep loops.

- The values are sums over the samples in the window. Divide by the number of samples in the window to get the average per sample.
- For an edge counting readout: `raw[..., 0]` is the count of each window.
- One round holds at most 8191 values (4095 shots with two windows per shot). Split a longer acquisition into several rounds: run only one round at a time (`rounds=1`), read back and save the data of that round, then run the next round; or use [continuous readout](#stream).

The library's own per-shot interfaces are `prog.get_raw()[0]` (shape `(reps, n, 2)`, keeps only the last round) and `prog.get_rounds()` (the average of each round separately). They are affected by the defect described below.

(acquire-bug)=
### Why you should not use the per-shot data of acquire directly

In every transfer from the accumulated buffer, the 9th value becomes the value that follows it. The data stored in the buffer is correct; the error is in the transfer. `acquire` reads back in batches of about 819 values, so about one value in every 800 is replaced by its neighbor.

| Use | Effect |
|---|---|
| Averaging over many shots | About 0.12 % of the values are replaced by a neighbor; usually negligible |
| Shot-by-shot analysis, single-shot discrimination | One value in every 800 is wrong |
| Subtracting two windows (signal minus reference) | About 0.12 % of the values for one window are replaced by values from the other, introducing a systematic error |

After a round ends, `read_accumulated` reads the specified number of values from the buffer and fills in the 9th value with a second read. The reader of [continuous readout](#stream) reads 9 extra entries at the front of every transfer and discards them. Both return correct data.

(acquire-direct)=
## Read the buffers directly

| Method | Returns | Limits |
|---|---|---|
| `soc.get_accumulated(ch, address=0, length=N)` | `(N, 2)` int32, accumulated sums of I and Q | `N` must be less than 8192; omitting `length` raises an error |
| `soc.get_decimated(ch, address=0, length=N)` | `(N, 2)` int16 | `N` must be less than the decimated buffer length; omitting `length` raises an error |

The transfer length is padded to an even number.

(acquire-manual)=
## Run step by step

Use this method to start a sequence that loops forever.

```python
prog.config_all(soc)         # compile, write the program and envelopes, configure the generators and readouts
soc.tproc.reset()
soc.start_tproc()
try:
    time.sleep(10)           # the sequence is playing; do your measurement here (import time first)
finally:
    soc.stop_tproc()         # also stops on an error or an interrupt
    soc.reset_gens()         # if the program uses periodic mode, only this step returns the output to zero
```

| Method | Effect |
|---|---|
| `prog.config_all(soc, load_envelopes=True)` | Writes everything but does not start; does not configure the readout buffers |
| `prog.config_bufs(soc, enable_avg=True, enable_buf=True)` | Configures and enables the readout buffers |
| `soc.start_tproc()` / `soc.stop_tproc()` | Start / stop |
| `soc.tproc.reset()` | Resets the processor. Call it before every start |
| `soc.get_tproc_counter(addr=1)` | Number of completed shots (`AveragerProgramV2` uses counter 1) |
| `soc.reload_mem()` | Restores the data and waveform memories to their contents at program load |
| `soc.reset_gens()` | Plays a zero-amplitude pulse on every generator, which ends the periodic mode output |

(acquire-speed)=
## Speed

With edge counting, 20.2 µs per shot, two windows, 4000 shots per round and the data read back after every round, the rate is about 32 500 shots per second: 66 % of the time is spent playing; the rest is loading and reading data. For more values, see [Specifications](#specs-speed).
