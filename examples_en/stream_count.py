from qick.asm_v2 import AveragerProgramV2

RO = 10                              # DC in 0: detector pulse signal (to verify, use the loopback cable from DC out 0)
TICK = 1 / 430.08                    # one tProc cycle, µs
WIN = 4298 * TICK                    # window period 9.99 µs; must be a multiple of 7 tProc cycles (= 5 readout samples)
GAP = 4 / 307.2                      # each window ends 4 samples (13 ns) early so that the next trigger is not dropped
LEAD = 2                             # triggers are issued 2 windows ahead
PER_SHOT = 21                        # the counter increments once every 21 windows


class CountStream(AveragerProgramV2):
    """Back-to-back counting windows: window i starts at i × WIN, with no pause between repetitions."""

    def _initialize(self, cfg):
        self.declare_readout(ch=RO, length=WIN - GAP, edge_counting=True,
                             high_threshold=cfg["high"], low_threshold=cfg["low"])
        self.add_readoutconfig(ch=RO, name="rx", freq=0.0)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.delay(1.0)
        for j in range(LEAD):                              # the first LEAD windows
            self.trigger(ros=[RO], t=j * WIN)

    def _body(self, cfg):
        for k in range(PER_SHOT):
            if k:
                self.wait(k * WIN)                         # processor stays only LEAD windows ahead of real time
            self.trigger(ros=[RO], t=(k + LEAD) * WIN)
        self.wait(PER_SHOT * WIN + 0.2)                    # by here, PER_SHOT more window results are in the buffer
        self.delay(PER_SHOT * WIN)                         # advance the time reference by exactly PER_SHOT windows


# final_delay, final_wait, initial_delay all None: the library inserts no wait between repetitions, so the grid is exact
prog = CountStream(soccfg, reps=4765, final_delay=None, final_wait=None, initial_delay=None,
                   cfg={"high": 1500, "low": 700})         # 4765 × 21 windows ≈ 1 s
