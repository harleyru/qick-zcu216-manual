# Firmware and maintenance

You do not need this page for everyday use. It is written for whoever manages the instrument, covering what the firmware contains, what to do after restarting the service, and how to change the firmware.

(maintenance-fw)=
## The firmware this manual describes

The firmware name is `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`, and `print(soccfg)` reports its build time as `Fri Nov 27 21:43:34 2026`.

This firmware is not part of the official QICK releases. Download it from the [GitHub Release](https://github.com/harleyru/qick-zcu216-manual/releases/tag/firmware-2026-11-30). Contact Shihao Ru (shihao.ru@ntu.edu.sg) if you have questions.

It builds on the official QICK standard firmware for ZCU216 + RF board v2 (`2025-08-16_216_tprocv2r26_rfbv2_standard`) with three changes.

| Change | Official firmware | This firmware | Effect on use |
|---|---|---|---|
| Generators of RF Out (gen 4–7) | 3 interpolated generators + 1 multiplexed generator with 8 tones, 6.88 GS/s | 4 full-speed generators, 9.58 GS/s | You can use arbitrary envelopes at full speed and set the frequency and phase pulse by pulse. There is no multiplexed generator |
| Phase-alignment module | None | Present, connected to processor trigger port 4 | After calibrating the alignment shift and adding the preamble at the start of the program, the phase is repeatable across several loads. See [Phase repeatability](#phase) |
| Full-speed generator version | Revision 6 | Revision 8 | The internal delay changes slightly, while the function stays the same |

All other modules match the official firmware: the tProc v2 revision 26 processor, the DC Out interpolated generators, all readout channels, edge counting, the time tagger, and the DDR4 and MR buffers.

Keep three differences in mind when you consult the official QICK documentation.

- There is no multiplexed generator, so official examples that use `config_mux_gen` do not work here. In this firmware's 9.58 GS/s configuration, a full-speed generator and a multiplexed generator cannot share a daughter card because the 4 DACs on one card use a single sampling clock, and the digital mixer path required by a multiplexed generator supports at most 7.0 GS/s.
- Only digital pins 0–3 are available. The phase-alignment module uses trigger port 4, so `soccfg` does not list it as an output pin.
- The RF Out generators have no digital mixer, so do not pass `mixer_freq` to `declare_gen`.

(maintenance-multitone)=
## The multi-tone firmware

The multi-tone firmware is `2026-11-30_216_tprocv2r26_rfbv2_v6tile1_palign_sum_a`, and `print(soccfg)` reports its build time as `Mon Nov 30 06:33:15 2026`. It is in the same [GitHub Release](https://github.com/harleyru/qick-zcu216-manual/releases/tag/firmware-2026-11-30).

It adds one more change to the firmware above.

| Change | Firmware above | Multi-tone firmware | Effect on use |
|---|---|---|---|
| Full-speed generators without a daughter card (gen 0–3) | No output | Summed digitally onto the four RF Out generators. A routing word on the processor's data port selects which output each one is added to | One RF output can carry up to five frequencies at the same time. See [Multi-tone output](#multitone) |

The other blocks and the `soccfg` channels stay the same. For differences when using it, such as all RF outputs coming 10 ns later, see [Differences from the base firmware](#multitone-diff). Install it following [Change the firmware](#maintenance-change).

(maintenance-restart)=
## Restart qick-server

:::{admonition} A restart affects everyone using the instrument
:class: warning

Restarting reloads the firmware, which stops the running program, resets the RF board settings, and invalidates the alignment shift calibration. Before you restart, make sure nobody else is using the instrument and turn off the outputs.
:::

If qick-server is installed as a system service, run this command on the board, using your installation's service name:

```bash
sudo systemctl restart qick-server.service
```

After the restart, follow these steps in order:

1. Wait a few minutes. Right after a restart, the phases between the clocks are still drifting, so a calibration done then cannot be used for long.
2. [Calibrate the alignment shift](#phase-shift) again. The calibration routine starts with a warm-up run of its own. If you do not calibrate, run a program once first and discard its result, because the first program after a restart may read back meaningless data.
3. Set up the RF board again. Both attenuator stages of RF Out have returned to 31.75 dB each (63.5 dB in total), the attenuator of RF In has returned to 31.75 dB, and the DC In amplifier is off. You must also set the filters again.

(maintenance-change)=
## Change the firmware

Each firmware version is a directory whose `.bit` and `.hwh` files must be kept together. One line in the qick-server start script specifies which `.bit` file to load.

1. Copy the new firmware directory to the board.
2. Back up the start script, then update the firmware line to point to the new `.bit` file.
3. Restart the service and follow the steps [after the restart](#maintenance-restart). Alignment shift calibration applies only to firmware that has the phase-alignment module.
4. Regenerate the [instrument configuration file](#maintenance-soccfg).
5. Run the two examples in [Quick start](#quickstart) to confirm that output and readout work. If the new firmware assigns channels differently, change the channel numbers in the examples to match.

To go back to the original firmware, change that line back, restart the service, and repeat steps 3 to 5.

(maintenance-soccfg)=
## Instrument configuration file

The `helpers/zcu216_soccfg.json` file used for offline compilation is read from the instrument. After changing the firmware, back up the original file first, then [connect](#install-connect) again and regenerate it from the new `soccfg`:

```python
with open("helpers/zcu216_soccfg.json", "w") as f:
    f.write(soccfg.dump_cfg())
```
