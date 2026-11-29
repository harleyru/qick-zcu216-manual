from qick.asm_v2 import AveragerProgramV2


class Look(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_readout(ch=10, length=10.0)
        self.add_readoutconfig(ch=10, name="rx", freq=0.0)
        self.send_readoutconfig(ch=10, name="rx", t=0)

    def _body(self, cfg):
        self.trigger(ros=[10], t=0.0)


prog = Look(soccfg, reps=1, final_delay=10.0)
