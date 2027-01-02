"""The whips' lash beside AOTI's own (added 2026-12-29): tools/whip_patch.py's code in tools/ppc_emu.py, on the beta's program, and AOTI's PC program (class TItemWpnWhip) in unicorn, through the same swings, arts and
rests at 60, 30 and 20 pictures a second: the length, the state, the nine points and the strip must be the same. Then what is around it: a state comes and goes with its weapon, no room, other weapons, the calls that
draw, the glow layer's entry, registers and stack kept; every other weapon type (1-27) as without the lash (others); and the comparison must fail when one of our numbers is wrong. usage: python -X utf8 tools/whip_patch_test.py [quick]      quick: one play, as preflight runs it; without AOTI's program or unicorn on this PC the comparison is left out"""
import copy, math, os, random, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, whip_patch as W       # noqa: E401, E402
AOTI = 'E:/psu-work/aotiweapons/just/pc/PSUC.exe'; LIBS = 'E:/psu-work/dl/pylibs'
image = open(W.PE, 'rb').read() if os.path.exists(W.PE) else b''; d = W.sheet(); d['on'] = 1; v = {k: x['value'] for k, x in d['values'].items()}; bad = 0
def check(ok, what):
    global bad
    if not ok: bad += 1; print('WRONG', what)


class Aoti:
    """AOTI's own functions: 4DF780 (length), 4E0370 (points), 4E06C0 (strip)"""
    def __init__(s):
        sys.path.append(LIBS); import unicorn; from unicorn import x86_const as X; s.X = X; s.u = u = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_32); f = open(AOTI, 'rb').read()
        u.mem_map(0x400000, 0x900000); e = struct.unpack_from('<I', f, 0x3C)[0]; n = struct.unpack_from('<H', f, e + 6)[0]; o = struct.unpack_from('<H', f, e + 20)[0]
        for i in range(n):
            va, size, at = struct.unpack_from('<3I', f, e + 24 + o + 40 * i + 12); u.mem_write(0x400000 + va, f[at:at + size])
        u.mem_map(0x10000000, 0x20000); s.T, s.P, s.VT, s.HIT, s.F, s.VB, s.SP = (0x10000000 + 0x1000 * i for i in (0, 2, 4, 5, 6, 7, 0x10)); s.N = [s.T + 0x100 + 0x40 * i for i in range(9)]
        u.mem_write(s.P, struct.pack('<I', s.VT)); u.mem_write(s.VT + 0xCC, struct.pack('<I', 0x10008000)); u.mem_write(0x10008000, b'\xD9\x05' + struct.pack('<I', s.F) + b'\xC3')      # fld [frame]; ret
        u.mem_write(0x5366E0, b'\xB8' + struct.pack('<I', s.HIT) + b'\xC3'); u.mem_write(s.T + 8, struct.pack('<I', s.P))
        for i, a in enumerate(s.N): u.mem_write(a, struct.pack('<3I', 0x8CC708, s.T, s.N[i + 1] if i < 8 else 0))
    def go(s, at, regs, args=()):
        sp = s.SP - 4 * len(args) - 4; s.u.mem_write(sp, struct.pack('<%dI' % (1 + len(args)), 0x10009000, *args)); s.u.reg_write(s.X.UC_X86_REG_ESP, sp); s.u.reg_write(s.X.UC_X86_REG_FPCW, 0x27F)
        for r, x in regs.items(): s.u.reg_write(getattr(s.X, 'UC_X86_REG_' + r), x)
        s.u.emu_start(at, 0x10009000, count=2000000)
    def fl(s, at, n): return struct.unpack('<%df' % n, s.u.mem_read(at, 4 * n))
    def start(s, hand, fps):
        w = lambda a, *x: s.u.mem_write(a, struct.pack('<%df' % len(x), *x)); s.hand = hand; w(s.T + 0x3C, 0); w(0x9CA77C, fps); s.u.mem_write(0x9CA780, struct.pack('<I', int(fps))); w(0x9CA784, 60 / fps)
        for a in s.N: w(a + 12, *hand, *hand, 0, 0, 0, 0, 0, 0)
    def step(s, st, flag, frame, hits, m):
        w = lambda a, *x: s.u.mem_write(a, struct.pack('<%df' % len(x), *x)); s.u.mem_write(s.P + 0x20C, bytes([st])); s.u.mem_write(s.P + 0x230, struct.pack('<I', flag)); w(s.F, frame)
        for i, h in enumerate(hits): w(s.HIT + 0x1C + 8 * i, h)
        s.go(0x4DF780, {'ESI': s.T}); L = s.fl(s.T + 0x3C, 1)[0]; state = struct.unpack('<I', s.u.mem_read(s.T + 12, 4))[0]; was, s.hand = s.hand, (m[3], m[7], m[11]); w(s.T + 0x800, *s.hand); w(s.T + 0x810, *(x * L for x in (m[2], m[6], m[10])))
        s.go(0x4E0370, {'ECX': s.N[0]}, (s.T + 0x800, s.T + 0x810, 0, state)); w(s.VB, *s.hand, 0, *was, 0); s.go(0x4E06C0, {'EAX': s.VB + 0x20, 'ECX': s.N[0]}, (0,))
        return L, state, [s.fl(a + 12, 3) + s.fl(a + 0x30, 3) for a in s.N], [s.fl(s.VB + 16 * i, 3) for i in range(20)]


