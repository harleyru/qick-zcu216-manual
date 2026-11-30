# Programming interface

These chapters explain, function by function, how to use the QICK library on this firmware version. They cover signal generation, readout, the timing processor (tProc), acquisition, counting, and buffers, followed by the API quick reference tables.

The example files in each chapter assume `soc` and `soccfg` already exist (see [Connect](#install-connect)). Once a file runs, `prog` holds that example's program. Each example only builds the program, and the text after it explains how to play the sequence or acquire data. The gains and attenuations are set for the [wiring used by the examples](#hardware-bench). Check the levels before you connect other devices.

```{toctree}
:maxdepth: 2

generators
readouts
tproc
acquire
counting
buffers
reference
```
