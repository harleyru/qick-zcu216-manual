# Installation and connection

You need a Python environment and the QICK library on the PC. The instrument connects over Ethernet and needs no driver.

(install-need)=
## What you need

| Item | Requirement |
|---|---|
| Network | The PC and the instrument are on the same trusted network segment, and you know the instrument's IP address |
| Python | The examples in this manual run on 3.12 |
| NumPy | **1.26**. You cannot use NumPy 2 |
| QICK library | 0.2.422 |
| Pyro4 | Remote-call library between the PC and the instrument, installed with `qick[full]` |
| Instrument | The QICK Pyro service (called qick-server below) runs on the board with the firmware covered by this manual |

:::{admonition} You must use NumPy 1.26
:class: warning

Compiling a program with NumPy 2 raises `to_int has not been called on this QickParam`. This is a limitation of the QICK library and has nothing to do with the firmware.
:::

(install-pc)=
## Install the software on the PC

Run this in the Python environment you use for the examples:

```powershell
python -m pip install "numpy==1.26.*" "qick[full]==0.2.422"
```

`qick[full]` also installs Pyro4.

The manual comes with two directories:

| Directory | Contents |
|---|---|
| `examples_en/` | The example programs in the manual (`examples/` holds the same programs with Chinese comments). Each file assumes `soccfg` already exists and ends with `prog = ...` |
| `helpers/` | Helper modules `readback.py` (for reading data) and `align_scan.py` (for alignment shift calibration), plus the instrument configuration file `zcu216_soccfg.json`. See the [Appendix](#helpers) for the source code |

Relative paths in this manual (`examples_en/...`, `helpers/...`) assume Python's current working directory is the folder containing both directories. When you run from another directory, use the actual paths instead.

When you use the helper modules, add the `helpers` directory to the search path:

```python
import sys

sys.path.append("helpers")
```

(install-connect)=
## Connect

Connect only to a qick-server that is on a trusted control network and that the instrument administrator has confirmed. The `pickle` serialization used here is not suitable for exposure to an untrusted network.

```python
import Pyro4
from qick.pyro import make_proxy

QICK_HOST = "<IP address of the instrument>"   # replace with the address of your instrument, for example "10.0.0.5"

Pyro4.config.SERIALIZER = "pickle"
Pyro4.config.PICKLE_PROTOCOL_VERSION = 4
soc, soccfg = make_proxy(ns_host=QICK_HOST, ns_port=8888, proxy_name="myqick")
```

Port `8888` and the proxy name `myqick` are the QICK defaults. If the service on the instrument uses other values, change them here to match.

This returns two objects that all the following examples use:

| Object | What it is | What it is for |
|---|---|---|
| `soc` | Remote proxy of the instrument | Load and start programs, read data, configure the RF board |
| `soccfg` | Local copy of the instrument configuration | Compile programs and convert units without needing a connection to the instrument |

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

- In the first line, `0.2.381` is the QICK library version on the board.
- A build time of `Fri Nov 27 21:43:34 2026` with 16 generators and 11 readout channels listed below shows that the board is running the firmware covered by this manual. The date in the firmware name is the release date, one day later than the build time. If yours does not match, see [Firmware and maintenance](#maintenance).
- The rest of the output lists each generator, readout channel, buffer, and RF board daughter card, which you can compare against [Chassis and ports](#ports).
- Because the library on the PC (0.2.422) is newer than the one on the board (0.2.381), a version-mismatch message appears when you connect. This pair of versions works together, so you can ignore the message. For other version combinations, confirm compatibility first.

(install-offline)=
## Offline compilation without the instrument

Compiling needs only `soccfg`. The file `helpers/zcu216_soccfg.json` holds the instrument configuration for the firmware this manual covers. When you are not connected to the instrument, you can load it to check whether a program compiles and how much program memory it uses:

```python
from qick import QickConfig

soccfg = QickConfig("helpers/zcu216_soccfg.json")
```

Whenever you change the firmware, you must regenerate this file. See [Firmware and maintenance](#maintenance-soccfg).

(install-shared)=
## When several people share the instrument

- **Let only one program use the instrument at a time.** Two programs loaded at the same time overwrite each other, and the instrument reports no error.
- **Do not restart qick-server without a reason.** Restarting it reloads the firmware, which stops the running program, resets the RF board settings, and invalidates the phase-alignment calibration. See [Firmware and maintenance](#maintenance-restart).
- **Turn off the outputs when you finish.** See [Quick start](#quickstart-stop).