class Beta:
    """The beta's program with our rows in it. The weapon, the player and the model are made up; the game's functions around are answered here"""
    WEAPON, PLAYER, VT, HIT, MODEL, MGR = (0x50A00000 + 0x1000 * i for i in range(6))
    def __init__(s, sheet):
        s.e = e = ppc_emu.Emu(None); e.wr(0x82000000, image); s.rows = W.rows(sheet)
        for r in s.rows: e.wr(int(r['address'], 16), bytes.fromhex(r['value']))
        s.states = int(sheet['state_address'], 16); s.calls = []; s.strips = []; e.g[1] = 0x7018D000; s.m = None; s.frame = 0.0; s.model = s.second = True; s.turned = False; s.asked = []; s.handle = 0x111
        def matrix(e):      # the hand's matrix is the point Whip_a's; Whip_b stands 2.5 ahead of it, whichever way Whip_a looks (turned: the beta's Vish Feara and Vish Diraga)
            name = bytes(e.rd(e.g[6], 7)); s.asked.append(name); check(name in (b'Whip_a\0', b'Whip_b\0') and e.g[4] == 0 and e.g[3] & 0xFFFFFFFF == s.MODEL, 'asked for the points Whip_a and Whip_b')
            there = s.model if name == b'Whip_a\0' else s.model and s.second
            if there:
                m = list(s.m)
                if name == b'Whip_b\0':
                    for i in (0, 4, 8): m[i + 3] += 2.5 * m[i + 2]
                elif s.turned:
                    for i in (0, 4, 8): m[i] = -m[i]; m[i + 2] = -m[i + 2]
                e.wr(e.g[5], struct.pack('>16f', *m))
            r = 0xABCDEF00 | int(there); s.scratch(e); return r
        def frame(e): s.scratch(e); e.fr[1] = s.frame
        def strip(e): check(e.g[3] & 0xFFFFFFFF == 0x82914A58, 'the drawing place'); s.strips.append((e.rd(e.g[4], 16 * e.g[5]), e.g[5])); s.scratch(e)
        def noted(at):
            def f(e):
                s.calls.append((at, [x & 0xFFFFFFFF for x in e.g[3:9]])); s.scratch(e)
                if at == 0x82184C78: return 3
                if at == 0x82269D00: s.handle += 1; return s.handle
            return f
        def gives(x):
            def f(e): s.scratch(e); return x
            return f
        e.hook.update({0x821C7C60: gives(s.PLAYER), 0x821CB1B0: matrix, 0x822398D8: gives(s.HIT), 0x50B00000: frame, 0x823A1300: strip})
        for at in (0x821DF250, 0x82184C78, 0x821847F0, 0x825B5C50, 0x825B5C08, 0x821B0648, 0x823A1200, 0x823A0CC8, 0x821CD340, 0x821E2E10, 0x82269D00, 0x82269D88): e.hook[at] = noted(at)
        e.w(s.PLAYER, s.VT); e.w(s.VT + 0xC4, 0x50B00000); s.weapon(s.WEAPON)
    def scratch(s, e):      # what a call may leave behind: every register it need not keep
        for r in range(4, 13): e.g[r] = 0xBAD00000 + r
        for r in range(14): e.fr[r] = 1e30
    def weapon(s, at, kind=12, element=0): s.e.w(at, 0x8201860C); s.e.w(at + 0x35, kind, 1); s.e.w(at + 0x44, element, 1); s.e.w(at + 0x7C, s.MODEL)
    def fps(s, fps): s.e.wr(0x82714400, struct.pack('>fIf', fps, int(fps), 60 / fps))
    def run(s, slot, *args):      # a function of a table, as the game calls it: registers 14 to 31, f14 to f31 and the stack must be kept
        e = s.e; at = e.u(slot); e.g[14:32] = keep = [0x77000000 + i for i in range(18)]; e.fr[14:32] = fk = [i + .5 for i in range(18)]; sp = e.g[1]; r = e.call(at, *args)
        check(e.g[14:32] == keep and e.fr[14:32] == fk and e.g[1] == sp, '%08X keeps registers and stack' % slot); return r
    def state(s, weapon=WEAPON): return next((s.states + W.SIZE * i for i in range(v['slots']) if s.e.u(s.states + W.SIZE * i) == weapon), None)
    def fl(s, at, n): return struct.unpack('>%df' % n, s.e.rd(at, 4 * n))
    def step(s, st, flag, frame, hits, m, floor=-1e6):
        e = s.e; e.w(s.PLAYER + 0x214, st, 1); e.w(s.PLAYER + 0x238, flag); e.wr(s.PLAYER + 0x118, struct.pack('>f', floor)); s.frame = frame; s.m = m
        for i, h in enumerate(hits): e.wr(s.HIT + 0x1C + 8 * i, struct.pack('>f', h))
        s.run(0x82018754, s.WEAPON); at = s.state(); s.strips = []; s.run(0x82016C44, s.MGR)
        return s.fl(at + W.LEN, 1)[0], e.u(at + W.STATE), [s.fl(at + W.POS + 24 * i, 6) for i in range(9)], [struct.unpack('>3fI', x[16 * i:16 * i + 16]) for x, n in s.strips for i in range(n)]


