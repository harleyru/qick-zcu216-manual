from qick.asm_v2 import AveragerProgramV2


class TwoTones(AveragerProgramV2):
    """Two generators send one tone each (combined externally into RF in 1). Two filter-bank (PFB) readouts read out together."""

    def _initialize(self, cfg):
        for gen, ro, f in ((4, 2, 2870.0), (6, 3, 2950.0)):
            self.declare_gen(ch=gen, nqz=1)
            self.declare_readout(ch=ro, length=5.0, freq=f, gen_ch=gen)   # this readout type takes freq at declaration
            self.add_pulse(ch=gen, name=f"tone{gen}", ro_ch=ro, style="const", freq=f, phase=0.0, gain=0.5,
                           length=10.0)

    def _body(self, cfg):
        self.pulse(ch=4, name="tone4", t=0.0)
        self.pulse(ch=6, name="tone6", t=0.0)
        self.trigger(ros=[2, 3], t=1.0)


prog = TwoTones(soccfg, reps=100, final_delay=10.0)
