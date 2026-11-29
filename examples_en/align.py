from qick.asm_v2 import QickProgramV2

ALIGN_PORT = 4                       # phase_align is connected to tProc trigger port 4


def align(prog, gens, freq_mhz, shift, readouts=()):
    """Phase-alignment preamble. Place it after all declarations and before the timeline.

    gens      generators whose phase must be repeatable
    freq_mhz  carrier frequency
    shift     alignment shift 0..27 (the value from the alignment shift calibration)
    readouts  readouts to reset together: [(readout channel, readout configuration name), ...], defined with phrst=1
    """
    # Trigger port 4 feeds both the SPARE4 pin and phase_align, so the QICK library omits it from the pin table: add it
    pins = list(prog.tproccfg["output_pins"])
    if not any(p[0] == "trig" and int(p[1]) == ALIGN_PORT for p in pins):
        pins.append(("trig", ALIGN_PORT, 0, "trig_4_o"))
    prog.tproccfg = dict(prog.tproccfg, output_pins=pins)    # edits this program's own copy, not the shared soccfg
    idx = next(i for i, p in enumerate(pins) if p[0] == "trig" and int(p[1]) == ALIGN_PORT)

    for g in gens:                                       # 10 ns pulse with zero amplitude and phase reset
        prog.add_pulse(ch=g, name=f"rst{g}", style="const", freq=freq_mhz, phase=0.0, gain=0.0,
                       length=0.01, phrst=1)
    prog.trigger(pins=[idx], t=0.05, width=0.05)         # request alignment
    prog.wait(1.0)                                       # the processor idles while phase_align restarts the time
    prog.delay(1.0 + shift / 430.08)                     # all later instructions are on the aligned time reference
    prog.delay(1.0)
    for ro, name in readouts:
        prog.send_readoutconfig(ch=ro, name=name, t=0)   # the readout oscillators reset at the same instant
    for g in gens:
        prog.pulse(ch=g, name=f"rst{g}", t=0)            # all generators reset their phase at the same instant
    prog.delay(1.0)


class Aligned(QickProgramV2):
    def __init__(self, soccfg, shift):
        super().__init__(soccfg)
        self.declare_gen(ch=5, nqz=1)
        self.add_pulse(ch=5, name="mw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.1)
        align(self, gens=[5], freq_mhz=2870.0, shift=shift)
        self.open_loop(1000000, name="period")
        self.pulse(ch=5, name="mw", t=0.0)
        self.delay(20.0)
        self.close_loop()
        self.end()


prog = Aligned(soccfg, shift=7)           # 7 is an example; replace it with your calibrated alignment shift
prog.compile()
