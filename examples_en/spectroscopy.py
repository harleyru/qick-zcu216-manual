from qick.asm_v2 import AveragerProgramV2, QickSweep1D


class Spectroscopy(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=4, nqz=1)
        self.declare_readout(ch=0, length=cfg["window"])
        self.add_loop("freq", cfg["points"])
        f = QickSweep1D("freq", cfg["f_start"], cfg["f_stop"])
        self.add_readoutconfig(ch=0, name="rx", freq=f, gen_ch=4)
        self.add_pulse(ch=4, name="probe", ro_ch=0, style="const", freq=f, phase=0.0, gain=cfg["gain"],
                       length=cfg["pulse"])

    def _body(self, cfg):
        self.send_readoutconfig(ch=0, name="rx", t=0)        # frequency changes, so resend each shot
        self.pulse(ch=4, name="probe", t=0.1)
        self.trigger(ros=[0], t=0.1 + cfg["latency"] + cfg["settle"])


cfg = dict(points=201, f_start=2860.0, f_stop=2880.0, gain=0.5, pulse=20.0, window=10.0,
           latency=0.44, settle=5.0)
prog = Spectroscopy(soccfg, reps=200, final_delay=50.0, cfg=cfg)
