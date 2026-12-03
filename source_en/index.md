# RFSoC QICKspin User Manual

This manual covers a pulse generation and acquisition instrument based on the ZCU216 evaluation board, RF board v2, and QICK firmware. The instrument provides 4 RF outputs, 4 DC outputs, 2 RF inputs, 2 DC inputs, and 4 digital outputs. A single timing processor (tProc) schedules all of them with a 2.3 ns command time step.

The manual explains how to connect the instrument, write pulse programs, and retrieve data, and lists typical specifications.

The body of this manual covers the ZCU216. The [RFSoC 4x2](#rfsoc4x2) chapter explains what differs when you use QICK on the Real Digital RFSoC 4x2, including its two firmware builds, multi-tone output, and multi-tone readback.

This manual applies to firmware `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`. See [Chassis and ports](#ports) for the hardware configuration.

```{toctree}
:maxdepth: 3

getting_started
hardware
tutorials
software
api
guides
rfsoc4x2
troubleshooting
helpers
changelog
```

(about)=
## About this manual

Author: Shihao Ru, Prof. Weibo Gao's group, Nanyang Technological University (NTU), Singapore.

- **Online.** This manual is also published at [https://quantru.org/qick-zcu216-manual/](https://quantru.org/qick-zcu216-manual/), with a Chinese edition at [https://quantru.org/qick-zcu216-manual/zh/](https://quantru.org/qick-zcu216-manual/zh/).
- **Source repository.** The manual sources, example programs, and helper modules are in the GitHub repository [https://github.com/harleyru/rfsoc-qickspin](https://github.com/harleyru/rfsoc-qickspin).
- **License.** The manual text and figures are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Give credit when you share, translate, or adapt them. Example programs and helper modules are licensed under the MIT License.
- **Applicable firmware.** The firmware named above is a custom build based on QICK and is not part of the official QICK releases. Contact Shihao Ru (shihao.ru@ntu.edu.sg) to obtain it, and see [The firmware this manual describes](#maintenance-fw) for the changes.
- **Disclaimer.** This manual is provided "as is", without warranty of any kind, express or implied. The specifications are typical values measured on one instrument, not guaranteed values, so results can differ with another instrument, firmware, or wiring. Check the levels in [Chassis and ports](#ports) before connecting external devices. The author accepts no liability for damage to equipment, loss of data, or other consequences of using this manual.
- **Trademarks.** QICK, ZCU216, AMD, Xilinx, Read the Docs, and other names belong to their respective owners. This manual is not affiliated with or endorsed by these organizations.
