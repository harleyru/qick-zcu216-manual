# RF board control

The `soc.rfb_*` methods set the analog front end of each daughter card (attenuators, filters, amplifiers). Loading a program again does not change these settings. The table below shows the state after you restart qick-server. qick-server does not initialize the filters; set them yourself after a restart.

Initial state after a restart:

| Front end | Initial state |
|---|---|
| RF Out attenuators | Both stages at 31.75 dB; each channel's supply turns on the first time `rfb_set_gen_rf` is called for that channel |
| RF In attenuator | 31.75 dB; the power supply of a channel turns on at the first call to `rfb_set_ro_rf` |
| DC In amplifier | Off; turns on at the first call to `rfb_set_ro_dc` |
| Filters | Not set by qick-server. Set them explicitly once when you need a defined state |
| Bias voltages | 8 channels on, 0 V |

So at the start of every experiment, set every channel that you use explicitly. Do not rely on the state left from the last time.

(rfboard-out-att)=
## Output attenuators

```python
att1, att2 = soc.rfb_set_gen_rf(5, 20.0, 10.0)    # gen 5: first stage 20 dB, second stage 10 dB
```

- Two stages, each 0–31.75 dB, step 0.25 dB. A value outside the range raises an error.
- Returns the values actually set.
- The call also turns on the 5 V supply of this channel.

:::{admonition} Check the return values
:class: warning

The attenuators determine the power delivered to the experiment. Attenuation settings are quantized in 0.25 dB steps. After you set them, check that the two returned values equal the values you set. If they do not, do not go on to play pulses.
:::

(rfboard-in-att)=
## Input attenuator

```python
soc.rfb_set_ro_rf(0, 20.0)             # input attenuation of readout 0: 20 dB
```

One stage, 0–31.75 dB, step 0.25 dB.

There is also the ADC step attenuator inside the RFSoC chip <span class="st lib">Experimental</span>:

```python
soc.rfb_set_rfadc_attenuator(4, 10)    # ADC port 4 (RF in 0), 0–27 dB, step 1 dB
```

(rfboard-dc)=
## DC paths

```python
soc.rfb_set_gen_dc(13)                 # turn on the DC output path of gen 13
gain = soc.rfb_set_ro_dc(10, 0.0)      # input gain of readout 10, −6 to +26 dB, step 1 dB
```

- The DC Out signal path can be enabled or disabled, but has no adjustable parameters.
- The variable-gain amplifier of DC In is off after qick-server restarts. It turns on only at the first call to `rfb_set_ro_dc`.
- The actual gain of the gain settings other than 0 dB has not been checked.

(rfboard-filter)=
## Filters

Every channel of RF Out and RF In has a tunable filter. Set it to bypass when you do not need filtering.

<span class="st lib">Experimental</span> Settings other than bypass can be written, but the passband has not been measured.

```python
soc.rfb_set_gen_filter(5, fc=2.87, bw=1.0, ftype="bandpass")   # frequencies in GHz
soc.rfb_set_ro_filter(0, fc=0, ftype="bypass")
```

| `ftype` | Meaning | Parameters used |
|---|---|---|
| `"bypass"` | Bypass | None |
| `"lowpass"` | Low-pass | `fc` |
| `"highpass"` | High-pass | `fc` |
| `"bandpass"` | Band-pass: high-pass at `fc − bw/2`, low-pass at `fc + bw/2` | `fc`, `bw` |

The cutoff frequency must fall within one of the bands of the filter chip. Otherwise an error is raised:

| Type | Available bands (GHz) |
|---|---|
| Low-pass | 2.05–3.85, 3.35–7.25, 7.00–13.00, 12.55–18.85 |
| High-pass | 1.75–3.55, 3.40–7.25, 6.60–12.60, 12.50–19.90 |

Each band has 16 settings. So near 2.87 GHz you can set a low-pass (for example 3.2 GHz) or a high-pass (for example 2.0 GHz), but both edges of a band-pass must fall within their respective bands.

(rfboard-bias)=
## Bias voltages

<span class="st lib">Experimental</span>

The main board has 8 bias voltage outputs: 20 bits, ±10 V, about 19 µV per step.

Before you set a bias voltage, make sure that the load connected to this channel allows this voltage:

```python
v = soc.rfb_set_bias(0, 1.5)           # set channel 0 to 1.5 V, returns the actual value
soc.rfb_get_bias(0)                    # read back the voltage of channel 0
```

`soc.rfb_disable_bias()` turns all 8 channels off together, and `soc.rfb_enable_bias()` turns them on together. They affect all 8 channels. Do not call them casually while other channels have loads connected.

When qick-server starts, all 8 channels are turned on and set to 0 V. This manual does not give the noise or the load capability of the bias outputs.

(rfboard-by-port)=
## Setting by hardware port number

<span class="st lib">Experimental</span>

The methods above identify channels by generator or readout number. There is another set of methods that address by the hardware port number of the RF board. The hardware port number is not the label on the panel, and not the generator or readout number: for example, RF in 0 on the panel is ADC port 4. The output of `print(soccfg)` lists the port of every generator and readout channel. The methods that use channel numbers are usually enough.

| By channel number | By hardware port number | Port number range |
|---|---|---|
| `rfb_set_gen_rf(gen_ch, att1, att2)` | `rfb_set_dac_rf(dac_port, att1, att2)` | DAC ports 0–15 |
| `rfb_set_gen_dc(gen_ch)` | `rfb_set_dac_dc(dac_port)` | DAC ports 0–15 |
| `rfb_set_gen_filter(gen_ch, ...)` | `rfb_set_dac_filter(dac_port, ...)` | DAC ports 0–15 |
| `rfb_set_ro_rf(ro_ch, att)` | `rfb_set_adc_rf(adc_port, att)` | ADC ports 0–7 |
| `rfb_set_ro_dc(ro_ch, gain)` | `rfb_set_adc_dc(adc_port, gain)` | ADC ports 0–7 |
| `rfb_set_ro_filter(ro_ch, ...)` | `rfb_set_adc_filter(adc_port, ...)` | ADC ports 0–7 |

Calling these methods on a channel that has no corresponding daughter card, or whose daughter card is of the wrong type, raises an error.

(rfboard-interrupts)=
## ADC overload check

Before each round of acquisition starts, the library checks whether the ADC has reported any interrupts, such as an overload interrupt. If it has, `acquire` raises `ADCInterruptError`. The cause is usually an input signal that is too large. After you confirm this, first increase the input attenuation or lower the DC In gain.
