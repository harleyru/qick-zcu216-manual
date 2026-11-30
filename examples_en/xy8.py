from qick.asm_v2 import QickProgramV2

TICK = 1 / 430.08                    # processor cycle, µs
RFCLK = 1 / 599.04                   # RF generator cycle, µs
SKEW = 0.0223                        # RF output leads DC output by 22.3 ns, so send microwave commands this much later
PI2, PI = 12 * RFCLK, 24 * RFCLK     # 20.03 ns, 40.06 ns
PITCH = 86                           # spacing of adjacent π pulses, 86 processor cycles = 199.96 ns
MW_AT = 15.0                         # start of the microwave block after the laser gate, µs


class XY8(QickProgramV2):
    """XY8-n sequence with a 14 µs laser gate, π/2 – (XYXYYXYX)^n – π/2 in the dark time, and a sync pulse at the period start."""

    def __init__(self, soccfg, n, shift):
        super().__init__(soccfg)
        self.declare_gen(ch=5, nqz=1)
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.add_pulse(ch=13, name="laser", style="const", freq=0.0, phase=0.0, gain=0.8, length=14.0)
        self.add_pulse(ch=5, name="x90", style="const", freq=2870.0, phase=0.0, gain=0.8, length=PI2)
        self.add_pulse(ch=5, name="x", style="const", freq=2870.0, phase=0.0, gain=0.8, length=PI)
        self.add_pulse(ch=5, name="y", style="const", freq=2870.0, phase=90.0, gain=0.8, length=PI)
        self.add_pulse(ch=5, name="rst", style="const", freq=2870.0, phase=0.0, gain=0.0, length=0.01, phrst=1)

        # Phase-alignment preamble (see "Phase repeatability")
        pins = list(self.tproccfg["output_pins"])           # trigger port 4 is not in the library pin table, so add it
        if not any(p[0] == "trig" and int(p[1]) == 4 for p in pins):
            pins.append(("trig", 4, 0, "trig_4_o"))
        self.tproccfg = dict(self.tproccfg, output_pins=pins)   # edits this program's own copy, not the shared soccfg
        idx = next(i for i, p in enumerate(pins) if p[0] == "trig" and int(p[1]) == 4)
        self.trigger(pins=[idx], t=0.05, width=0.05)
        self.wait(1.0)
        self.delay(1.0 + shift * TICK)
        self.delay(1.0)
        self.pulse(ch=5, name="rst", t=0)
        self.delay(1.0)

        # One period. Period length is an integer number of processor cycles.
        block = n * 8 * PITCH                            # length of the microwave block, in processor cycles
        period = round((MW_AT + 2.0) / TICK) + block
        self.open_loop(1000, name="outer")
        self.open_loop(1000000, name="inner")
        self.pulse(ch=13, name="laser", t=0.0)
        self.trigger(pins=[0], t=0.0, width=0.02)
        self.delay(MW_AT + SKEW)                         # move the time reference to the first π/2
        self.pulse(ch=5, name="x90", t=0.0)
        self.open_loop(n, name="unit")                   # one unit is 8 π pulses, looped n times
        for k, axis in enumerate("xyxyyxyx"):
            self.pulse(ch=5, name=axis, t=(PITCH // 2 + k * PITCH) * TICK)
        self.delay(8 * PITCH * TICK)
        self.close_loop()
        self.pulse(ch=5, name="x90", t=0.0)              # half the pulse spacing after the last π
        self.delay(period * TICK - MW_AT - SKEW - block * TICK)
        self.close_loop()
        self.close_loop()
        self.end()


prog = XY8(soccfg, n=8, shift=7)
prog.compile()
