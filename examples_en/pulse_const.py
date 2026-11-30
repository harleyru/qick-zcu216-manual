from qick.asm_v2 import AveragerProgramV2


class OnePulse(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=5, nqz=1)                    # 2870 MHz on RF out 1 is in the first Nyquist zone
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)   # int4 generator on DC out 1 requires mixer_freq
        self.add_pulse(ch=5, name="mw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.1)
        self.add_pulse(ch=13, name="gate", style="const", freq=0.0, phase=0.0, gain=0.8, length=3.0)

    def _body(self, cfg):
        self.trigger(pins=[0], t=0.0, width=0.02)        # sync pulse on digital pin 0
        self.pulse(ch=13, name="gate", t=0.0)            # DC level, 0 – 3 µs
        self.pulse(ch=5, name="mw", t=5.0)               # microwave, 5.0 – 5.1 µs


prog = OnePulse(soccfg, reps=1000, final_delay=10.0)     # wait 10 µs more after each shot's commands are scheduled
