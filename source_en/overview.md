# Overview

<p class="lead">A pulse generation and acquisition instrument that you program in Python: one processor schedules microwave pulses, DC gating, digital synchronization and signal readout, and the commands of all channels are placed on one time axis.</p>

(overview-parts)=
## Parts

<figure class="blockfig">
<svg viewBox="0 0 820 324" role="img" aria-label="The PC calls qick-server in the chassis over Ethernet; the timing processor sends timestamped commands to the generators, digital outputs and readout channels; readout data returns to the PC through qick-server." xmlns="http://www.w3.org/2000/svg" font-size="13" fill="none" stroke="currentColor">
<defs><marker id="ov-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor" stroke="none"/></marker></defs>
<rect x="188" y="8" width="512" height="308" rx="4" stroke-dasharray="5 4"/>
<rect x="8" y="118" width="130" height="80" rx="3"/>
<rect x="200" y="118" width="120" height="80" rx="3"/>
<rect x="340" y="118" width="125" height="80" rx="3" stroke="#2980b9" stroke-width="2"/>
<rect x="530" y="30" width="150" height="40" rx="3"/>
<rect x="530" y="84" width="150" height="40" rx="3"/>
<rect x="530" y="138" width="150" height="40" rx="3"/>
<rect x="530" y="192" width="150" height="100" rx="3"/>
<line x1="530" y1="242" x2="680" y2="242"/>
<line x1="138" y1="158" x2="200" y2="158" marker-start="url(#ov-arrow)" marker-end="url(#ov-arrow)"/>
<line x1="320" y1="158" x2="340" y2="158" marker-end="url(#ov-arrow)"/>
<line x1="465" y1="158" x2="530" y2="158" marker-end="url(#ov-arrow)"/>
<line x1="500" y1="50" x2="500" y2="217"/>
<line x1="500" y1="50" x2="530" y2="50" marker-end="url(#ov-arrow)"/>
<line x1="500" y1="104" x2="530" y2="104" marker-end="url(#ov-arrow)"/>
<line x1="500" y1="217" x2="530" y2="217" marker-end="url(#ov-arrow)"/>
<path d="M605 292V306H260V198" stroke-dasharray="4 3" marker-end="url(#ov-arrow)"/>
<line x1="680" y1="50" x2="730" y2="50" marker-end="url(#ov-arrow)"/>
<line x1="680" y1="104" x2="730" y2="104" marker-end="url(#ov-arrow)"/>
<line x1="680" y1="158" x2="730" y2="158" marker-end="url(#ov-arrow)"/>
<line x1="730" y1="217" x2="680" y2="217" marker-end="url(#ov-arrow)"/>
<line x1="730" y1="267" x2="680" y2="267" marker-end="url(#ov-arrow)"/>
<g stroke="none" fill="currentColor" text-anchor="middle">
<text x="200" y="27" text-anchor="start">Chassis (ZCU216 + RF board)</text>
<text x="73" y="154">PC</text><text x="73" y="172" font-size="11">Python + QICK library</text>
<text x="169" y="150" font-size="11">Ethernet</text>
<text x="260" y="154">qick-server</text><text x="260" y="172" font-size="11">service on the board</text>
<text x="402" y="154">Timing processor</text><text x="402" y="172" font-size="11">tProc, 2.3 ns time grid</text>
<text x="482" y="151" font-size="11">cmds</text>
<text x="605" y="55">RF generators 4–7</text>
<text x="605" y="109">DC generators 12–15</text>
<text x="605" y="163">Digital outputs 0–3</text>
<text x="605" y="222">Readouts 0, 2–9</text>
<text x="605" y="272">Readout 10, time tagger</text>
<text x="420" y="301" font-size="11">data</text>
<text x="736" y="54" text-anchor="start">RF out 0–3</text>
<text x="736" y="108" text-anchor="start">DC out 0–3</text>
<text x="736" y="162" text-anchor="start">SPARE 0–3</text>
<text x="736" y="221" text-anchor="start">RF in 0–1</text>
<text x="736" y="271" text-anchor="start">DC in 0–1</text>
</g>
</svg>
<figcaption>The Python program on the PC describes the pulse sequence and passes it over Ethernet to qick-server on the board. The timing processor sends commands to the generators, digital outputs and readout channels according to the schedule; the readout results are stored in buffers on the board, and qick-server then transfers them back to the PC (dashed line).</figcaption>
</figure>

- **PC side**: the Python program you write and the QICK library. The program is compiled on the PC; with the instrument configuration `soccfg`, compiling does not need a connection to the instrument.
- **qick-server**: the service program that runs on the board. Through it the PC loads programs, starts them, reads data and sets the RF board.
- **Timing processor (tProc)**: executes the program in order and sends timestamped commands to the channels. It has loops and conditional jumps, so long sequences and parameter sweeps can run on the board.
- **Generators and readout channels**: turn commands into DAC output, or acquire the ADC signal within the specified time window.
- **RF board**: the analog front end of each port, including attenuators, filters and amplifiers. The program controls these components.

