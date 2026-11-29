import numpy as np
from qick.asm_v2 import AveragerProgramV2


class Shapes(AveragerProgramV2):
    def _initialize(self, cfg):
        gen, f = 5, 2870.0
        self.declare_gen(ch=gen, nqz=1)

        # 库自带的包络：长度和 sigma 的单位是 µs
        self.add_gauss(ch=gen, name="g", sigma=0.02, length=0.1)
        self.add_cosine(ch=gen, name="c", length=0.05, even_length=True)   # flat_top 要偶数个周期

        # 自定义包络：单位是 DAC 采样点，长度必须是每周期采样数（v6 为 16）的整数倍
        n = 16 * 30                                      # 30 个 599.04 MHz 周期 = 50.1 ns
        ramp = np.linspace(0, self.get_maxv(gen), n)
        self.add_envelope(ch=gen, name="ramp", idata=ramp, qdata=np.zeros(n))

        self.add_pulse(ch=gen, name="gauss", style="arb", envelope="g", freq=f, phase=0.0, gain=1.0)
        self.add_pulse(ch=gen, name="flat", style="flat_top", envelope="c", freq=f, phase=90.0, gain=0.5,
                       length=0.2)                       # length 是平顶部分
        self.add_pulse(ch=gen, name="ramp", style="arb", envelope="ramp", freq=f, phase=0.0, gain=1.0)

    def _body(self, cfg):
        self.pulse(ch=5, name="gauss", t=0.0)
        self.pulse(ch=5, name="flat", t=0.5)
        self.pulse(ch=5, name="ramp", t=1.5)


prog = Shapes(soccfg, reps=1000, final_delay=10.0)
