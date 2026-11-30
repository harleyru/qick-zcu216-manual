from qick.asm_v2 import AveragerProgramV2


class SignalReference(AveragerProgramV2):
    """每发开两次激光门，各开一个计数窗口。微波序列放在两次激光之间。"""

    def _initialize(self, cfg):
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.declare_readout(ch=10, length=cfg["window"], edge_counting=True,
                             high_threshold=cfg["high"], low_threshold=cfg["low"])
        self.add_readoutconfig(ch=10, name="rx", freq=0.0)
        self.send_readoutconfig(ch=10, name="rx", t=0)
        self.add_pulse(ch=13, name="laser", style="const", freq=0.0, phase=0.0, gain=0.8, length=cfg["laser"])

    def _body(self, cfg):
        b = cfg["block"]                                          # 两次激光之间的间隔
        self.pulse(ch=13, name="laser", t=0.0)
        self.trigger(ros=[10], t=cfg["delay"])                    # 窗口 1 读上一发末尾那段暗时间的结果
        # ... 这里放信号段的微波脉冲（结果由窗口 2 读出） ...
        self.pulse(ch=13, name="laser", t=b)
        self.trigger(ros=[10], t=b + cfg["delay"])                # 窗口 2
        # ... 这里放参考段的微波脉冲（结果由下一发的窗口 1 读出） ...
        self.delay(2 * b)


cfg = dict(laser=14.0, block=16.0, window=4.0, delay=0.45, high=1250, low=585)
prog = SignalReference(soccfg, reps=4000, final_delay=None, final_wait=0, cfg=cfg)
