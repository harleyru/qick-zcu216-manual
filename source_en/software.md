# Software overview

A few things you need to know before you write a program: what runs where, how time is counted, and which ways there are to write a program.

(concepts-parts)=
## Three parts

| Part | Where | What it does |
|---|---|---|
| Your Python program | PC | Describes the pulse sequence and compiles it into processor instructions |
| qick-server | ARM processor of the board | Writes the instructions and envelopes into the FPGA, starts the processor, and sends the data back |
| FPGA firmware | Board | The tProc sends commands to the generators, readouts and pins according to the schedule |

Compilation is done on the PC. It needs only `soccfg` and no network connection. So you can check offline whether a sequence compiles and how much program memory it uses.

:::{admonition} Limits of remote calls
:class: note

The PC can only call the methods that qick-server exposes (see [API quick reference](#api-soc)) and the methods of the two sub-objects `soc.tproc` and `soc.streamer`. It cannot read or write FPGA registers directly.
:::

(concepts-programs)=
## Two ways to write a program

| Class | Suited for | Structure |
|---|---|---|
| `AveragerProgramV2` | Measurements with readout that repeat many shots | Override `_initialize` (declarations and definitions) and `_body` (the timeline of one shot); the library adds the repetition loop and the counter automatically |
| `QickProgramV2` | Sequences that only transmit, do not receive and repeat forever, or when you need full control of the structure | Write everything in `__init__`, from the start to `end()` |

`AveragerProgramV2(soccfg, reps, final_delay, final_wait=0, initial_delay=1.0, reps_innermost=False, cfg=None)` generates a program with this structure:

1. `_initialize`
2. The time reference moves later by `initial_delay`
3. Enter the loop levels: `reps` is the outermost by default, the loops added with `add_loop` are inside it, and, among the loops added with `add_loop`, the first one added is outermost (see [Parameter sweeps](#tproc-sweeps))
4. `_body`
5. Wait for the last readout window to end (`final_wait`), then move the time reference later by `final_delay`
6. Increment the counter and go back to step 3

Two words are used throughout this manual: one execution of `_body` is a **shot**, and one run of the whole program from start to end is a **round**. `reps` is the number of shots repeated at each sweep point (without a sweep it is the number of shots in one round), and `rounds` is the number of rounds, see [The difference between reps and rounds](#acquire-reps).

(concepts-time)=
## How time is counted

In the parameters of pulses, timing and readout configurations, the unit of time is **microseconds**, of frequency **MHz** and of phase **degrees**; gain is a normalized value from **−1 to 1**. Quantities given as a number of cycles or samples are marked separately.

The processor has two times:

- **Time reference**: the `t` in `pulse` and `trigger` is relative to it. `delay(t)` pushes it later.
- **Execution time**: the instruction that the processor has actually reached. The processor puts timestamped commands into a queue in advance, and the scheduler sends them out when their time comes, so the execution time is usually ahead of the time reference.

Two rules follow from this:

- **Write commands in time order.** The processor executes the instructions one by one. If a window trigger is written after 200 pulse instructions, the window of the first shot opens about 1.8 µs late.
- **`wait` and `delay` are different.** `wait(t)` stops the processor until the time reaches `t`; `delay(t)` only moves the time reference, and the processor does not stop. To read a readout result and then make a decision, you must `wait` first, see [Branch on a readout result](#tproc-feedback).

(concepts-quantization)=
## Times and lengths are all rounded

| Quantity | Rounded to | Grid |
|---|---|---|
| Start time of pulses and triggers | Processor clock 430.08 MHz | 2.325 ns |
| Length of RF pulses (gen 4–7) | Generator clock 599.04 MHz | 1.669 ns |
| Length of DC pulses (gen 12–15) | Generator clock 430.08 MHz | 2.325 ns |
| Readout window length | Readout clock 307.2 MHz | 3.255 ns |

The library rounds automatically and raises no error. To know the actual value exactly, convert with `soccfg.us2cycles()` and `soccfg.cycles2us()`, or write the times directly as an integer number of cycles, as the examples do. For more, see [Clocks and time quantization](#clocks).

(concepts-phase)=
## Frequency and phase

- Inside the generator there is a digital oscillator (DDS) that runs continuously. The `phase` of each pulse is added to the current phase of this oscillator. This is the "rotating frame" convention: for two pulses at the same frequency, with no oscillator reset between them, the phase difference in the rotating frame is the difference of their `phase` values; seen on an oscilloscope, the phase difference of the actual carrier also includes 360° × frequency (MHz) × time interval (µs).
- The readout channel also has its own oscillator. It down-converts the input signal to zero frequency.
- The frequencies on both sides must be integer multiples of their own frequency steps to stay coherent over a long time. Give `ro_ch=` when you define the pulse and `gen_ch=` when you define the readout configuration, and the library rounds both sides to a common grid.
- After the program is loaded again, the phase of the oscillator does not return to the same value by itself. When you need a repeatable phase, see [Phase repeatability](#phase).
