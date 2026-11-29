# Installation and connection

The PC needs a Python environment and the QICK library. The instrument connects over Ethernet and needs no driver.

(install-need)=
## What you need

| Item | Requirement |
|---|---|
| Network | The PC and the instrument are on the same trusted network segment, and you know the IP address of the instrument |
| Python | The examples in this manual run on 3.12 |
| NumPy | **1.26**. You cannot use NumPy 2 |
| QICK library | 0.2.422 |
| Pyro4 | The remote-call library between the PC and the instrument; installed with `qick[full]` |
| Instrument side | The QICK Pyro service (called qick-server below) runs on the board, and the loaded firmware is the one this manual covers |

:::{admonition} You must use NumPy 1.26
:class: warning

Compiling a program with NumPy 2 raises `to_int has not been called on this QickParam`. This is a limitation of the QICK library and has nothing to do with the firmware.
:::

(install-pc)=
## Install the software on the PC

Run this in the Python environment that runs the examples:

```powershell
python -m pip install "numpy==1.26.*" "qick[full]==0.2.422"
```

`qick[full]` also installs Pyro4.

The manual comes with two directories:

| Directory | Contents |
|---|---|
| `examples_en/` | The example programs in the manual (`examples/` holds the same programs with Chinese comments). Each file assumes that `soccfg` already exists and ends with `prog = ...` |
| `helpers/` | The helper modules `readback.py` (data retrieval) and `align_scan.py` (alignment shift calibration), and the instrument configuration file `zcu216_soccfg.json`. For the source code, see the [Appendix](#helpers) |

The relative paths in the manual (`examples_en/...`, `helpers/...`) all assume that the current working directory of Python is the place that holds these two directories. When you run from another directory, use the actual paths instead.

When you use the helper modules, add the `helpers` directory to the search path:

```python
import sys

sys.path.append("helpers")
```

(install-connect)=
## Connect

Connect only to a qick-server that is on a trusted control network and that the instrument administrator has confirmed: the `pickle` serialization used here is not suitable for exposure to an untrusted network.

```python
import Pyro4
from qick.pyro import make_proxy

QICK_HOST = "<IP address of the instrument>"   # replace with the address of your instrument, for example "10.0.0.5"

Pyro4.config.SERIALIZER = "pickle"
Pyro4.config.PICKLE_PROTOCOL_VERSION = 4
soc, soccfg = make_proxy(ns_host=QICK_HOST, ns_port=8888, proxy_name="myqick")
```

Port `8888` and the proxy name `myqick` are the QICK defaults. If the service on the instrument uses other values, change them here to match.

You get two objects. All the examples that follow use them:

| Object | What it is | What it is for |
|---|---|---|
| `soc` | Remote proxy of the instrument | Load and start programs, read data, set the RF board |
| `soccfg` | Local copy of the instrument configuration | Compile programs, convert units; these operations do not need a connection to the instrument |

(install-check)=
## Check the connection

```python
print(soccfg)
```

The output should begin with:

```text
QICK running on ZCU216, software version 0.2.381

Firmware configuration (built Fri Nov 27 21:43:34 2026):

	Global clocks (MHz): tProc dispatcher timing 430.080, RF reference 245.760
	...
	16 signal generator channels:
	...
	11 readout channels:
```

- The `0.2.381` in the first line is the version of the QICK library on the board.
- The build time is `Fri Nov 27 21:43:34 2026`, and 16 generators and 11 readout channels are listed below it. This shows that the board runs the firmware this manual covers (the date in the firmware name is the release date, one day later than the build time). If not, see [Firmware and maintenance](#maintenance).
- The rest of the output lists every generator, readout channel, buffer and RF board daughter card. You can compare it with [Chassis and ports](#ports).
- The library on the PC (0.2.422) is newer than the one on the board (0.2.381), so a version-mismatch message appears when you connect. This pair of versions works together and you can ignore the message; for other version combinations, confirm compatibility first.

(install-offline)=
## Without the instrument: offline compilation

Compiling needs only `soccfg`. `helpers/zcu216_soccfg.json` is the instrument configuration of the firmware this manual covers. Without a connection to the instrument, you can use it to check whether a program compiles and how much program memory it takes:

```python
from qick import QickConfig

soccfg = QickConfig("helpers/zcu216_soccfg.json")
```

After the firmware is changed, this file must be generated again; see [Firmware and maintenance](#maintenance-soccfg).

(install-shared)=
## When several people share the instrument

- **Let only one program use the instrument at a time.** Two programs loaded at the same time overwrite each other, and the instrument reports no error.
- **Do not restart qick-server without a reason.** A restart reloads the firmware: the running program stops, the RF board settings reset, and the phase-alignment calibration becomes invalid. See [Firmware and maintenance](#maintenance-restart).
- **Turn off the outputs when you finish**; see [Quick start](#quickstart-stop).
