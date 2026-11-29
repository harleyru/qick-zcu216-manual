# Chassis and ports

The chassis contains a ZCU216 evaluation board and an RF board. The RF board has 4 DAC daughter card slots and 4 ADC daughter card slots. Each daughter card has its own analog front end. The configuration that this manual describes has 4 daughter cards installed. The channel map below shows where they are.

(hardware-map)=
## Channel map

Programs use the **generator number** (gen) and the **readout number** (readout), not the port labels on the panel. The mapping is as follows.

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

The firmware has readout 1, but the ADC port it is connected to has no daughter card. If you use it, you get the error "not connected to an RF signal chain".
:::

(hardware-cards)=
## The four daughter cards

| Daughter card | Channels | Front end | What a program can set |
|---|---|---|---|
| RF Out | 4 | Two digitally controlled attenuator stages + one tunable filter per channel | Attenuation 0–31.75 dB × 2, filter type and frequency |
| DC Out | 4 | DC-coupled amplifier | Only the path switch |
| RF In | 2 | One digitally controlled attenuator stage + one tunable filter per channel | Attenuation 0–31.75 dB, filter |
| DC In | 2 | Variable-gain amplifier | Gain −6 to +26 dB |

For how to set them, see [RF board control](#rfboard).

:::{admonition} Check the level before you connect a signal source
:class: danger

This manual has no data on the maximum allowed input level of RF In and DC In. Before you connect a detector, an amplifier or another signal source:

- Check the hardware documentation of the RF board first.
- Start with high attenuation: set the RF In input attenuation to 31.75 dB and the DC In gain to −6 dB, and add an external attenuator in series.
- After you connect the source, adjust step by step while you watch the readings: reduce the RF In attenuation step by step, and raise the DC In gain step by step. A reading below full scale, or `acquire` not raising `ADCInterruptError`, does not prove that the input level is safe.

For the input conditions that the examples in this manual use, see [Specifications](#specs-readout): the reading on RF in 0 is about 890 ADC units, and the pulse on DC in 0 is about 0.19 V.
:::

(hardware-channels)=
## Channel specifications

| Channel | Type | Sampling rate | Internal clock or rate after decimation | Memory depth | Carrier or readout frequency |
|---|---|---|---|---|---|
| gen 4–7 (RF Out) | `axis_signal_gen_v6` | 9584.64 MS/s | 599.04 MHz | 16384 points (1.709 µs) | 32-bit DDS, 2.2 Hz step, no digital mixer. For the usable output frequencies, see [Specifications](#specs-rf) |
| gen 12–15 (DC Out) | `axis_sg_int4_v2` | 6881.28 MS/s | 430.08 MHz | 8192 points (19.05 µs) | DDS ±860.16 MHz, plus a digital mixer |
| readout 0 (RF in 0) | `axis_dyn_readout_v1` | ADC 2457.6 MS/s | 307.2 MS/s after decimation | Accumulation buffer: 8192 results; waveform buffer: 4096 samples (13.33 µs) | Set by processor instructions |
| readout 2–9 (RF in 1) | `axis_pfb_readout_v4` | ADC 2457.6 MS/s | 38.4 MS/s per channel | 8192 accumulated values, 1024 trace points (26.67 µs) | Set from the PC |
| readout 10 (DC in 0) | `axis_dyn_readout_v1` | ADC 2457.6 MS/s | 307.2 MS/s after decimation | 8192 accumulated values, 4096 trace points | Set by processor instructions, use 0 for DC |
| Time tagger (DC in 1) | `qick_time_tagger` | ADC 2457.6 MS/s | 307.2 MHz | 4096 time tags | — |

(hardware-pins)=
## Digital pins

| Pin | Use | In a program |
|---|---|---|
| SPARE0–SPARE3 (1.8 V) | General-purpose digital output | `pins` takes the numbers 0–3, for example `trigger(pins=[0])` |
| SPARE4 (1.8 V) | Still an output, but it also drives the phase-alignment module | Reserved for [phase alignment](#phase) |
| SPARE5 (1.8 V) | External start input | `start_src="external"`, see [External start](#tproc-external) |

The digital pins use 1.8 V logic. When you connect SPARE0–SPARE4 to the input of an external device, make sure that the device recognizes a 1.8 V high level. When you connect an external signal to SPARE5, first make sure that its level does not exceed the range this input allows. If the levels do not match, use a level shifter.

(hardware-bench)=
## Wiring used in the examples

The examples and tutorials in this manual use the connections below. Each example states at its start which ones it uses. The RF loopback cable is also used for the [alignment shift calibration](#phase-shift). Before you connect a real device (a microwave input, the modulation input of a laser, a counter), check the load it presents, its allowable signal levels, and its logic levels.

| Port | Connects to | Use |
|---|---|---|
| RF out 0 (gen 4) | RF in 0 (readout 0) through a 15 dB attenuator | RF loopback |
| RF out 1 (gen 5) | Oscilloscope CH1, or the microwave input of the experiment | Microwave output |
| DC out 0 (gen 12) | DC in 0 (readout 10) | DC loopback |
| DC out 1 (gen 13) | Oscilloscope CH2, or the modulation input of the laser | Gate signal |
| SPARE0 | Sync input of an external counter | Sync |

For loopback, set the output attenuation to 30 + 10 dB and the input attenuation to 20 dB. The reading is then about 890 ADC units, about one fifth of the full scale of the reading (about 4840 ADC units).

With the wiring above, the delay from the moment a signal is sent until it returns to the readout channel is 0.441 µs for RF and 0.452 µs for DC. Delay the start of the readout window by the corresponding amount; see [Trigger](#readouts-trigger). Measure the delay again after you change a cable or connect a device, see [Find the loop latency](#tutorial-cavity-latency).
