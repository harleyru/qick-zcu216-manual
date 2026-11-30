# Continuous readout

Continuous readout opens readout windows one after another with only a 13 ns gap between adjacent windows, while the PC fetches results as the program runs. The instrument can therefore output data continuously, like a counter or a lock-in amplifier.

| Input | Data you get | Use |
|---|---|---|
| DC in 0, edge counting | Pulse count in each time bin | Real-time count rate for aligning the optics, finding the sample, or watching counts change over time |
| RF in 0, IQ integration | I and Q of each time bin | Continuous monitoring of microwave cavity transmission or reflection |

For pulsed experiments where each shot opens one or two windows at fixed times, keep using [`acquire`](#acquire). Use continuous readout when you need an uninterrupted curve over time.

(stream-quick)=
## Usage

Continuous readout uses two pieces, a program that opens the windows and a reader that fetches the data on the PC.

### Program

```{literalinclude} ../examples_en/stream_count.py
:language: python
:caption: examples_en/stream_count.py
```

Change these quantities as needed.

| Quantity | Meaning | How to choose |
|---|---|---|
| `WIN` | Window period | Integer multiple of 7 processor cycles (16.28 ns), from 1 µs to 1 s |
| `PER_SHOT` | Windows per progress report | Number of windows in about 200 µs, from 1 to 64 |
| `LEAD` | How many windows ahead to issue triggers | At least 6 µs and not less than 2 windows |
| `reps` | Total duration | Total window count is `reps × PER_SHOT`. To run indefinitely, set a very large number and stop it when you are done |
| Threshold | Counting threshold | Set from the pulse height of the detector. See [The two thresholds](#counting-thresholds) |

To read IQ, change three things in the program. Set `RO` to 0 for RF in 0, drop the counting parameters from the readout declaration so it reads `declare_readout(ch=RO, length=WIN - GAP)`, and specify the readout frequency in `add_readoutconfig`. Keep `send_readoutconfig` from the example. Also set `ro=` on the reader to 0, connect your signal to RF in 0, and set its input attenuation.

(stream-reader)=
### Reader

The `AccStream` reader is in the manual's helper module `helpers/readback.py`. See [Installation and connection](#install-pc).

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

`poll()` returns three values.

| Return value | Meaning |
|---|---|
| `first` | Index of the first entry in this batch. Entry i covers i × `WIN` to (i+1) × `WIN` from the opening of the first window |
| `data` | Array of shape `(n, 2)`. For counting, `data[:, 0]` holds the counts. For IQ, the two columns hold the accumulated sums of I and Q |
| `lost` | Entries lost before this batch because they were not fetched in time. 0 means none were lost |

- There is no hardware timestamp, so time = index × window period. The index stays correct even after data is lost.
- For IQ data, divide the accumulated sum by the number of samples in the window (`WIN` × 307.2 − 4) to get the average per sample.
- When there is no new data, `poll()` returns an empty array, so you can poll as fast as you like. One poll takes about 3 ms. If you poll too slowly, new data overwrites old data on the board and `lost` reports the dropped entries.
- `s.stop()` stops only the processor. Periodic-mode pulses started earlier keep playing, so you must [turn off the outputs](#quickstart-stop) separately.

(stream-rate)=
## How fast it can run

The bottleneck is how fast the PC fetches data. The buffer on the board holds 8192 entries and overwrites from the start once full, so the PC must fetch entries before they are overwritten.

| Windows per second | Window period | Behavior |
|---|---|---|
| Below 200 000 | Above 5 µs | No data lost over long runs |
| 200 000–850 000 | 1.2–5 µs | No data lost over a few seconds, while long runs occasionally lose about 1 % |
| Above 850 000 | Below 1.2 µs | Increasing losses, and above 1 000 000 data is lost continuously |

These are typical values and depend on the PC and the network.

`lost` reports all data overwritten because it was not fetched in time. `lost` = 0 only means nothing was overwritten. For other cases, see [Limitations](#stream-limits). The pause the PC can tolerate is 8192 × window period, which comes to 82 ms for a 10 µs window and 0.8 s for a 100 µs window.

(stream-how)=
## How it works

- Window i starts at i × window period. All three automatic program waits (`initial_delay`, `final_wait`, and `final_delay`) are turned off, and each repetition only advances the time reference by a whole number of windows, so the grid is exact with no pause between repetitions.
- The processor issues each trigger a few windows ahead and then waits, so the next trigger is always in time and only a few instructions pile up in the instruction queue.
- After every `PER_SHOT` windows, the processor waits for those results to be written to the buffer and increments the progress counter by one. Once the reader reads the counter as n, it knows the first n × `PER_SHOT` results are ready to fetch.
- The results go into an 8192-entry accumulated buffer that overwrites from the start once full.

Your program must follow three rules.

| Quantity | Requirement | Reason |
|---|---|---|
| Window period | Integer multiple of 7 processor cycles (16.28 ns) | Equals 5 readout samples, which is needed for the clocks on both sides to line up |
| Window length | 4 samples (13 ns) shorter than the window period | If the next trigger arrives less than 4 samples after a window ends, that trigger is dropped and all data after it is shifted |
| Lead | 6 µs or more | The trigger must arrive before the window starts |

The 13 ns gap is the only dead time. For a 10 µs window, that is 0.13 %.

(stream-limits)=
## Limitations

| Limitation | Description |
|---|---|
| Timestamps | No hardware timestamp, so time = index × window period |
| Fetch latency | Data arrives at most `PER_SHOT` windows plus one poll (about 3 ms) late |
| Reading several channels at once | Not verified. Each additional channel adds one transfer |
| Run duration | Set by `reps` with a 32-bit counter |
| Use together with `acquire` | Not possible because both use the same buffer and the same processor |
| On-board decisions | Readings from DC in 0 cannot drive conditional jumps in the processor |
| First reading | The first entry of each run (index 0) is occasionally wrong, so discard it |
| Window boundaries | A pulse landing right on a window boundary can be counted in the adjacent window, or counted once by each of the two windows. With periodic test pulses, this does not happen in most runs, though in an unlucky run about one entry in several tens of thousands counts 1 too many |

:::{admonition} The library's built-in streaming interface
:class: note

`acquire` uses a thread on the board internally. You can also call it directly with `soc.start_readout(...)` to start and `soc.poll_data()` to fetch the data. Its speed is comparable to `AccStream`, but the 9th entry of each batch is wrong and it aborts outright when data is not fetched in time. That is why this manual uses `AccStream`.
:::
