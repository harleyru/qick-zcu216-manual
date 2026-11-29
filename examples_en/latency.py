import numpy as np
from qick.asm_v2 import AveragerProgramV2


class FindLatency(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=4, nqz=1)
        self.declare_readout(ch=0, length=3.0)
        self.add_readoutconfig(ch=0, name="rx", freq=2870.0, gen_ch=4)
        self.send_readoutconfig(ch=0, name="rx", t=0)
        self.add_pulse(ch=4, name="p", ro_ch=0, style="const", freq=2870.0, phase=0.0, gain=0.8, length=1.0)

    def _body(self, cfg):
        self.trigger(ros=[0], t=0.0)
        self.pulse(ch=4, name="p", t=0.5)


prog = FindLatency(soccfg, reps=1, final_delay=10.0)
