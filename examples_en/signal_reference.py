from qick.asm_v2 import AveragerProgramV2


class SignalReference(AveragerProgramV2):
    """Two laser gates per shot, each with one counting window. The microwave sequence goes between the two laser gates."""

    def _initialize(self, cfg):
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.declare_readout(ch=10, length=cfg["window"], edge_counting=True,
                             high_threshold=cfg["high"], low_threshold=cfg["low"])
        self.add_readoutconfig(ch=10, name="rx", freq=0.0)
        self.send_readoutconfig(ch=10, name="rx", t=0)
        self.add_pulse(ch=13, name="laser", style="const", freq=0.0, phase=0.0, gain=0.8, length=cfg["laser"])

    def _body(self, cfg):
        b = cfg["block"]                                          # interval between the two laser gates
        self.pulse(ch=13, name="laser", t=0.0)
        self.trigger(ros=[10], t=cfg["delay"])                    # window 1 reads the previous shot's final dark time
        # ... put the microwave pulses for the signal segment here (window 2 reads the result) ...
        self.pulse(ch=13, name="laser", t=b)
        self.trigger(ros=[10], t=b + cfg["delay"])                # window 2
        # ... put the microwave pulses for the reference segment here (window 1 of the next shot reads the result) ...
        self.delay(2 * b)


cfg = dict(laser=14.0, block=16.0, window=4.0, delay=0.45, high=1250, low=585)
prog = SignalReference(soccfg, reps=4000, final_delay=None, final_wait=0, cfg=cfg)
