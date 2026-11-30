from qick.asm_v2 import AveragerProgramV2


class OnePulse(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=5, nqz=1)                    # RF out 1 上的 2870 MHz 在第一奈奎斯特区
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)   # DC out 1 上的 int4 发生器必须给 mixer_freq
        self.add_pulse(ch=5, name="mw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.1)
        self.add_pulse(ch=13, name="gate", style="const", freq=0.0, phase=0.0, gain=0.8, length=3.0)

    def _body(self, cfg):
        self.trigger(pins=[0], t=0.0, width=0.02)        # 数字管脚 0 上的同步脉冲
        self.pulse(ch=13, name="gate", t=0.0)            # 直流电平 0 – 3 µs
        self.pulse(ch=5, name="mw", t=5.0)               # 微波 5.0 – 5.1 µs


prog = OnePulse(soccfg, reps=1000, final_delay=10.0)     # 每发的命令排完后再等 10 µs
