# Revision history

This manual is for firmware `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`. See [Firmware and maintenance](#maintenance-fw) for how it differs from the official QICK firmware.

| Version | Date | Changes |
|---|---|---|
| 1.10 | 2026-12-03 | Corrected the carrier phase description in the [RFSoC 4x2](#rfsoc4x2-phase) chapter. On the 4x2, you need one phase reset at the start of your program to keep the carrier phase the same after every load. The earlier 0.04° / 0.10° figures gave the phase against the readout oscillator, which does not reflect the carrier phase against the pulse envelope, so the chapter now lists values measured on an oscilloscope |
| 1.9 | 2026-12-03 | Added the [RFSoC 4x2](#rfsoc4x2) chapter explaining what differs from the ZCU216 when you use QICK on the RFSoC 4x2, including the two firmware builds, multi-tone output, and multi-tone readback. Renamed the manual to RFSoC QICKspin User Manual and the GitHub repository to `harleyru/rfsoc-qickspin` |
| 1.8 | 2026-12-02 | The [Time tagger](#counting-tagger) section now explains the interpolation bits and recommends `interp=0`, and the example uses it |
| 1.7 | 2026-12-02 | Added the GitHub repository address to [About this manual](#about) |
| 1.6 | 2026-12-01 | The [8-channel filter-bank (PFB) readout](#readouts-pfb) section now has a measured figure of 5 frequencies read back at the same time |
| 1.5 | 2026-12-01 | The RF loopback now uses 45 dB of external attenuation, 31.75 dB of input attenuation, and a band-pass filter, and the [RF readout](#specs-readout) figures were measured again under these conditions. The [8-channel filter-bank (PFB) readout](#readouts-pfb) has been measured and is no longer experimental, with its own [specifications](#specs-pfb) added. [Troubleshooting](#trouble-rfin) now covers readings that are not proportional to the signal and interference from Wi-Fi beacons |
| 1.4 | 2026-11-30 | Added [Multi-tone output](#multitone), which covers outputting several frequencies on one RF output at the same time with the multi-tone firmware |
| 1.3 | 2026-11-29 | Installation, connection, and calibration instructions no longer depend on a specific PC environment. Alignment shift calibration now uses `helpers/align_scan.py`, supplied with the manual. Added the [Helper modules](#helpers) appendix. Added the English edition with a button at the top right of every page to switch languages |
| 1.2 | 2026-11-29 | Added [Installation and connection](#install), [Specifications](#specs), and [Troubleshooting](#troubleshooting). The data-reading helper functions are now in a separate file, `helpers/readback.py` |
| 1.1 | 2026-11-29 | Added [Continuous readout](#stream) |
| 1.0 | 2026-11-28 | First version |
