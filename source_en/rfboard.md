# RF board control

Use the `soc.rfb_*` methods to set the analog front end (attenuators, filters, amplifiers) on each daughter card. Reloading a program does not change these settings. The table below lists the state after you restart qick-server. Because qick-server does not initialize the filters, set them yourself after a restart.

Initial state after a restart:

| Front end | Initial state |
|---|---|
| RF Out attenuators | Both stages at 31.75 dB. A channel's power supply turns on the first time you call `rfb_set_gen_rf` on it |
| RF In attenuator | 31.75 dB. A channel's power supply turns on the first time you call `rfb_set_ro_rf` on it |
| DC In amplifier | Off, and turns on the first time you call `rfb_set_ro_dc` |
| Filters | Not set by qick-server. Set them explicitly once when you need a defined state |
| Bias voltages | 8 channels on, 0 V |

At the start of every experiment, explicitly set every channel you use. Do not rely on the state left from the previous run.

(rfboard-out-att)=
## Output attenuators

```python
att1, att2 = soc.rfb_set_gen_rf(5, 20.0, 10.0)    # gen 5: first stage 20 dB, second stage 10 dB
```

- Two stages, 0–31.75 dB each in 0.25 dB steps. Any value outside that range raises an error.
- Returns the values actually set.
- Also turns on the 5 V supply for that channel.

:::{admonition} Check the return values
:class: warning

The attenuators set the power delivered to the experiment. Attenuation values are quantized in 0.25 dB steps. After setting them, check that both returned values equal the values you set. If they do not, do not play pulses.
:::

(rfboard-in-att)=
## Input attenuator

```python
soc.rfb_set_ro_rf(0, 31.75)            # input attenuation of readout 0: 31.75 dB
```

One stage, 0–31.75 dB in 0.25 dB steps.

The receive chain has high gain. When the input attenuation is below 31.75 dB, the reading is not proportional to the signal (see [Troubleshooting](#trouble-rfin)). Usually you leave the input attenuation at 31.75 dB and set the level with the output attenuators and external attenuators.

The RFSoC chip also has an internal ADC step attenuator <span class="st lib">Experimental</span>:

```python
soc.rfb_set_rfadc_attenuator(4, 10)    # ADC port 4 (RF in 0), 0–27 dB, step 1 dB
```

(rfboard-dc)=
## DC paths

```python
soc.rfb_set_gen_dc(13)                 # turn on the DC output path of gen 13
gain = soc.rfb_set_ro_dc(10, 0.0)      # input gain of readout 10, −6 to +26 dB, step 1 dB
```

- DC Out has only a path switch and no adjustable parameters.
- The DC In variable-gain amplifier is off after qick-server restarts, and turns on only the first time you call `rfb_set_ro_dc`.
- The actual gain at settings other than 0 dB has not been verified.

(rfboard-filter)=
## Filters

Every RF Out and RF In channel has a tunable filter. Set it to bypass when you do not need filtering.

The band-pass and high-pass settings of RF In have been used on RF in 0. For a 2870 MHz signal, a 2.70–3.40 GHz band-pass lowers the reading by 6.6 dB and the noise by 10.5 dB, and the amplitude fluctuation from external interference drops from 2 %–3 % to about 0.1 %. The full shape of the passband has not been measured. RF Out settings other than bypass are <span class="st lib">Experimental</span>. You can write them, but they have not been checked against a signal.

```python
soc.rfb_set_gen_filter(5, fc=2.87, bw=1.0, ftype="bandpass")   # frequencies in GHz
soc.rfb_set_ro_filter(0, fc=3.05, bw=0.7, ftype="bandpass")    # RF in 0, 2.70-3.40 GHz band-pass
soc.rfb_set_ro_filter(0, fc=0, ftype="bypass")                 # bypass
```

| `ftype` | Meaning | Parameters used |
|---|---|---|
| `"bypass"` | Bypass | None |
| `"lowpass"` | Low-pass | `fc` |
| `"highpass"` | High-pass | `fc` |
| `"bandpass"` | Band-pass (high-pass at `fc − bw/2`, low-pass at `fc + bw/2`) | `fc`, `bw` |

The cutoff frequency must fall within one of the filter chip's bands, or the call raises an error:

| Type | Available bands (GHz) |
|---|---|
| Low-pass | 2.05–3.85, 3.35–7.25, 7.00–13.00, 12.55–18.85 |
| High-pass | 1.75–3.55, 3.40–7.25, 6.60–12.60, 12.50–19.90 |

Each band has 16 settings. Near 2.87 GHz, you can set a low-pass filter (such as 3.2 GHz) or a high-pass filter (such as 2.0 GHz), but both edges of a band-pass filter must fall within their respective bands.

(rfboard-bias)=
## Bias voltages

<span class="st lib">Experimental</span>

The main board has 8 bias voltage outputs (20 bits, ±10 V, about 19 µV per step).

Before setting a bias voltage, make sure the load on that channel allows it:

```python
v = soc.rfb_set_bias(0, 1.5)           # set channel 0 to 1.5 V, returns the actual value
soc.rfb_get_bias(0)                    # read back the voltage of channel 0
```

`soc.rfb_disable_bias()` turns off all 8 channels together, and `soc.rfb_enable_bias()` turns them on together. Because both methods affect all 8 channels, do not call them when other channels have loads connected.

When qick-server starts, it turns on all 8 channels and sets them to 0 V. This manual does not give the noise or the load capability of the bias outputs.

(rfboard-by-port)=
## Setting by hardware port number

<span class="st lib">Experimental</span>

The methods above address channels by generator or readout number. A second set of methods addresses channels by the RF board's hardware port number. The hardware port number is neither the panel label nor the generator or readout number. For example, RF in 0 on the panel is ADC port 4. `print(soccfg)` lists the port for every generator and readout channel. The methods that take channel numbers are usually enough.

| By channel number | By hardware port number | Port number range |
|---|---|---|
| `rfb_set_gen_rf(gen_ch, att1, att2)` | `rfb_set_dac_rf(dac_port, att1, att2)` | DAC ports 0–15 |
| `rfb_set_gen_dc(gen_ch)` | `rfb_set_dac_dc(dac_port)` | DAC ports 0–15 |
| `rfb_set_gen_filter(gen_ch, ...)` | `rfb_set_dac_filter(dac_port, ...)` | DAC ports 0–15 |
| `rfb_set_ro_rf(ro_ch, att)` | `rfb_set_adc_rf(adc_port, att)` | ADC ports 0–7 |
| `rfb_set_ro_dc(ro_ch, gain)` | `rfb_set_adc_dc(adc_port, gain)` | ADC ports 0–7 |
| `rfb_set_ro_filter(ro_ch, ...)` | `rfb_set_adc_filter(adc_port, ...)` | ADC ports 0–7 |

Calling these methods on a channel with no corresponding daughter card, or with the wrong type of daughter card, raises an error.

(rfboard-interrupts)=
## ADC overload check

Before each round of acquisition starts, the library checks whether the ADC has reported any interrupts, such as an overload. If it has, `acquire` raises `ADCInterruptError`. This usually means the input signal is too large. Once you confirm that, first increase the input attenuation or lower the DC In gain.
