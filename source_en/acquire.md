# Acquisition and data readback

Three ways to run a program, what each one returns, and how to read back data for every shot.

(acquire-entry)=
## Three entry points

| Method | Purpose | Returns |
|---|---|---|
| `prog.acquire(soc, ...)` | Integrated readout, accumulated shot by shot and averaged | One array per readout, with I/Q divided by the number of points in the window |
| `prog.acquire_decimated(soc, ...)` | Time trace inside the window | One array per readout, not normalized |
| `prog.run_rounds(soc, ...)` | Plays only, reads no data | `None` |

Common parameters:

| Parameter | Default | Description |
|---|---|---|
| `rounds` | 1 | Number of times the whole program runs. Results are averaged on the PC |
| `load_envelopes` | `True` | Whether to write the envelopes again |
| `start_src` | `"internal"` | Wait for an external trigger before each round when set to `"external"` |
| `progress` | `True` | Show a progress bar. Set to `False` when calling from a script |
| `remove_offset` | `True` | Subtract the intrinsic DC offset of the readout |

`acquire` also accepts `threshold` and `angle`. When you set a threshold, the returned I is the fraction of shots above the threshold, and `prog.get_shots()` returns 0 or 1 for each shot.

(acquire-reps)=
## The difference between reps and rounds

| | `reps` (set when you construct the program) | `rounds` (set at acquisition) |
|---|---|---|
| Where it repeats | On the board, in a processor loop | On the PC, by restarting the program |
| Interval between repetitions | `final_delay` | On the order of 10 ms |
| Carrier phase | Continuous and coherent between shots | Each round starts in a different state with a different phase |

:::{admonition} Averaging IQ over rounds loses amplitude
:class: warning

After averaging 300 rounds, for example, the loopback signal amplitude can drop to less than half of a single round's amplitude. To average coherently over rounds, add the [phase-alignment preamble](#phase-preamble) at the start of the program, or use `reps` alone and leave `rounds` at 1.
:::

(acquire-raw)=
## Get the data of every shot

`acquire` returns averaged results. To get the data for every shot, read directly from the accumulated buffer with `read_accumulated` from the manual's helper module:

```python
from readback import read_accumulated          # helpers/readback.py, see "Installation and connection"

ro_ch, reps, n = 0, 200, 1                    # readout channel, the reps given when constructing the program, number of windows opened on this channel per shot

prog.acquire(soc, rounds=1, progress=False)    # run one round
raw = read_accumulated(soc, ro_ch, reps * n)
raw = raw.reshape(reps, n, 2)                  # accumulated I and Q sums for each shot and each window
```

This pattern applies to programs without sweep loops.

- The values are sums over the samples in the window. Divide by the number of samples in the window to get the average per sample.
- For an edge counting readout, `raw[..., 0]` holds the count for each window.
- One round holds at most 8191 values (4095 shots with two windows per shot). For longer acquisitions, run one round at a time (`rounds=1`), read back and save each round's data before starting the next, or use [continuous readout](#stream).

The library's own per-shot interfaces are `prog.get_raw()[0]`, which has shape `(reps, n, 2)` and keeps only the last round, and `prog.get_rounds()`, which returns each round's average. Both are affected by the transfer defect described next.

(acquire-bug)=
### Why you should not use per-shot data from acquire directly

Every transfer from the accumulated buffer replaces the 9th value with the value that follows it. The data stored in the buffer is correct; the error happens in the transfer. Because `acquire` reads back in batches of about 819 values, roughly one value in every 800 is replaced by its neighbor.

| Use | Effect |
|---|---|
| Averaging over many shots | About 0.12 % of values are replaced by a neighbor, which is usually negligible |
| Shot-by-shot analysis, single-shot discrimination | One value in every 800 is wrong |
| Subtracting two windows (signal minus reference) | About 0.12 % of the values in one window are replaced by values from the other, introducing a systematic error |

After a round ends, `read_accumulated` reads the specified number of values from the buffer and fills in the 9th value with a second read. The [continuous readout](#stream) reader reads 9 extra entries at the front of every transfer and discards them. Both return correct data.

(acquire-direct)=
## Read the buffers directly

| Method | Returns | Limits |
|---|---|---|
| `soc.get_accumulated(ch, address=0, length=N)` | `(N, 2)` int32, accumulated sums of I and Q | `N` must be less than 8192. Omitting `length` raises an error |
| `soc.get_decimated(ch, address=0, length=N)` | `(N, 2)` int16 | `N` must be less than the decimated buffer length. Omitting `length` raises an error |

The transfer length is padded to an even number.

(acquire-manual)=
## Run step by step

Use these steps to start a sequence that loops forever.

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
| `prog.config_all(soc, load_envelopes=True)` | Writes everything without starting, and does not configure the readout buffers |
| `prog.config_bufs(soc, enable_avg=True, enable_buf=True)` | Configures and enables the readout buffers |
| `soc.start_tproc()` / `soc.stop_tproc()` | Start / stop |
| `soc.tproc.reset()` | Resets the processor. Call it before every start |
| `soc.get_tproc_counter(addr=1)` | Number of completed shots (`AveragerProgramV2` uses counter 1) |
| `soc.reload_mem()` | Restores data and waveform memories to their contents at program load |
| `soc.reset_gens()` | Plays a zero-amplitude pulse on every generator to stop periodic mode output |

(acquire-speed)=
## Speed

With edge counting, 20.2 µs per shot, two windows, 4000 shots per round, and data read back after every round, throughput is about 32 500 shots per second. Playback takes 66 % of the time, while loading and reading data take the rest. See [Specifications](#specs-speed) for more numbers.