def hand(t, r):      # a hand that swings: a turn and a place
    a, b, c = (r[i] * math.sin(r[i + 3] * t + r[i + 6]) for i in range(3)); ca, sa, cb, sb = math.cos(a * 2), math.sin(a * 2), math.cos(b), math.sin(b)
    m = [ca * cb, -sa, ca * sb, r[9] + 9 * math.sin(3 * a), sa * cb, ca, sa * sb, r[10] + 12 + 6 * math.sin(2 * b), -sb, 0, cb, r[11] + 9 * math.cos(c) + 1.5 * t, 0, 0, 0, 1]
    return [struct.unpack('>f', struct.pack('>f', x))[0] for x in m]


def compare(sheet, plays, seed=1):
    """the largest difference between ours and AOTI's: length, points, strip (states must be equal)"""
    rnd = random.Random(seed); A, B = Aoti(), Beta(sheet); most = [0, 0, 0]; states = set(); wrong = 0; drawn = 0
    size = lambda p, q: max((abs(x - y) for x, y in zip(p, q)), default=0)
    for play in range(plays):
        fps = (60, 60, 30, 20)[play % 4]; B.fps(fps); B.run(0x8201860C, B.WEAPON, 1); check(B.state() is None, 'gone with its weapon'); r = [rnd.uniform(.3, 1.2) for _ in range(3)] + [rnd.uniform(2, 14) for _ in range(3)] + [rnd.uniform(0, 6) for _ in range(3)] + [rnd.uniform(-300, 300) for _ in range(3)]
        moves = []
        for _ in range(4): moves += [(0, 0, 0, rnd.randint(1, 20)), (2, 0, rnd.choice(([12, -1, -1, -1], [8, 20, -1, -1], [5, 11, 17, 23])), rnd.randint(20, 55)), (3, 0, rnd.choice(([20, 30, 40, -1], [9, -1, -1, -1], [-1, -1, -1, -1], [15, 25, 35, 45])), rnd.randint(30, 80)), (rnd.choice((0, 2, 3, 7)), 2, [3, -1, -1, -1], 9)]
        t = 0; first = hand(0, r); A.start((first[3], first[7], first[11]), fps)
        for st, flag, hits, n in moves:
            for k in range(n):
                m = hand(t / fps, r); f = k * 30 / fps; h = hits or [-1] * 4; a = A.step(st, flag, f, h, m); b = B.step(st, flag, f, h, m); t += 1; states.add(b[1]); wrong += a[1] != b[1]
                most[0] = max(most[0], abs(a[0] - b[0])); most[1] = max(most[1], max(size(p[:3], q[:3]) for p, q in zip(a[2], b[2])))
                if b[3]: drawn += 1; most[2] = max(most[2], max(size(p, q) for p, q in zip(a[3], b[3])))
                else: check(b[0] <= .0501, 'drawn whenever it has a length')
    return most, wrong, states, drawn


