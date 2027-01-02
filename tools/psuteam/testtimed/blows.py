"""What the timed-hit bots share (added 2026-12-29): a blow at an exact moment (0102, then its hits in 0E00 with AOTI's bit), the answers (0E07) and the odds. Runs inside a bot that has packet, cmd, U, item_action, slot and Player."""
import math, struct, threading, time, sys, socket
sys.path.insert(0, HERE_TIMED); import windows as W
BIT_TIMED, CRITICAL, MISSED, PLAIN, ART_ = 0x200000, 0x400000, 0x10, 2, 3; STEP = {20: 0x11, 21: 0x12, 22: 0x13}; sys.setswitchinterval(.0005)
def quick(P): P.g.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); P.t = time.perf_counter() - 60; P.slip = 0
def act(P, step, kind=PLAIN, who=None, at=(0, 0, 0)):
    q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', P.gid if who is None else who); q[0x34] = kind; q[0x38:0x3C] = struct.pack('<I', step); q[0x3C:0x48] = struct.pack('<3f', *at); P.send(q)
    if who is None and kind in (PLAIN, ART_): P.t = time.perf_counter()
def hold_until(P, frames):
    """waits until so many frames after this player's last blow; how many frames it became too late is kept in P.slip"""
    end = P.t + frames / W.FPS
    while True:
        left = end - time.perf_counter()
        if left <= 0: break
        time.sleep(left - .002 if left > .004 else 0)
    P.slip = (time.perf_counter() - end) * W.FPS
def report(P, foe, word, n=1, timed=False, by=None, first=0x1200, wait=True):
    """n hits in one 0E00; the server's own words for each: (damage, status word, health left)"""
    q = packet(0xE, 0, 0x38 + n * 0x50); q[0x2C:0x30] = struct.pack('<I', n)
    for i in range(n):
        a = 0x38 + i * 0x50; q[a + 0xC:a + 0x1C] = struct.pack('<4I', by or P.id, foe, word, 0xFFFFFFFF); q[a + 0x1C:a + 0x2C] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); q[a + 0x2C:a + 0x3C] = bytes([1, 1, 0, 0]) + bytes(12)
        q[a + 0x3C:a + 0x40] = struct.pack('<I', first | (BIT_TIMED if timed else 0))
    P.send(q); return answers(P, n, by or P.id) if wait else None
def answers(P, n, by):
    out = []
    while len(out) < n:
        p = P.rd(8)
        if cmd(p) == '0E07': out += [(U(p, r + 4), U(p, r + 0x34), U(p, r + 0x3C)) for r in range(0x30, 0x30 + U(p, 0x2C) * 0x68, 0x68) if U(p, r + 0x14) == by]
    return out
class Tally:
    """hits that landed, criticals among them, misses, and the damages of both sorts"""
    def __init__(self, hits=()): self.n = self.crit = self.miss = 0; self.plain, self.hard = set(), set(); self.add(hits)
    def add(self, hits):
        for d, st, left in hits:
            if st & MISSED or not d: self.miss += 1; continue
            self.n += 1; self.crit += bool(st & CRITICAL); (self.hard if st & CRITICAL else self.plain).add(d)
        return self
    def __add__(self, o): t = Tally(); t.n, t.crit, t.miss, t.plain, t.hard = self.n + o.n, self.crit + o.crit, self.miss + o.miss, self.plain | o.plain, self.hard | o.hard; return t
    def __str__(self): return '%d/%d' % (self.crit, self.n)
def odds(n, k, p):
    """the chance of k or more criticals among n hits by luck alone"""
    return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p)) for i in range(k, n + 1))
sure = lambda t: t.n > 0 and t.crit == t.n
def ordinary(t, p, one_in=1e6):
    """as many criticals as luck gives: neither too many nor, where there are enough hits to say so, too few"""
    if not t.n: return False
    return odds(t.n, t.crit, p) > 1 / one_in and (t.crit == t.n or 1 - odds(t.n, t.crit + 1, p) > 1 / one_in)
def together(*work):
    """each piece on a thread of its own, started at the same moment; an error in one is an error of the whole"""
    bad = []; gate = threading.Barrier(len(work))
    def run_(f):
        try: gate.wait(); f()
        except BaseException as e: bad.append(e)
    T = [threading.Thread(target=run_, args=(f,)) for f in work]; [t.start() for t in T]; [t.join() for t in T]
    if bad: raise bad[0]
# the same dice for two servers (same.sh, Seeded.cs)
LIST_ = []
def record(P, what, do, by=None):
    """sets the dice, does it, and writes down every result with that attacker, byte for byte"""
    import json, os
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(5); s.sendto(str(1000 + len(LIST_)).encode(), ('127.0.0.1', int(os.environ['SEED_PORT']))); places = int(s.recv(99)); s.close(); assert places; do(); got = []; end = time.time() + 5
    while time.time() < end:
        try: p = P.rd(.12 if got else max(.05, end - time.time()))
        except (socket.timeout, TimeoutError):
            if got: break
            continue
        if cmd(p) == '0E07': got += [bytes(p[r:r + 0x68]).hex() for r in range(0x30, 0x30 + U(p, 0x2C) * 0x68, 0x68) if U(p, r + 0x14) == (by or P.id)]; end = min(end, time.time() + .12)
    LIST_.append([what, got])
def written():
    import json, os; json.dump(LIST_, open(os.environ['SAME_OUT'], 'w'))
