from qick.asm_v2 import AveragerProgramV2

GEN, RO, DRIVE = 4, 0, 5


class Conditional(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_gen(ch=DRIVE, nqz=1)
        self.declare_readout(ch=RO, length=1.0)
        self.add_readoutconfig(ch=RO, name="rx", freq=2870.0, gen_ch=GEN)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.add_pulse(ch=GEN, name="probe", ro_ch=RO, style="const", freq=2870.0, phase=0.0, gain=0.8, length=2.0)
        self.add_pulse(ch=DRIVE, name="pi", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.04)

    def _body(self, cfg):
        self.pulse(ch=GEN, name="probe", t=0.0)
        self.trigger(ros=[RO], t=0.94)
        self.wait_auto(t=0.1)                 # the processor waits here until 0.1 µs after the readout window ends
        self.delay_auto(t=0.3)                # move the time reference to 0.3 µs after both the probe pulse and readout window end
        # Skip the pulse below if the accumulated readout I value is less than the threshold
        self.read_and_jump(ro_ch=RO, component="I", threshold=cfg["threshold"], test="<", label="skip")
        self.pulse(ch=DRIVE, name="pi", t=0.0)
        self.label("skip")
        self.delay_auto()                     # put after the label so the time reference advances equally whether skipped or not


prog = Conditional(soccfg, reps=100, final_delay=10.0, cfg={"threshold": 100000})   # threshold is an example value. Set it for your signal
