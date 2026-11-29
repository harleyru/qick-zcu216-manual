import numpy as np
from qick.asm_v2 import AveragerProgramV2


class Shapes(AveragerProgramV2):
    def _initialize(self, cfg):
        gen, f = 5, 2870.0
        self.declare_gen(ch=gen, nqz=1)

        # Envelopes built into the library: length and sigma are in µs
        self.add_gauss(ch=gen, name="g", sigma=0.02, length=0.1)
        self.add_cosine(ch=gen, name="c", length=0.05, even_length=True)   # flat_top needs an even number of cycles

        # Custom envelope in DAC samples; length must be an integer multiple of the samples per cycle (16 for v6)
        n = 16 * 30                                      # 30 cycles of 599.04 MHz = 50.1 ns
        ramp = np.linspace(0, self.get_maxv(gen), n)
        self.add_envelope(ch=gen, name="ramp", idata=ramp, qdata=np.zeros(n))

        self.add_pulse(ch=gen, name="gauss", style="arb", envelope="g", freq=f, phase=0.0, gain=1.0)
        self.add_pulse(ch=gen, name="flat", style="flat_top", envelope="c", freq=f, phase=90.0, gain=0.5,
                       length=0.2)                       # length is the flat-top part
        self.add_pulse(ch=gen, name="ramp", style="arb", envelope="ramp", freq=f, phase=0.0, gain=1.0)

    def _body(self, cfg):
        self.pulse(ch=5, name="gauss", t=0.0)
        self.pulse(ch=5, name="flat", t=0.5)
        self.pulse(ch=5, name="ramp", t=1.5)


prog = Shapes(soccfg, reps=1000, final_delay=10.0)
