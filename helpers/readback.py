"""Readback helpers for the manual. Fetch readout results straight from the accumulated buffer.

    import sys
    sys.path.append("helpers")          # path to the helpers folder
    from readback import read_accumulated, AccStream

read_accumulated   results of a finished run, without the faulty 9th value of a transfer
AccStream          results of a running program (continuous readout), chunk by chunk

On this firmware, the 9th value of every transfer from the accumulated buffer holds the value that follows it.
The buffer itself is right, so both helpers start a transfer early and drop the values in front.
"""
import time

import numpy as np

BAD = 8                              # offset of the entry that holds the wrong value in every transfer


def read_accumulated(soc, ro_ch, n):
    """Return the first n values from one readout's accumulated buffer as shape (n, 2), holding I and Q sums (or counts, 0).

    Call after a run has finished. n is at most 8191.
    """
    d = np.asarray(soc.get_accumulated(ch=ro_ch, address=0, length=n)).astype(np.int64)
    if n > BAD:
        d[BAD] = np.asarray(soc.get_accumulated(ch=ro_ch, address=4, length=min(n - 4, 6)))[BAD - 4]
    return d


def start_program(soc, prog):
    """Load a program and its readout configuration without starting it, as acquire() does."""
    prog.config_all(soc, load_mem=False)
    prog.config_bufs(soc, enable_avg=True, enable_buf=False)
    soc.reload_mem()
    soc.clear_tproc_counter(addr=prog.counter_addr)
    soc.prepare_round()
    soc.start_src("internal")


class AccStream:
    """Fetch the accumulated-buffer entries of one readout from this PC while the program runs.

    poll() returns (first, data, lost). `data` holds entries first .. first+len-1 of the stream with shape (n, 2),
    and `lost` is the number of entries skipped right before them because the ring was overwritten (0 means none).
    Entries are numbered by readout window. With windows opened every Tw, window i opens i*Tw after the first
    one and lasts the declared readout length. per_shot is the fixed number of windows this readout opens per
    shot. The reader cannot see a dropped trigger, so keep the gap between windows (see the manual).
    stop() stops the processor only. A periodic-mode output also needs soc.reset_gens().
    """

    def __init__(self, soc, prog, ro, per_shot, ahead=None):
        self.soc, self.prog, self.ro, self.per_shot = soc, prog, ro, per_shot
        self.maxlen = prog.soccfg["readouts"][ro]["avg_maxlen"]
        # the buffer can be written up to this many entries ahead of the shot counter
        self.ahead = (per_shot + 32 if ahead is None else ahead) + 8
        if per_shot < 1 or self.ahead > self.maxlen // 2:
            raise ValueError("per_shot must be at least 1 and `ahead` at most half the buffer")
        self.pos = 0
        self.lost = 0
        self.calls = 0
        self._count = (0, -1.0)

    def start(self):
        self.pos, self.lost, self.calls, self._count = 0, 0, 0, (0, -1.0)     # new run starts from zero
        start_program(self.soc, self.prog)                 # also resets the processor
        self.soc.start_tproc()
        self.t0 = time.perf_counter()

    def counter(self):
        n = int(self.soc.get_tproc_counter(addr=self.prog.counter_addr)) * self.per_shot
        self._count = (n, time.perf_counter())
        return n

    def read(self, first, n):
        """Return entries first .. first+n-1, starting BAD+1 entries early to drop the faulty one."""
        d = self.soc.get_accumulated(ch=self.ro, address=(first - BAD - 1) % self.maxlen, length=n + BAD + 1)
        self.calls += 1
        return np.asarray(d)[BAD + 1:]

    def poll(self):
        # reuse the count from the previous transfer only while it is fresh
        ready = self._count[0] if time.perf_counter() - self._count[1] < 1e-3 else self.counter()
        room = self.maxlen - self.ahead                    # entries behind `ready` that are still intact
        lost = 0
        if ready - self.pos >= room:                       # older entries were overwritten, so skip to the newest half
            lost = ready - self.pos - self.maxlen // 2
            self.pos += lost
        n = min(ready - self.pos, self.maxlen - 2 * BAD - 2)
        first = self.pos
        if n <= 0:
            return first, np.empty((0, 2), dtype=np.int64), lost
        data = self.read(first, n)
        over = self.counter() - first - room + 1           # the ring reached this chunk while it was being read
        if over > 0:
            over = min(n, over)
            data, first, lost = data[over:], first + over, lost + over
        self.pos = first + len(data)
        self.lost += lost
        return first, data, lost

    def stop(self):
        self.soc.stop_tproc()
