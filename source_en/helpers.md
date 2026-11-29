# Appendix: helper modules

The `helpers/` directory supplied with the manual contains two modules and an instrument configuration file. The chapters describe how to use them; this appendix gives the source code. Add the `helpers` directory to the Python module search path to import the modules; see [Installation and connection](#install-pc).

| File | Contents | Where it is used |
|---|---|---|
| `readback.py` | `read_accumulated`, `AccStream` | [Get the data of every shot](#acquire-raw), [Continuous readout](#stream) |
| `align_scan.py` | `scan_shifts`, `choose_shift` | [Calibrate the alignment shift](#phase-shift) |
| `zcu216_soccfg.json` | Instrument configuration of the firmware that this manual corresponds to | [Offline compilation](#install-offline) |

(helpers-readback)=
## readback.py

```{literalinclude} ../helpers/readback.py
:language: python
:caption: helpers/readback.py
```

(helpers-align)=
## align_scan.py

```{literalinclude} ../helpers/align_scan.py
:language: python
:caption: helpers/align_scan.py
```
