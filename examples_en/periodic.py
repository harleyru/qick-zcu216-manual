from qick.asm_v2 import QickProgramV2

TICK = 1 / 430.08                    # one tProc cycle, µs


class Periodic(QickProgramV2):
    """Continuously repeating sequence without readout. Each 30 µs period plays a laser gate, a sync pulse, and 8 microwave pulses."""

    def __init__(self, soccfg):
        super().__init__(soccfg)
        self.declare_gen(ch=5, nqz=1)
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.add_pulse(ch=13, name="laser", style="const", freq=0.0, phase=0.0, gain=0.8, length=14.0)
        for name, phase in (("x", 0.0), ("y", 90.0)):
            self.add_pulse(ch=5, name=name, style="const", freq=2870.0, phase=phase, gain=0.8,
                           length=17 * TICK)             # about 40 ns

        self.delay(1.0)                                  # leave 1 µs of margin at the start
        self.open_loop(1000, name="outer")               # 1000 × 1 000 000 periods
        self.open_loop(1000000, name="inner")
        self.pulse(ch=13, name="laser", t=0.0)
        self.trigger(pins=[0], t=0.0, width=0.02)
        self.delay(15.0)                                 # move the time reference to 15 µs
        # Play the repeating unit in a tProc loop. The unit length is an integer number of tProc cycles.
        self.open_loop(4, name="unit")
        self.pulse(ch=5, name="x", t=0.0)
        self.pulse(ch=5, name="y", t=86 * TICK)          # 200 ns later
        self.delay(172 * TICK)                           # unit length 400 ns
        self.close_loop()
        self.delay(15.0 - 4 * 172 * TICK)                # pad to the 30 µs period
        self.close_loop()
        self.close_loop()
        self.end()


prog = Periodic(soccfg)
prog.compile()
