from qick.asm_v2 import AveragerProgramV2

GEN, RO = 4, 0


class LongCapture(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_readout(ch=RO, length=1.0)
        self.add_readoutconfig(ch=RO, name="rx", freq=2870.0, gen_ch=GEN)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.add_pulse(ch=GEN, name="probe", ro_ch=RO, style="const", freq=2870.0, phase=0.0, gain=0.8, length=5.0)

    def _body(self, cfg):
        self.pulse(ch=GEN, name="probe", t=0.0)
        # One trigger instruction starts the normal readout, the DDR4 buffer and the MR buffer together
        self.trigger(ros=[RO], t=0.4, ddr4=True, mr=True)


prog = LongCapture(soccfg, reps=1, final_delay=100.0)
