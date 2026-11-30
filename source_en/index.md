# QICK ZCU216 User Manual

This manual describes a pulse generation and acquisition instrument based on the ZCU216 evaluation board, RF board v2 and QICK firmware. It has 4 RF outputs, 4 DC outputs, 2 RF inputs, 2 DC inputs and 4 digital outputs. One timing processor schedules all of them, and the time step of the commands is 2.3 ns.

The manual explains how to connect the instrument, how to write pulse programs and how to retrieve data, and it gives typical specifications.

Applicable firmware: `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`. For the hardware configuration, see [Chassis and ports](#ports).

```{toctree}
:maxdepth: 3

getting_started
hardware
tutorials
software
api
guides
troubleshooting
helpers
changelog
```

(about)=
## About this manual

Author: Shihao Ru, group of Prof. Weibo Gao, Nanyang Technological University (NTU), Singapore.

- **Online**: the manual is also published at [https://quantru.org/qick-zcu216-manual/](https://quantru.org/qick-zcu216-manual/) (Chinese edition: [https://quantru.org/qick-zcu216-manual/zh/](https://quantru.org/qick-zcu216-manual/zh/)).
- **License**: the text and figures of the manual are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); give credit when you share, translate or adapt them. The example programs and helper modules are licensed under the MIT License.
- **Applicable firmware**: the firmware named above is a custom build based on QICK; it is not part of the official QICK releases. To obtain it, contact Shihao Ru (shihao.ru@ntu.edu.sg); its changes are listed in [The firmware this manual describes](#maintenance-fw).
- **Disclaimer**: this manual is provided "as is", without warranty of any kind, express or implied. The specifications are typical values measured on one instrument, not guaranteed values; results can differ with another instrument, firmware or wiring. Before you connect external devices, check the levels as described in [Chassis and ports](#ports). The author accepts no liability for damage to equipment, loss of data or other consequences of using this manual.
- **Trademarks**: QICK, ZCU216, AMD, Xilinx, Read the Docs and other names belong to their respective owners. This manual is not affiliated with or endorsed by these organizations.
