# Phase repeatability

With no special measures, when you load the same program twice, the carrier phase is random. This page explains how to make the phase the same after every load.

You need it when:

- Results from several loads are averaged coherently or compared with each other, for example when you compare the phase of each point in a point-by-point scan.
- You use `rounds` to average IQ traces over several rounds.
- The phase of the microwave pulses must be fixed relative to another signal (another generator, an external reference).

You do not need it when you only compare the phases of the shots of one generator within one run: they are coherent anyway.

(phase-steps)=
## Procedure

| Step | When | What to do |
|---|---|---|
| 1 | After every restart of qick-server | [Calibrate the alignment shift](#phase-shift) |
| 2 | When you write the program | Add the [phase-alignment preamble](#phase-preamble) at the start of the program |
| 3 | At every start | [Reset the processor](#phase-start) before starting |

(phase-why)=
## How it works

The phase is not repeatable for three reasons, and each has its own measure:

| Cause | Measure |
|---|---|
| The oscillator of a generator keeps running between programs, so its phase is arbitrary when a new program starts | Reset the phase once at the start of the program |
| The clocks of the processor and of the RF generators coincide only once every 65.1 ns (28 processor cycles). The moment at which the PC starts the processor is random, so which of the 28 cycles the time zero falls on is random too; the delay with which the phase reset command reaches the generator therefore takes one of 28 values, which differ by up to 4.8 carrier periods at 2.87 GHz | The phase-alignment module in the firmware: the program gives it a pulse at the start, and it restarts the processor time at a fixed position in the common period |
| When the processor is stopped and started again, with a probability of about one third all channels shift together by 10, 11 or 21 processor cycles | Reset the processor before starting |

(phase-shift)=
## Step 1: calibrate the alignment shift

After the alignment, the program waits another `shift` processor cycles (0–27), which decides at which position in the common period the sequence lands. About half of the 28 positions are usable: at the other positions, the clock-domain crossing from the processor to the generator lands right on a clock edge, and that channel jumps back and forth between two states.

Which positions are usable is determined by this particular load of the firmware, so **you must calibrate again after every restart of qick-server**. After a restart, wait a few minutes before you calibrate: right after a restart, the phases between the clocks are still drifting.

**Wiring**: RF loopback cable (RF out 0 through a 15 dB attenuator to RF in 0).

```python
from align_scan import scan_shifts, choose_shift      # helpers/align_scan.py

rows = scan_shifts(soc, soccfg)        # about 10 s
shift, info = choose_shift(rows)
print(shift, info["clean"])
```

- `scan_shifts` measures each of the 28 shifts once: at each shift it restarts a probe program 40 times and checks whether the phase read back falls in only one state.
- `choose_shift` picks, among the shifts with only one state, the one farthest from the unusable positions.
- The scan stops the running program and changes the attenuator settings of gen 4 and readout 0 (it does not change them back); when it ends, all generators stop their output. Before you start, make sure nobody else is using the instrument.

**Expected result**: about half of the 28 shifts are usable (`info["clean"]`), and `shift` is an integer from 0 to 27. Write it down; you use it as the preamble parameter when you write programs.

After the calibration, load your own program a few times and confirm that the phase read back does not change.

The scan uses gen 4. The unusable positions of the other generators on the same daughter card may differ by one or two shifts; the shift that `choose_shift` picks leaves a margin. To confirm for another generator, connect the loopback cable to its output port and scan again with `scan_shifts(soc, soccfg, gen=5)`.

:::{admonition} The delay of RF out relative to DC out varies with the shift
:class: note

For pulses scheduled at the same time, the RF out pulse arrives about 22 ns before the DC out pulse. The exact value varies with the alignment shift, by at most one RF clock period (1.67 ns). When you need nanosecond-level alignment, look at both outputs at once with an oscilloscope after the calibration, measure the delay, and issue the microwave commands that much later in the program.
:::

(phase-preamble)=
## Step 2: add the preamble at the start of the program

```{literalinclude} ../examples_en/align.py
:language: python
:caption: examples_en/align.py
```

Copy the `align()` function into your program and call it after all declarations and before the timeline.

| Parameter | Description |
|---|---|
| `gens` | The generators whose phase is to be repeatable. List every generator that must keep a phase relationship with the others; their reset pulses all use the single frequency `freq_mhz` |
| `freq_mhz` | Carrier frequency |
| `shift` | The alignment shift obtained from the calibration in step 1 |
| `readouts` | The readouts to reset together, written as `[(readout channel, name of the readout configuration), ...]`. These readout configurations must be defined with `phrst=1`. Not needed when you do not read back the phase |

The preamble does four things. Do not change them when you rewrite it:

- After requesting the alignment, use `wait` (the processor really stops); you cannot use `delay`.
- The phase reset uses a **zero-amplitude** pulse with `phrst=1`, and all generators are reset at the same moment. No later pulse carries `phrst`: a pulse with `phrst` is not output with the set phase.
- The oscillator of a readout channel must be reset as well: at the same moment, call `send_readoutconfig` with a readout configuration that has `phrst=1`. List it in the `readouts` parameter and `align()` sends it for you.
- Reset only once, at the start of the program. Resetting a generator again in the middle of the sequence destroys its coherence with the readout channel.

(phase-start)=
## Step 3: reset the processor before starting

```python
prog.config_all(soc)
soc.tproc.reset()            # before every start
soc.start_tproc()
```

`prog.acquire()`, `acquire_decimated()` and `run_rounds()` start the processor themselves and already include the reset; you do not need to call it separately.

(phase-results)=
## Results

At 2.87 GHz, the phase spread (rms) across several loads:

| Measurement | Without the preamble | With the preamble |
|---|---|---|
| Loopback (read back on RF in 0) | 74° | 0.15° |
| Oscilloscope | 93° | 0.76° |

When you first play one frequency and then switch to another, the phase is repeatable in the same way.

(phase-cross)=
## Phase between the two daughter cards

RF Out (gen 4–7) and DC Out (gen 12–15) are not in the same clock group. When both are listed in `gens` of the preamble, the phase between them is fixed as well: with a 100 MHz carrier from each side, the spread is 0.02° within one run and 0.01° across several loads.

(phase-limits)=
## Limitations

| Limitation | Description |
|---|---|
| The phase relationship changes after you restart qick-server <span class="st no">Not available</span> | A restart reloads the firmware, and the phase relationship between the clocks changes with it. Phases before and after a restart cannot be compared, and the calibration must be redone |
| The pulse start is quantized to the RF clock edge and can be off by up to one RF clock period (1.67 ns) | Phase alignment does not remove it; see [quantization of the pulse start](#clocks-common) |
