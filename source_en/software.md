# Software overview

Before you write a program, you need to know where each part runs, how time is counted, and which ways you can write a program.

(concepts-parts)=
## Three parts

| Part | Where | What it does |
|---|---|---|
| Your Python program | PC | Describes the pulse sequence and compiles it into processor instructions |
| qick-server | ARM processor on the board | Writes the instructions and envelopes into the FPGA, starts the processor, and sends the data back |
| FPGA firmware | Board | The tProc sends commands to the generators, readouts, and pins according to the schedule |

Your PC compiles the sequence using only `soccfg`, with no network connection required. You can check offline whether a sequence compiles and how much program memory it uses.

:::{admonition} Limits of remote calls
:class: note

The PC cannot read or write FPGA registers directly. It can only call the methods exposed by qick-server (see [API quick reference](#api-soc)) and the methods of the two sub-objects `soc.tproc` and `soc.streamer`.
:::

(concepts-programs)=
## Two ways to write a program

| Class | Suited for | Structure |
|---|---|---|
| `AveragerProgramV2` | Measurements with readout that repeat many shots | Override `_initialize` for declarations and definitions and `_body` for the timeline of one shot. The library adds the repetition loop and counter automatically |
| `QickProgramV2` | Sequences that only transmit, do not receive, and repeat forever, or cases where you need full control of the structure | Write everything in `__init__`, from the start to `end()` |

`AveragerProgramV2(soccfg, reps, final_delay, final_wait=0, initial_delay=1.0, reps_innermost=False, cfg=None)` builds a program with this structure:

1. `_initialize`
2. Move the time reference later by `initial_delay`
3. Enter the loop levels. By default, `reps` is the outermost loop, loops added with `add_loop` sit inside it, and among the loops added with `add_loop`, the first one added is outermost (see [Parameter sweeps](#tproc-sweeps))
4. `_body`
5. Wait for the last readout window to end (`final_wait`), then move the time reference later by `final_delay`
6. Increment the counter and go back to step 3

Two terms are used throughout this manual. Running `_body` once is a **shot**, and running the whole program from start to end is a **round**. `reps` is the number of shots repeated at each sweep point, or the number of shots in one round when there is no sweep. `rounds` is the number of rounds (see [The difference between reps and rounds](#acquire-reps)).

(concepts-time)=
## How time is counted

In pulse, timing, and readout configuration parameters, time is in **microseconds**, frequency is in **MHz**, phase is in **degrees**, and gain is a normalized value from **−1 to 1**. Quantities given as a number of cycles or samples are marked separately.

The processor has two times:

- **Time reference**: the `t` in `pulse` and `trigger` is relative to it, and `delay(t)` moves it later.
- **Execution time**: the moment when the processor actually executes an instruction. The processor places timestamped commands into a queue in advance, and the scheduler dispatches them when their time arrives, so execution time usually runs ahead of the time reference.

Two rules follow from this:

- **Write commands in time order.** The processor executes instructions one by one. If you place a window trigger after 200 pulse instructions, the first shot's window opens about 1.8 µs late.
- **`wait` and `delay` are different.** `wait(t)` stops the processor until time reaches `t`, whereas `delay(t)` only moves the time reference and does not stop the processor. To read a readout result and then make a decision, you must `wait` first (see [Branch on a readout result](#tproc-feedback)).

(concepts-quantization)=
## Times and lengths are rounded

| Quantity | Rounded to | Grid |
|---|---|---|
| Start time of pulses and triggers | Processor clock 430.08 MHz | 2.325 ns |
| Length of RF pulses (gen 4–7) | Generator clock 599.04 MHz | 1.669 ns |
| Length of DC pulses (gen 12–15) | Generator clock 430.08 MHz | 2.325 ns |
| Readout window length | Readout clock 307.2 MHz | 3.255 ns |

The library rounds values automatically without raising an error. To find the exact actual value, convert with `soccfg.us2cycles()` and `soccfg.cycles2us()`, or write the times directly as an integer number of cycles as the examples do. See [Clocks and time quantization](#clocks) for more.

(concepts-phase)=
## Frequency and phase

- Inside the generator, a digital oscillator (DDS) runs continuously, and each pulse adds its `phase` to the current phase of this oscillator. Under the "rotating frame" convention, two pulses at the same frequency with no oscillator reset between them have a rotating-frame phase difference equal to the difference of their `phase` values. On an oscilloscope, the phase difference of the actual carrier also includes 360° × frequency (MHz) × time interval (µs).
- The readout channel also has its own oscillator, which down-converts the input signal to zero frequency.
- Both frequencies must be integer multiples of their own frequency steps to stay coherent over a long time. Specify `ro_ch=` when you define the pulse and `gen_ch=` when you define the readout configuration, and the library rounds both sides to a common grid.
- Reloading the program does not automatically return the oscillator phase to the same value. When you need a repeatable phase, see [Phase repeatability](#phase).
