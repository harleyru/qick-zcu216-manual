# Large buffers

The ordinary decimated buffer holds only 4096 samples, which is 13.3 µs at the 307.2 MS/s sampling rate. For longer records or un-decimated data at the raw rate, use these two buffers.

| Buffer | Data | Sampling rate | Capacity | Connects to |
|---|---|---|---|---|
| DDR4 | Readout channel I/Q after decimation | 307.2 MS/s (readout 0, 10) | 1 073 741 824 samples (3.495 s) | All readouts |
| MR | Readout channel I/Q before decimation | 2457.6 MS/s | 8192 samples (3.333 µs) | readout 0, 1, 10 |

Both start from a single `trigger` instruction.

The example uses the RF loopback cable from RF out 0 through an attenuator to RF in 0. Before you run it, set the attenuation on gen 4 and readout 0 as in [Quick start](#quickstart-readout).

```{literalinclude} ../examples_en/buffers.py
:language: python
:caption: examples_en/buffers.py
```

(buffers-ddr4)=
## DDR4 buffer

```python
nt = 20
soc.arm_ddr4(ch=0, nt=nt)                       # connect readout 0 to DDR4 and prepare to record nt transfers
prog.acquire(soc, rounds=1, progress=False)     # trigger(..., ddr4=True) in the program starts the record
iq = soc.get_ddr4(nt)                           # (number of samples, 2) int16
t = prog.get_time_axis_ddr4(0, iq)              # µs
```

- One "transfer" is 128 samples. Recording `nt` transfers captures `128 × nt` samples, and the library strips the invalid samples at the start before returning the rest.
- The first trigger starts recording, and later triggers have no effect. To record again, call `arm_ddr4` again.
- You can connect only one readout channel at a time.
- Setting `nt` above the capacity raises an error unless you pass `force_overwrite=True` for circular overwrite.
- `soc.clear_ddr4()` zeroes the whole memory. It takes a few seconds and is usually not needed.

For example, `nt = 20` returns 2159 samples (7.02 µs).

(buffers-mr)=
## MR buffer

```python
soc.arm_mr(ch=0)
prog.acquire(soc, rounds=1, progress=False)     # trigger(..., mr=True)
iq = soc.get_mr()                               # (8192, 2) int16
t = prog.get_time_axis_mr(0, iq)                # µs, 0.407 ns per sample
```

The MR buffer records the readout channel signal **after downconversion and before decimation**. The carrier under test therefore appears at zero frequency, as the DC component of I and Q, rather than at its original frequency. The buffer's 0.407 ns sampling interval lets you resolve features shorter than 3.26 ns, such as pulse edges.

If the record contains a fixed spectral line unrelated to the input signal, the receive chain may be self-oscillating, or there may be external interference. See [Troubleshooting](#trouble-rfin).

(buffers-choose)=
## How to choose

| What you want to see | What to use |
|---|---|
| The average IQ within one window, repeated over many shots | `acquire` ([integrated readout](#readouts-accumulated)) |
| A trace up to 13 µs long | `acquire_decimated` ([time trace](#readouts-decimated)) |
| A longer continuous record, up to 3.5 s | DDR4 |
| Details in a record up to 3 µs long, at 0.4 ns resolution | MR |
| The number of pulses | [Edge counting](#counting-edge) |
