# Phase repeatability

Without special measures, loading the same program twice gives a random carrier phase. Follow these three steps to get the same phase after every load.

You need phase repeatability when:

- You average or compare results coherently across loads, for example when comparing phases in a point-by-point scan.
- You use `rounds` to average IQ traces over several rounds.
- You need the microwave pulses at a fixed phase relative to another signal, such as another generator or an external reference.

If you only compare the phases of shots from one generator within a single run, you do not need this setup because those shots are already coherent.

(phase-steps)=
## Procedure

| Step | When | What to do |
|---|---|---|
| 1 | After every restart of qick-server | [Calibrate the alignment shift](#phase-shift) |
| 2 | When you write the program | Add the [phase-alignment preamble](#phase-preamble) at the start of the program |
| 3 | At every start | [Reset the processor](#phase-start) before starting |

(phase-why)=
## How it works

Three effects make the phase random across loads, and each has a matching fix:

| Cause | Measure |
|---|---|
| A generator's oscillator keeps running between programs, so it starts each new program at an arbitrary phase | Reset the phase once at the start of the program |
| The clocks of the processor and the RF generators align only once every 65.1 ns (28 processor cycles). Because the PC starts the processor at a random moment, time zero lands on any one of those 28 cycles. The phase reset command therefore reaches the generator after one of 28 possible delays, differing by up to 4.8 carrier periods at 2.87 GHz | Use the phase-alignment module in the firmware. Your program sends it a pulse at the start, and it restarts processor time at a fixed position in the common period |
| Stopping and starting the processor again shifts all channels together by 10, 11 or 21 processor cycles with a probability of about one third | Reset the processor before starting |

(phase-shift)=
## Step 1: calibrate the alignment shift

After alignment, the program waits another `shift` processor cycles (0–27), which sets where the sequence lands in the common period. About half of the 28 positions are usable. At the other positions, the clock-domain crossing from the processor to the generator hits a clock edge, and that channel jumps back and forth between two states.

Each firmware load has its own set of usable positions, so **you must calibrate again after every restart of qick-server**. Wait a few minutes after a restart before calibrating, because the phases between the clocks are still drifting.

**Wiring**: RF loopback cable (RF out 0 through 45 dB of attenuation to RF in 0).

```python
from align_scan import scan_shifts, choose_shift      # helpers/align_scan.py

rows = scan_shifts(soc, soccfg)        # about 10 s
shift, info = choose_shift(rows)
print(shift, info["clean"])
```

- `scan_shifts` tests each of the 28 shifts by restarting a probe program 40 times at every shift and checking whether the read-back phase stays in a single state.
- `choose_shift` picks the single-state shift farthest from the unusable positions.
- The scan stops the running program and changes the attenuator settings of gen 4 and readout 0 without changing them back. When it ends, all generators stop outputting. Make sure nobody else is using the instrument before you start.

**Expected result**: about half of the 28 shifts are usable (`info["clean"]`), and `shift` is an integer from 0 to 27. Write it down so you can use it as the preamble parameter in your programs.

After calibrating, load your own program a few times and confirm that the read-back phase does not change.

The scan uses gen 4. Other generators on the same daughter card can have unusable positions shifted by one or two steps, and `choose_shift` picks a shift that leaves a margin. To check another generator, connect the loopback cable to its output port and scan again with `scan_shifts(soc, soccfg, gen=5)`.

:::{admonition} The delay of RF out relative to DC out varies with the shift
:class: note

For pulses scheduled at the same time, the RF out pulse arrives about 22 ns before the DC out pulse. The exact value varies with the alignment shift by at most one RF clock period (1.67 ns). When you need nanosecond-level alignment, look at both outputs at once with an oscilloscope after calibration, measure the delay, and issue the microwave commands that much later in the program.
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
| `gens` | Generators whose phase must be repeatable. List every generator that needs to keep a phase relationship with the others. Their reset pulses all use the single frequency `freq_mhz` |
| `freq_mhz` | Carrier frequency |
| `shift` | Alignment shift obtained from the calibration in step 1 |
| `readouts` | Readouts to reset together, written as `[(readout channel, name of the readout configuration), ...]`. Define these readout configurations with `phrst=1`. Not needed when you do not read back the phase |

If you rewrite the preamble, keep these four rules unchanged:

- Call `wait` after requesting alignment so the processor really stops. Do not use `delay`.
- Reset all generators at the same moment using a **zero-amplitude** pulse with `phrst=1`. Leave `phrst` off all later pulses, because a pulse with `phrst` is not output with the set phase.
- Reset the readout channel's oscillator at the same moment by calling `send_readoutconfig` with a `phrst=1` readout configuration. List it in `readouts` and `align()` sends it for you.
- Reset only once, at the start of the program. Resetting a generator again in the middle of the sequence breaks its coherence with the readout channel.

(phase-start)=
## Step 3: reset the processor before starting

```python
prog.config_all(soc)
soc.tproc.reset()            # before every start
soc.start_tproc()
```

`prog.acquire()`, `acquire_decimated()` and `run_rounds()` start the processor on their own and already include the reset, so you do not need to call it separately.

(phase-results)=
## Results

Measured rms phase spread at 2.87 GHz across several loads:

| Measurement | Without the preamble | With the preamble |
|---|---|---|
| Loopback (read back on RF in 0) | 74° | 0.15° |
| Oscilloscope | 93° | 0.76° |

When you first play one frequency and then switch to another, the phase is repeatable in the same way.

(phase-cross)=
## Phase between the two daughter cards

RF Out (gen 4–7) and DC Out (gen 12–15) are in different clock groups. When you list both in `gens` of the preamble, the phase between them stays fixed as well. With a 100 MHz carrier from each side, the spread is 0.02° within one run and 0.01° across several loads.

(phase-limits)=
## Limitations

| Limitation | Description |
|---|---|
| The phase relationship changes after you restart qick-server <span class="st no">Not available</span> | Restarting reloads the firmware and changes the phase relationship between the clocks. You cannot compare phases before and after a restart, and you must redo the calibration |
| The pulse start is quantized to the RF clock edge and can be off by up to one RF clock period (1.67 ns) | Phase alignment does not remove it. See [quantization of the pulse start](#clocks-common) |
