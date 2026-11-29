from qick.asm_v2 import AveragerProgramV2

RO = 10                              # DC in 0：接探测器的脉冲信号（验证时接 DC out 0 的回环线）
TICK = 1 / 430.08                    # 一个 tProc 周期，µs
WIN = 4298 * TICK                    # 窗口周期 9.99 µs；必须是 7 个 tProc 周期（= 5 个读出采样点）的整数倍
GAP = 4 / 307.2                      # 每个窗口提前 4 个采样点（13 ns）结束，下一个触发才不会被丢掉
LEAD = 2                             # 触发提前 2 个窗口发出
PER_SHOT = 21                        # 每 21 个窗口计数器加一


class CountStream(AveragerProgramV2):
    """首尾相接的计数窗口：第 i 个窗口从 i × WIN 开始，重复之间没有停顿。"""

    def _initialize(self, cfg):
        self.declare_readout(ch=RO, length=WIN - GAP, edge_counting=True,
                             high_threshold=cfg["high"], low_threshold=cfg["low"])
        self.add_readoutconfig(ch=RO, name="rx", freq=0.0)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.delay(1.0)
        for j in range(LEAD):                              # 最前面的 LEAD 个窗口
            self.trigger(ros=[RO], t=j * WIN)

    def _body(self, cfg):
        for k in range(PER_SHOT):
            if k:
                self.wait(k * WIN)                         # 处理器始终只比实际时间超前 LEAD 个窗口
            self.trigger(ros=[RO], t=(k + LEAD) * WIN)
        self.wait(PER_SHOT * WIN + 0.2)                    # 到这里又有 PER_SHOT 个窗口的结果已经写入缓冲区
        self.delay(PER_SHOT * WIN)                         # 时间基准后移整整 PER_SHOT 个窗口


# final_delay、final_wait、initial_delay 都设为 None：库不再在每次重复之间插入等待，时间网格才是严格的
prog = CountStream(soccfg, reps=4765, final_delay=None, final_wait=None, initial_delay=None,
                   cfg={"high": 1500, "low": 700})         # 4765 × 21 个窗口 ≈ 1 s
