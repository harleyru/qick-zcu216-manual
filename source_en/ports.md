# Chassis and ports

The chassis houses a ZCU216 evaluation board and an RF board with 4 DAC daughter card slots and 4 ADC daughter card slots, and each daughter card carries its own analog front end. Four daughter cards are installed in the configuration this manual covers. The channel map shows where each one sits.

(hardware-map)=
## Channel map

In your code, you reference channels by **generator number** (gen) and **readout number** (readout), not by the port labels on the panel. The diagram shows how they map.

<div class="slotrow-title">DAC slots (outputs)</div>
<div class="slots">
  <div class="slot empty"><div class="pos">DAC slot 0</div><div class="card">empty</div><div>gen 0–3 are in the firmware, but there is no daughter card</div></div>
  <div class="slot"><div class="pos">DAC slot 1</div><div class="card">RF Out</div>
    <div class="port"><span>RF out 0</span><span>gen 4</span></div>
    <div class="port"><span>RF out 1</span><span>gen 5</span></div>
    <div class="port"><span>RF out 2</span><span>gen 6</span></div>
    <div class="port"><span>RF out 3</span><span>gen 7</span></div></div>
  <div class="slot empty"><div class="pos">DAC slot 2</div><div class="card">empty</div><div>gen 8–11 are in the firmware, but there is no daughter card</div></div>
  <div class="slot"><div class="pos">DAC slot 3</div><div class="card">DC Out</div>
    <div class="port"><span>DC out 0</span><span>gen 12</span></div>
    <div class="port"><span>DC out 1</span><span>gen 13</span></div>
    <div class="port"><span>DC out 2</span><span>gen 14</span></div>
    <div class="port"><span>DC out 3</span><span>gen 15</span></div></div>
</div>

<div class="slotrow-title">ADC slots (inputs)</div>
<div class="slots">
  <div class="slot"><div class="pos">ADC slot 0</div><div class="card">DC In</div>
    <div class="port"><span>DC in 0</span><span>readout 10</span></div>
    <div class="port"><span>DC in 1</span><span>time tagger</span></div></div>
  <div class="slot empty"><div class="pos">ADC slot 1</div><div class="card">empty</div><div>no daughter card</div></div>
  <div class="slot"><div class="pos">ADC slot 2</div><div class="card">RF In</div>
    <div class="port"><span>RF in 0</span><span>readout 0</span></div>
    <div class="port"><span>RF in 1</span><span>readout 2–9</span></div></div>
  <div class="slot empty"><div class="pos">ADC slot 3</div><div class="card">empty</div><div>readout 1 is connected here, no daughter card</div></div>
</div>

:::{admonition} readout 1 cannot be used
:class: warning

Although readout 1 exists in the firmware, its ADC port has no daughter card installed. Using it produces the error "not connected to an RF signal chain".
:::

(hardware-cards)=
## The four daughter cards

| Daughter card | Channels | Front end | Programmable settings |
|---|---|---|---|
| RF Out | 4 | Two digitally controlled attenuator stages + one tunable filter per channel | Attenuation 0–31.75 dB × 2, filter type and frequency |
| DC Out | 4 | DC-coupled amplifier | Path switch only |
| RF In | 2 | One digitally controlled attenuator stage + one tunable filter per channel | Attenuation 0–31.75 dB, filter |
| DC In | 2 | Variable-gain amplifier | Gain −6 to +26 dB |