def others():
    """No weapon but a whip behaves differently (added 2026-12-30): the program with today's whole patch, once without the lash's rows and once with them; the game's own functions run, what they call is noted and answered here. Every type 1-27, each at rest, in a
    blow and in an art, with a model of one kind, of the other and with none: the frame call (through 82018754) and the end (through 8201860C) must make the same calls with the same registers (r3 to r10; for the end r3 and r4, all it takes), write the same outside their stack, and give back the same."""
    import gen, free_space
    all_ = gen.patch_rows(); lash = W.rows(d); base = [r for r in all_ if not r['id'].startswith('whip-')]; WPN, PLY, MOD, OWN, THIS, SP = 0x50A00000, 0x50A01000, 0x50A02000, 0x50A03000, 0x50A04000, 0x7018D000; states = int(d['state_address'], 16); words = 0
    def machine(rows):
        e = ppc_emu.Emu(None); e.wr(0x82000000, image)
        for r in rows: e.wr(int(r['address'], 16), free_space.value(r))
        e.wrote, e.asked = [], []; plain = e.wr
        def wr(a, b): e.wrote.append((a & 0xFFFFFFFF, bytes(b))); plain(a, b)
        e.wr = wr; return e
    def ask(e, at, args, answer):
        """One call of the game: (what it calls with which registers, what it writes outside its stack, what it gives back, the registers it must keep)"""
        e.wrote.clear(); e.asked.clear(); e.g[1] = SP; e.g[14:32] = [0x77000000 + i for i in range(18)]; e.fr[14:32] = [i + .5 for i in range(18)]; e.g[4:13] = [0x66000000 + i for i in range(9)]; e.hook.clear()
        def note(to, *_):
            def f(e):
                e.asked.append((to, [x & 0xFFFFFFFF for x in e.g[3:11]])); r = answer(to, e)
                for i in range(4, 13): e.g[i] = 0xBAD00000 + i
                e.g[0] = 0xBAD00000; e.fr[:14] = [1e30] * 14; return r
            return f
        for to in CALLS: e.hook[to] = note(to)
        back = []; go = e.run
        def run(pc, limit): go(pc, limit); back.append(([x & 0xFFFFFFFF for x in e.g[14:32]], list(e.fr[14:32]), e.g[1]))
        e.run = run
        try: r = e.call(at, *args)
        finally: e.run = go
        low = min([a for a, _ in e.wrote if SP - 0x1000 <= a < SP], default=SP); return list(e.asked), [x for x in e.wrote if not SP - 0x1000 <= x[0] < SP], r & 0xFFFFFFFF, back, low
    old, new = machine(base), machine(base + lash); changed = {a for r in lash for a in range(int(r['address'], 16), int(r['address'], 16) + r['max_len'])}
    for t, n in ((0x8201879C, 0x190), (0x8201892C, 0x190)): check(not changed & set(range(t, t + n)), "a gun's and a rod's table of functions (%08X), a T-Mag's and an R-Mag's too" % t); check(new.u(t + 0x148) == 0x821DF250, 'they keep the game\'s frame call')
    KNOCK = 0x8201860C; own = [(new.u(KNOCK + 4 * i), old.u(KNOCK + 4 * i), i) for i in range(100) if new.u(KNOCK + 4 * i) != old.u(KNOCK + 4 * i)]; check([i for _, _, i in own] == [0, 82], "of a blade's functions only the end and the frame call: %s" % own)
    CALLS = [0x821CC5B8, 0x821CB728, 0x821C81D8, 0x8226A368, old.u(KNOCK + 0x160), old.u(KNOCK + 0x164), 0x821C7C60, 0x821CB1B0, 0x822398D8]; n = 0
    def answer(to, e):
        if to == 0x821CB1B0: e.wr(e.g[5], struct.pack('>16f', *hand(.1, [1] * 12)))      # the point Whip_a is there, whatever is held: only the type may decide
        return {0x821C7C60: PLY, 0x821CB1B0: 1, 0x822398D8: 0}.get(to, answer.gives)
    for e in (old, new): e.w(OWN, OWN + 0x100); e.w(PLY, PLY + 0x400); e.w(PLY + 0x4C4, 0x50B00000); e.wr(0x82714400, struct.pack('>fIf', 60, 60, 1)); e.w(states + 5 * W.SIZE, 0x50D00000)      # a whip of somebody else holds a state
    CALLS.append(0x50B00000); ours = lambda a: states <= a < states + W.SIZE * v['slots']
    for kind in range(1, 28):
        for first in (1, 0xC):      # weapons, and what a CAST's SUV or a player holds up
            for model in (None, 1, 2):
                for st, flag in ((0, 0), (2, 0), (3, 0), (3, 2)):
                    for answer.gives in (0, 1):
                        got = []; held = new.rd(states, W.SIZE * v['slots'])
                        for e in (old, new):
                            e.wr(WPN, bytes(0x100)); e.w(WPN, KNOCK); e.wr(WPN + 0x34, bytes([first, kind, 3, 1])); e.w(WPN + 0x44, 2, 1); e.w(WPN + 0x7C, MOD if model else 0); e.w(MOD, model or 0, 1); e.w(PLY + 0x214, st, 1); e.w(PLY + 0x238, flag); before = e.rd(WPN, 0x100)
                            f = ask(e, e.u(KNOCK + 0x148), (WPN,), answer); same = e.rd(WPN, 0x100) == before; f2 = [ask(e, e.u(KNOCK), (WPN, k), answer) for k in (0, 1)]; got.append((f, same, f2))
                        (a, sa, a2), (b, sb, b2) = got; n += 3; where = 'type %02X (%02X) model %s state %d %d' % (kind, first, model, st, flag)
                        check(bool(a[0]) == bool(model) and b[0][:len(a[0])] == a[0], where + ': the frame call begins as before %s %s' % (a[0], b[0])); check(sa and sb and a[3] == b[3], where + ': weapon, registers and stack as before')
                        for x, y in zip(a2, b2): lean = lambda c: [(to, g[:2]) for to, g in c]; check(x[0] and lean(x[0]) == lean(y[0]) and x[1:4] == ([w for w in y[1] if not (kind == 12 and ours(w[0]))], *y[2:4]), where + ': the end is as before %s %s' % (x[:3], y[:3]))      # r3 and r4 are all these functions take (821E2E10, 821C81D8, 8226A368)
                        check(min(a[4], b[4]) > SP - 0x400, where + ': its stack')
                        if kind != 12: check(a[:4] == b[:4] and not b[1] and new.rd(states, W.SIZE * v['slots']) == held, where + ': nothing else is asked, written or given back, no lash state')
                        elif model and first == 1: check(b[1] and len(b[0]) > len(a[0]), where + ': a whip gets its lash (else this compares nothing)')
                        if kind == 12: check(all(ours(a_) for a_, _ in b[1]) and new.u(states + 5 * W.SIZE) == 0x50D00000 and not any(new.u(states + i * W.SIZE) == WPN for i in range(v['slots'])), where + ': a whip writes its own state only, and it is gone with it')
                        words += len(a[0])
    # the two calls that were changed, in the functions they stand in (TItemManage's beginning 821CD368 and end 821CD450), with the game's own list of what is drawn
    def manage(e, before):
        """Its beginning and its end, the list first used by `before` others: what the object holds, what is in the list while it lives and after, and its registers"""
        e.hook.clear(); e.w(0x828F9580, 0); at = [0x51000000]
        def room(e): r = at[0]; at[0] += (e.g[3] & 0xFFFFFFFF) + 0xFF & ~0xFF; return r
        e.hook.update({0x8219CE10: room, 0x82269DF0: lambda e: None, 0x8226AAD0: lambda e: None}); check(e.call(0x82269BD0), 'the list is there'); lists = e.u(0x828F9570); pool = e.u(0x828F9574)
        def layers():      # (layer, who, what is called)
            out = []
            for k in range(0x40):
                n = 0; x = e.u(lists + 8 * k)
                while x and n < 64: out.append((k, e.u(x + 0xC), e.u(x + 0x10))); x = e.u(x + 4); n += 1; x = 0 if x == e.u(lists + 8 * k) else x
            return sorted(out)
        others_ = [e.call(0x82269D00, 0x51F00000 + i, 0x8226A238, 3, 0) & 0xFFFF for i in range(before)]; first = layers(); e.wr(THIS, b'\xEE' * 0x100); regs = []
        e.g[14:32] = keep = [0x77000000 + i for i in range(18)]; r = e.call(0x821CD368, THIS) & 0xFFFFFFFF; body = e.rd(THIS, 0x100); alive = layers(); e.w(0x828F8744, THIS); e.call(0x821CD450, THIS); return r, body, alive, layers() == first, e.g[14:32] == keep, first
    for before in (0, 1, 5):
        a, b = manage(old, before), manage(new, before); check(a[0] == b[0] == THIS and a[1] == b[1], 'the caller of 821CD408 has the same result: the object, its two numbers (%d before it) %s %s' % (before, a[1][0x34:0x38].hex(), b[1][0x34:0x38].hex())); check(a[3] and b[3], 'after 821CD4A8 the list is as it was')
        check(a[4] and b[4], 'and the registers'); extra = [x for x in b[2] if x not in a[2]]; check([x for x in a[2] if x not in b[2]] == [] and extra == ([(0x22, THIS, 0x8226A2A8)] if v['glow'] else []), 'one more entry, in the glow layer: %s' % extra)
    return n, words



