# Programming interface

This part describes, by function, how to use the QICK library on this firmware version: signal generation, readout, the timing processor (tProc), acquisition, counting and buffers, and at the end the API quick reference tables.

The example files of each chapter all assume that `soc` and `soccfg` already exist (see [Connect](#install-connect)). After a file runs, `prog` is the program of that example. The examples only construct the program; the text after each example explains how to play the sequence or acquire data. The gains and attenuations in the examples are set for the [wiring used by the examples](#hardware-bench). Check the levels before you connect other devices.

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