See [RF board control](#rfboard) to configure these settings.

:::{admonition} Check the level before you connect a signal source
:class: danger

This manual has no data on the maximum allowed input level of RF In and DC In. Before you connect a detector, an amplifier or another signal source:

- Check the hardware documentation of the RF board first.
- Start with high attenuation. Set the RF In input attenuation to 31.75 dB, set the DC In gain to −6 dB, and place an external attenuator in series.
- Once the source is connected, watch the readings and adjust gradually by lowering the RF In attenuation and raising the DC In gain step by step. A reading below full scale does not prove that the input level is safe, and neither does `acquire` not raising `ADCInterruptError`.

In the examples in this manual, the reading on RF in 0 is about 1210 ADC units and the pulse on DC in 0 is about 0.19 V. See [Specifications](#specs-readout) for those input conditions.
:::

(hardware-channels)=
## Channel specifications

| Channel | Type | Sampling rate | Internal clock or rate after decimation | Memory depth | Carrier or readout frequency |
|---|---|---|---|---|---|
| gen 4–7 (RF Out) | `axis_signal_gen_v6` | 9584.64 MS/s | 599.04 MHz | 16384 points (1.709 µs) | 32-bit DDS, 2.2 Hz step, no digital mixer. See [Specifications](#specs-rf) for usable output frequencies |
| gen 12–15 (DC Out) | `axis_sg_int4_v2` | 6881.28 MS/s | 430.08 MHz | 8192 points (19.05 µs) | DDS ±860.16 MHz, plus a digital mixer |
| readout 0 (RF in 0) | `axis_dyn_readout_v1` | ADC 2457.6 MS/s | 307.2 MS/s after decimation | 8192 accumulated values, 4096 trace points (13.33 µs) | Set by processor instructions |
| readout 2–9 (RF in 1) | `axis_pfb_readout_v4` | ADC 2457.6 MS/s | 38.4 MS/s per channel | 8192 accumulated values, 1024 trace points (26.67 µs) | Set from the PC |
| readout 10 (DC in 0) | `axis_dyn_readout_v1` | ADC 2457.6 MS/s | 307.2 MS/s after decimation | 8192 accumulated values, 4096 trace points | Set by processor instructions, 0 for DC |
| Time tagger (DC in 1) | `qick_time_tagger` | ADC 2457.6 MS/s | 307.2 MHz | 4096 time tags | — |

(hardware-pins)=
## Digital pins

| Pin | Use | In a program |
|---|---|---|
| SPARE0–SPARE3 (1.8 V) | General-purpose digital output | `pins` takes the numbers 0–3, for example `trigger(pins=[0])` |
| SPARE4 (1.8 V) | Still an output, but also drives the phase-alignment module | Reserved for [phase alignment](#phase) |
| SPARE5 (1.8 V) | External start input | `start_src="external"` (see [External start](#tproc-external)) |

All digital pins use 1.8 V logic. Before driving an external input from SPARE0–SPARE4, check that the receiving device recognizes a 1.8 V high level. Before feeding an external signal into SPARE5, verify that its level stays within the input's allowed range. Use a level shifter if the levels do not match.

(hardware-bench)=
## Wiring used in the examples

The examples and tutorials in this manual use the bench connections listed below, and each example notes at its start which ones it needs. You also use the RF loopback cable for the [alignment shift calibration](#phase-shift). Before wiring up a real device such as a microwave input, a laser modulation input, or a counter, verify its load, allowable signal levels, and logic levels.

| Port | Connects to | Use |
|---|---|---|
| RF out 0 (gen 4) | RF in 0 (readout 0) through 45 dB of attenuation | RF loopback |
| RF out 1 (gen 5) | Oscilloscope CH1, or the experiment's microwave input | Microwave output |
| DC out 0 (gen 12) | DC in 0 (readout 10) | DC loopback |
| DC out 1 (gen 13) | Oscilloscope CH2, or the laser modulation input | Gate signal |
| SPARE0 | Sync input of an external counter | Sync |

In loopback, set the output attenuation to 30 + 10 dB, the input attenuation to 31.75 dB, and the RF In filter to band-pass (`fc=3.05`, `bw=0.7`). You then read about 1210 ADC units, roughly a quarter of full scale (about 4840 ADC units). Do not lower the input attenuation. The receive chain has high gain, and when the input attenuation is below 31.75 dB the reading is not proportional to the signal (see [Troubleshooting](#trouble-rfin)).

With this wiring, the round-trip delay from sending a signal until it returns to the readout channel is 0.441 µs for RF and 0.452 µs for DC. Delay the start of the readout window by that amount as shown in [Trigger](#readouts-trigger). Re-measure the delay whenever you change a cable or connect a device, following [Find the loop latency](#tutorial-cavity-latency).
