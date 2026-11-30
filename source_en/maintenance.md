# Firmware and maintenance

This page is for the person who manages the instrument: what the firmware contains, what to do after restarting the service, and how to change the firmware. You do not need to read this page for everyday use.

(maintenance-fw)=
## The firmware this manual describes

Firmware name: `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`. The build time printed by `print(soccfg)` is `Fri Nov 27 21:43:34 2026`.

This firmware is not part of the official QICK releases. To obtain it, contact Shihao Ru (shihao.ru@ntu.edu.sg).

It is based on the official QICK standard firmware for ZCU216 + RF board v2 (`2025-08-16_216_tprocv2r26_rfbv2_standard`), with three changes:

| Change | Official firmware | This firmware | Effect on use |
|---|---|---|---|
| Generators of RF Out (gen 4–7) | 3 interpolated generators + 1 multiplexed generator with 8 tones, 6.88 GS/s | 4 full-speed generators, 9.58 GS/s | You can use arbitrary envelopes at full speed and set the frequency and phase pulse by pulse; there is no multiplexed generator |
| Phase alignment module | None | Present, connected to processor trigger port 4 | After you calibrate the alignment shift and add the preamble at the start of the program, the phase is repeatable across several loads; see [Phase repeatability](#phase) |
| Version of the full-speed generator | Revision 6 | Revision 8 | The internal delay changes slightly; the function is the same |

The other modules are the same as in the official firmware: the processor tProc v2 revision 26, the interpolated generators of DC Out, all readout channels, edge counting, the time tagger, and the DDR4 and MR buffers.

This leads to three differences to keep in mind when you consult the official QICK documentation:

- **There is no multiplexed generator.** Code in the official examples that uses `config_mux_gen` does not work here. In the 9.58 GS/s configuration of this firmware, a full-speed generator and a multiplexed generator cannot be placed on the same daughter card: the 4 DACs of one daughter card share one sampling clock, and the digital mixer path that the multiplexed generator needs supports at most 7.0 GS/s.
- **The digital pins are only 0–3.** Trigger port 4 is taken by the phase alignment module, and `soccfg` does not list it as an output pin.
- **The generators of RF Out have no digital mixer.** Do not give `mixer_freq` in `declare_gen`.

(maintenance-multitone)=
## The multi-tone firmware

Firmware name: `2026-11-30_216_tprocv2r26_rfbv2_v6tile1_palign_sum_a`. The build time printed by `print(soccfg)` is `Mon Nov 30 06:33:15 2026`. Obtain it in the same way.

It is the firmware above with one more change:

| Change | Firmware above | Multi-tone firmware | Effect on use |
|---|---|---|---|
| Full-speed generators without a daughter card (gen 0–3) | No output | Added digitally to the four generators of RF Out; a routing word on the processor's data port selects the output each one is added to | One RF output can carry up to five frequencies at the same time, see [Multi-tone output](#multitone) |

The other blocks are the same, and so are the channels in `soccfg`. For what differs when you use it (all RF outputs are 10 ns later, among others), see [Differences from the base firmware](#multitone-diff). Install it as described in [Change the firmware](#maintenance-change).

(maintenance-restart)=
## Restart qick-server

:::{admonition} A restart affects everyone who is using the instrument
:class: warning

A restart reloads the firmware: the running program stops, the RF board settings are reset, and the calibration of the alignment shift becomes invalid. Before you restart, make sure nobody else is using the instrument, and turn off the outputs.
:::

When qick-server is installed as a system service, run this on the board (the service name depends on your installation):

```bash
sudo systemctl restart qick-server.service
```

After the restart, do the following in order:

1. Wait a few minutes. Right after a restart, the phases between the clocks are still drifting, and a calibration done at this time cannot be used for long.
2. [Calibrate the alignment shift](#phase-shift) again. The calibration routine begins with a warm-up run of its own. If you do not calibrate, first run a program once and discard its result: the first program after a restart may read back meaningless data.
3. Set up the RF board again: the two attenuator stages of RF Out have each returned to 31.75 dB (63.5 dB in total), the attenuator of RF In has returned to 31.75 dB, and the DC In amplifier is off; the filters must be set again.

(maintenance-change)=
## Change the firmware

One version of the firmware is a directory; the two files `.bit` and `.hwh` in it must be kept together. The start script of qick-server has a line that specifies the `.bit` file to load.

1. Copy the directory of the new firmware to the board.
2. Back up the start script, then point the line in it that specifies the firmware to the new `.bit`.
3. Restart the service and do the steps [after the restart](#maintenance-restart). The alignment shift calibration applies only to firmware with the phase alignment module.
4. Regenerate the [instrument configuration file](#maintenance-soccfg).
5. Use the two examples in [Quick start](#quickstart) to confirm that output and readout work. If the channel assignment of the new firmware is different, change the channel numbers in the examples accordingly.

To go back to the original firmware, change that line back, restart the service, and redo steps 3 to 5 above.

(maintenance-soccfg)=
## Instrument configuration file

`helpers/zcu216_soccfg.json`, used for offline compilation, is read from the instrument. After the firmware has been changed, [connect](#install-connect) again and regenerate the file from the new `soccfg` (keep a backup of the original file first):

```python
with open("helpers/zcu216_soccfg.json", "w") as f:
    f.write(soccfg.dump_cfg())
```