if __name__ == '__main__':
    quick = 'quick' in sys.argv
    if not os.path.exists(W.PE): print('no program here: only built, %d rows' % len(W.rows(d))); sys.exit(0)
    there = os.path.exists(AOTI) and os.path.exists(LIBS)
    if there: most, wrong, states, drawn = compare(d, 1 if quick else 12); print('ours beside AOTI\'s own code: length %.6f, points %.5f, strip %.5f apart at most; %d strips; states %s; %d states wrong' % (*most, drawn, sorted(states), wrong))
    if there: check(not wrong and most[0] < 1e-3 and most[1] < .03 and most[2] < .03 and (quick or states == set(range(7)) and drawn > 1000), 'the same as AOTI\'s')
    for name, i in (('snap', 2), ('damping', 1), ('width', 0), ('length', 2)) if there and not quick else ():      # the test must notice a wrong number
        w = copy.deepcopy(d); w['values'][name]['value'][i] *= 1.1; m, x, _, _ = compare(w, 2); check(max(m) > .05, 'a wrong %s is noticed (%s)' % (name, m))
    B = Beta(d); B.fps(60); E = B.e; swing = lambda t: hand(t, [1] * 3 + [8] * 3 + [0] * 6)
    for t in range(12): got = B.step(2, 0, t, [10, -1, -1, -1], swing(t / 60))
    for turned, second in ((True, True), (False, False), (True, False)):      # a model whose Whip_a is turned gets the same lash; without a Whip_b it is taken as it is
        X = Beta(d); X.fps(60); X.turned, X.second = turned, second
        for t in range(12): also = X.step(2, 0, t, [10, -1, -1, -1], swing(t / 60))
        far = max(abs(a - b) for p, q in zip(got[2], also[2]) for a, b in zip(p[:3], q[:3])); check(far < 1e-3 if not (turned and not second) else far > 50, 'Whip_a turned %s, Whip_b there %s: %.3f apart' % (turned, second, far))
    check(len(got[3]) == 20 and all(p[3] == (0x2DAA68FF if i % 2 == 0 else 0) for i, p in enumerate(got[3])), 'colours: the element\'s at the points, clear at the far edge')
    for el, c in enumerate(('2DAA68', '940023', '092FD4', 'DBE809', 'FF1E00', '323232', '520092', '2DAA68', '2DAA68')):
        B.weapon(B.WEAPON, element=el); check(B.step(2, 0, 9, [10, -1, -1, -1], swing(.2))[3][0][3] == int(c + 'FF', 16), 'colour of element %d' % el)
    p = B.step(2, 0, 9, [10, -1, -1, -1], swing(.21), floor=500)[3]; check(all(y[1] == (501 if i % 2 else 500) for i, y in enumerate(p)), 'nothing under the floor')
    B.calls = []; B.step(2, 0, 9, [10, -1, -1, -1], swing(.22)); order = [c for c, _ in B.calls]; check(order == [0x821DF250, 0x821CD340, 0x82184C78, 0x821847F0, 0x825B5C50, 0x825B5C08, 0x821B0648, 0x823A1200, 0x823A0CC8], 'the calls that draw: ' + ' '.join('%X' % c for c in order))
    check(dict(B.calls)[0x823A1200] == [0x82914A58, 2, 1, 1, 0, 0] and dict(B.calls)[0x825B5C08][0] == 1 and dict(B.calls)[0x823A0CC8][:2] == [0x82914A58, 0] and dict(B.calls)[0x821847F0][1] == 3, 'as AOTI asks for it (747680: 2, 1, 1, 0)')
    B.strips = []; B.run(0x82016C48, B.MGR); check(len(B.strips) == 1, 'once more in the glow layer')
    for i in range(v['age'] + 3): B.strips = []; B.run(0x82016C44, B.MGR); seen = len(B.strips); check(seen == (i < v['age'] - 1), 'not moved for %d pictures' % (i + 2))
    B.model = False; at = B.state(); was = E.rd(at, W.SIZE); B.run(0x82018754, B.WEAPON); check(E.rd(at, W.SIZE) == was, 'a whip that is not in the hand is left alone'); B.model = True
    n = E.rd(B.states, W.SIZE * v['slots']); X = 0x50C00000; B.weapon(X, kind=9); B.run(0x82018754, X); check(E.rd(B.states, W.SIZE * v['slots']) == n, 'a saber has none'); B.weapon(X); E.w(X + 0x7C, 0); B.run(0x82018754, X); check(B.state(X) is None, 'no model, no lash')
    many = [X + 0x1000 * i for i in range(v['slots'] + 4)]
    for x in many: B.weapon(x); B.run(0x82018754, x)
    held = [x for x in many if B.state(x)]; check(len(held) == v['slots'] - 1 and B.state(), 'as many as there is room for (%d and the first)' % len(held)); left = [x for x in many if x not in held]
    B.calls = []; B.run(0x8201860C, held[3], 1); check(len(B.calls) == 1 and B.calls[0][0] == 0x821E2E10 and B.calls[0][1][:2] == [held[3], 1] and not B.state(held[3]), 'the end goes on to the game\'s'); B.run(0x82018754, left[0]); check(B.state(left[0]), 'and gives its room to the next')
    after = E.rd(B.states + W.SIZE * v['slots'] + 4, 64); check(after == bytes(64), 'nothing behind the states')
    if v['glow']:      # the two calls, as they stand in the game; nothing in them asks for a weapon
        own = lambda at: ((E.u(at) & 0x3FFFFFC) - (0x4000000 if E.u(at) & 0x2000000 else 0) + at) & 0xFFFFFFFF; B.calls = []; B.handle = 0x111
        r = E.call(own(0x821CD408), B.MGR, 0x8226A238, 0x10, 0); check([c[1][:4] for c in B.calls] == [[B.MGR, 0x8226A238, 0x10, 0], [B.MGR, 0x8226A2A8, 0x22, 0]] and r == 0x112, 'into both layers, the first number back')
        B.calls = []; E.call(own(0x821CD4A8), 0x112); E.call(own(0x821CD4A8), 0x112); check([c[1][0] for c in B.calls] == [0x112, 0x113, 0x112], 'and out, the second only once')
        for first, second in ((0x7FF, 0), (5, 0xFFFFFFFFFFFFFFFF), (0xFFFFFFFFFFFFFFFF, 0)):      # the game gives out 0 too, and -1 when it has none left: 0 must be given back, -1 not
            give = [first, second]; keep = E.hook[0x82269D00]; E.hook[0x82269D00] = lambda e: give.pop(0); r = E.call(own(0x821CD408), B.MGR, 0x8226A238, 0x10, 0); E.hook[0x82269D00] = keep
            B.calls = []; E.call(own(0x821CD4A8), first & 0xFFFF); check(r == first and [c[1][0] for c in B.calls] == [first & 0xFFFF] + [second] * (second < 0x800), 'entry %X given back' % second)
    off = copy.deepcopy(d); off['on'] = 0; check(W.rows(off) == [], 'on 0: nothing changed')
    for r in W.rows(d): at = int(r['address'], 16) - 0x82000000; old = image[at:at + r['max_len']]; check(len(r['value']) == len(r['original']) and bytes.fromhex(r['original']) == (old or bytes(r['max_len'])), r['id'] + ': what stood there')
    if not quick: print('no weapon but a whip: %d calls beside the program without the lash, %d calls of theirs the same' % others())
    print('%d wrong' % bad if bad else 'whip_patch_test ok'); sys.exit(bool(bad))
