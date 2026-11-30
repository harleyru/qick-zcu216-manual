# Continuous readout

Continuous readout opens readout windows one after another (with only a 13 ns gap between neighboring windows), and the PC fetches the results while the program runs. The instrument can therefore deliver data continuously, like a counter or a lock-in amplifier:

| Input | Data you get | Use |
|---|---|---|
| DC in 0, edge counting | The number of pulses in each time bin | Real-time count rate: aligning the optics, finding the sample, watching the counts change over time |
| RF in 0, IQ integration | I and Q of each time bin | Continuous monitoring of the transmission or reflection of a microwave cavity |

Pulsed experiments (each shot opens one or two windows at fixed times) still use [`acquire`](#acquire). Use continuous readout when you need an uninterrupted curve over time.

(stream-quick)=
## Usage

Continuous readout consists of two parts: a program that opens the windows, and a reader that fetches the data on the PC.

### Program

```{literalinclude} ../examples_en/stream_count.py
:language: python
:caption: examples_en/stream_count.py
```

When you use it, change these quantities:

| Quantity | Meaning | How to choose |
|---|---|---|
| `WIN` | Window period | An integer multiple of 7 processor cycles (16.28 ns). Anything from 1 µs to 1 s works |
| `PER_SHOT` | Number of windows per progress report | The number of windows in about 200 µs, at most 64, at least 1 |
| `LEAD` | Number of windows by which the triggers are issued ahead | A lead of at least 6 µs, and not less than 2 windows |
| `reps` | Total duration | The total number of windows is `reps × PER_SHOT`. To run indefinitely, set a very large number and stop it when you are done |
| Threshold | Counting threshold | Set it by the pulse height of the detector; see [The two thresholds](#counting-thresholds) |

To read IQ, change three things: set `RO` to 0 (RF in 0); remove the counting parameters from the readout declaration and write it as `declare_readout(ch=RO, length=WIN - GAP)`; specify the readout frequency in `add_readoutconfig`. Keep the `send_readoutconfig` of the example. Change `ro=` of the reader to 0 as well, connect the signal to RF in 0 and set its input attenuation.

(stream-reader)=
### Reader

The reader `AccStream` is in the helper modules of the manual (`helpers/readback.py`; see [Installation and connection](#install-pc)).

```python
from readback import AccStream

# prog, PER_SHOT and LEAD come from the example file above
s = AccStream(soc, prog, ro=10, per_shot=PER_SHOT, ahead=PER_SHOT + LEAD)
total = 100000                           # number of windows to fetch
s.start()                                # load and start the program
try:
    while s.pos < total:                 # s.pos is the number of entries already fetched
        first, data, lost = s.poll()     # fetch the newly arrived results
        counts = data[:, 0]              # the count of each window, starting from window number first
        if lost:
            print("lost", lost, "entries")
finally:
    s.stop()                             # stop the processor
```

`poll()` returns three values:

| Return value | Meaning |
|---|---|
| `first` | The index of the first entry in this batch. Entry i covers i × `WIN` to (i+1) × `WIN`, counted from the opening of the first window |
| `data` | An array of shape `(n, 2)`. For counting, `data[:, 0]` is the count; for IQ, the two columns are the accumulated sums of I and Q |
| `lost` | The number of entries lost before this batch because they were not fetched in time. 0 means none were lost |

- **Time comes from the index.** There is no hardware timestamp; time = index × window period. The index is still correct after data is lost.
- **Normalizing IQ.** Divide the accumulated sum by the number of samples in the window (`WIN` × 307.2 − 4) to get the average per sample.
- **How fast to poll.** When there is no new data, `poll()` returns an empty array, so you can poll as fast as possible; one poll takes about 3 ms. When you poll too slowly, data is overwritten on the board and lost, and `lost` reports it.
- **`s.stop()` stops only the processor.** Periodic-mode pulses issued earlier keep playing; you must [turn off the outputs](#quickstart-stop) separately.

(stream-rate)=
## How fast it can run

The bottleneck is the speed at which the PC fetches the data. The buffer on the board holds 8192 entries and is overwritten from the start once it is full; the PC must fetch the data before it is overwritten.

| Windows per second | Window period | Behavior |
|---|---|---|
| Below 200 000 | Above 5 µs | No data lost over long runs |
| 200 000–850 000 | 1.2–5 µs | No data lost in runs of a few seconds; long runs occasionally lose about 1 % |
| Above 850 000 | Below 1.2 µs | More and more data lost; above 1 000 000, data is lost continuously |

These are typical values; they depend on the PC and the network.

All data that is overwritten because it was not fetched in time is reported by `lost`. `lost` = 0 only means that nothing was overwritten; for the other cases see [Limitations](#stream-limits). The pause the PC can tolerate is 8192 × window period: 82 ms for a 10 µs window, 0.8 s for a 100 µs window.

(stream-how)=
## How it works

- **Time grid.** Window i starts at i × window period. The three automatic waits of the program (`initial_delay`, `final_wait`, `final_delay`) are all turned off, and each repetition only advances the time reference by a whole number of windows, so the grid is exact and there is no pause between repetitions.
- **Lead.** The processor issues each trigger a few windows ahead and then waits. This way the next trigger is always in time, and only a few instructions pile up in the instruction queue.
- **Progress counter.** After every `PER_SHOT` windows, the processor waits for these results to be written to the buffer and then increments the counter by one. When the reader reads the counter as n, it knows that the first n × `PER_SHOT` results are ready to fetch.
- **Ring buffer.** The results are written to the accumulated buffer of 8192 entries, which is overwritten from the start once it is full.

When you write the program, you must follow three rules:

| Quantity | Requirement | Reason |
|---|---|---|
| Window period | An integer multiple of 7 processor cycles (16.28 ns) | This equals 5 readout samples; only then do the clocks on both sides line up |
| Window length | 4 samples (13 ns) shorter than the window period | If the next trigger comes less than 4 samples after a window ends, this trigger is dropped and all data after it is shifted |
| Lead | 6 µs or more | The trigger must arrive before the window starts |

The 13 ns in the gap is the only dead time. For a 10 µs window, the dead time is 0.13 %.

(stream-limits)=
## Limitations

| Limitation | Description |
|---|---|
| Timestamps | There is no hardware timestamp; time = index × window period |
| Fetch latency | Data is at most `PER_SHOT` windows plus one poll (about 3 ms) late |
| Reading several channels at once | Not verified. Each additional channel adds one transfer |
| Run duration | Set by `reps`; the counter is 32 bits |
| Use together with `acquire` | Not possible; the two use the same buffer and the same processor |
| On-board decisions | The readings of DC in 0 cannot be used for conditional jumps in the processor |
| First reading | The first entry of each run (index 0) is occasionally wrong: discard it |
| Window boundaries | When a pulse falls exactly on the boundary between two windows, it may be counted in the neighboring window, or counted once by each of the two windows. With periodic test pulses, this does not happen in most runs; in an unlucky run, about one entry in several tens of thousands counts 1 too many |

:::{admonition} The streaming interface built into the library
:class: note

`acquire` internally uses a thread on the board. You can also call it directly: `soc.start_readout(...)` starts it and `soc.poll_data()` fetches the data. Its speed is comparable to `AccStream`, but the 9th entry of each batch is wrong, and it aborts outright when the data is not fetched in time. That is why `AccStream` is used here.
:::