(overview-features)=
## Functions and main specifications

### Outputs

| Function | Port | Main specifications |
|---|---|---|
| [RF pulses](#generators) | RF out 0–3 | 9.58 GS/s direct synthesis; frequency, phase and amplitude set independently for each pulse; shortest pulse 5 ns; usable output from 100 MHz to 4 GHz |
| [DC and low-frequency output](#generators-int4) | DC out 0–3 | DC level or a carrier below 860 MHz; shortest pulse 7 ns; full amplitude about 0.25 V (50 Ω) |
| [Arbitrary envelopes](#generators-envelopes) | Both output types | Gaussian, raised cosine, triangle, DRAG, flat-top, custom |
| [Digital outputs](#tproc-pins) | SPARE 0–3 | 1.8 V, time resolution 2.3 ns |
| [Repeatable phase after loading a program](#phase) | RF out, DC out | With phase alignment, the rms phase spread between program loads is less than 1° (2.87 GHz) |

### Acquisition

| Function | Port | Main specifications |
|---|---|---|
| [Integrated IQ readout](#readouts-accumulated) | RF in 0 | One I value and one Q value per window; the program sets the window position and length |
| [IQ time trace](#readouts-decimated) | RF in 0, DC in 0 | 307.2 MS/s, up to 13.3 µs at a time |
| [Edge counting](#counting) | DC in 0 | Number of pulses in each window, for photon counting; resolves pulses 7 ns apart |
| [Continuous readout](#stream) | RF in 0, DC in 0 | Windows one after another (a 13 ns gap between adjacent windows), data retrieved while the program runs; in long runs, up to 200,000 windows/s without data loss |
| [Long record](#buffers-ddr4) | RF in 0, DC in 0 | Continuous record at 307.2 MS/s, up to 3.5 s |
| [Full-speed record](#buffers-mr) | RF in 0, DC in 0 | 2457.6 MS/s, 3.33 µs |

### Program control

| Function | Main specifications |
|---|---|
| [Loops](#tproc-loops) | Program memory of 4096 words; a repeated unit written as a loop is stored only once |
| [On-board parameter sweeps](#tproc-sweeps) | Frequency, phase, amplitude, length, time; can be multidimensional |
| [Jumps on readout results](#tproc-feedback) | The result of readout 0 can be read while the program runs and used for conditional jumps |
| [RF board settings](#rfboard) | Two attenuator stages on outputs and one on inputs, each 0–31.75 dB; tunable filters; DC In gain −6 to +26 dB |

For the complete values, see [Specifications](#specs).

(overview-status)=
## Functions that are experimental or not available

The text uses two status marks:

| Mark | Meaning | Includes |
|---|---|---|
| <span class="st lib">Experimental</span> | The API can be used, but the results have not been checked against signals. Before real use, verify it with your own wiring and parameters | [8-channel filter-bank (PFB) readout](#readouts-pfb) (RF in 1), [time tagger](#counting-tagger) (DC in 1), [start on an external trigger](#tproc-external), [bias voltage outputs](#rfboard-bias), [external reference clock](#clocks-ref), [register and data-memory instructions](#tproc-registers), [filter](#rfboard-filter) settings other than bypass |
| <span class="st no">Not available</span> | This firmware version does not have the module, or the hardware configuration covered by this manual does not have the corresponding daughter card installed | 8-channel multiplexed generator, gen 0–3 and gen 8–11, readout 1, weighted integration, constant IQ output, phase retention across firmware reloads |

(overview-limits)=
## Three things to know before use

- **The carrier phase is different every time the same program is loaded.** To make the phase repeatable between program loads, first calibrate the alignment shift and add the preamble at the start of the program; see [Phase repeatability](#phase).
- **Retrieve shot-by-shot data with the functions this manual provides.** When `acquire` retrieves data, about one value in 800 is replaced by a neighboring value. The multi-shot average of a single window is almost unaffected; shot-by-shot analysis and the subtraction of two windows give wrong results; see [Get the data of every shot](#acquire-raw).
- **This manual has no data for the maximum input level of RF In and DC In.** Before you connect a detector or an amplifier, consult the hardware documentation of the RF board, and start with high attenuation; see [Chassis and ports](#hardware-cards).

(overview-start)=
## Where to start

| What you want to do | Read this |
|---|---|
| Use the instrument for the first time | [Installation and connection](#install), [Quick start](#quickstart), [Software overview](#software) |
| Decide which port a signal connects to | [Chassis and ports](#ports) |
| Write a pulse sequence | [Signal generators](#generators), [Timing processor](#tproc), tutorial [Pulse sequences](#tutorial_sequence) |
| Read the transmission or reflection of a microwave cavity | Tutorial [Cavity readout](#tutorial_cavity) |
| Count photons | Tutorial [Photon counting](#tutorial_counting), [Counting and time tagging](#counting) |
| Monitor a count rate or IQ continuously | [Continuous readout](#stream) |
| Get the same phase after every load | [Phase repeatability](#phase) |
| The results are wrong | [Troubleshooting](#troubleshooting) |
