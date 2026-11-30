from qick.asm_v2 import AveragerProgramV2

GEN, RO = 12, 10                     # DC out 0 -> DC in 0 (loopback cable; in real use DC in 0 connects to the detector)
TICK = 1 / 430.08                    # one tProc cycle, µs


class Count(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1, mixer_freq=0.0)
        # Edge counting: counts once when the signal rises above high_threshold; re-arms only below low_threshold
        self.declare_readout(ch=RO, length=cfg["window"], edge_counting=True,
                             high_threshold=cfg["high"], low_threshold=cfg["low"])
        self.add_readoutconfig(ch=RO, name="rx", freq=0.0)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.add_pulse(ch=GEN, name="p", style="const", freq=0.0, phase=0.0, gain=0.8, length=9 * TICK)

    def _body(self, cfg):
        # Instructions must be written in time order: open the window first, then send the pulses
        self.trigger(ros=[RO], t=0.2)
        for k in range(cfg["n"]):
            self.pulse(ch=GEN, name="p", t=1.0 + k * 43 * TICK)      # 21 ns pulses, 100 ns spacing


prog = Count(soccfg, reps=1000, final_delay=10.0,
             cfg={"n": 5, "window": 3.0, "high": 1500, "low": 700})
