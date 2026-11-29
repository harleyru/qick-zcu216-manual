from qick.asm_v2 import AveragerProgramV2

GEN, RO, F = 4, 0, 2870.0            # RF out 0 -> RF in 0 (loopback cable or device under test)
LATENCY = 0.44                       # loop latency of the loopback cable, µs; remeasure after connecting a device


class Loopback(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_readout(ch=RO, length=cfg["window"])            # integration window length, µs
        # A dynamic readout gets its frequency from a tProc instruction: define the configuration, then send it at t = 0
        self.add_readoutconfig(ch=RO, name="rx", freq=F, gen_ch=GEN)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.add_pulse(ch=GEN, name="probe", ro_ch=RO, style="const", freq=F, phase=0.0, gain=0.8,
                       length=cfg["pulse"])

    def _body(self, cfg):
        self.pulse(ch=GEN, name="probe", t=0.0)
        self.trigger(ros=[RO], t=LATENCY + 0.5)                      # open the window 0.5 µs after the leading edge


prog = Loopback(soccfg, reps=200, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
