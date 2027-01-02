"""The game patch timed-hits run in tools/ppc_emu.py on the beta's own button handler 822410A0 and blow words 82233B28 (added 2026-12-29).
usage: python -X utf8 tools/timed_hit_test.py"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, timed_hit_patch as T      # noqa: E401, E402
PE = open(os.path.expanduser('~/psu-work/xex/psu_demo.pe'), 'rb').read(); bad = 0
def ok(what, good, x=''):
    global bad; bad += not good; print('ok  ' if good else 'BAD ', what, '' if good else x)


P, VT, BLOCK, W, OTHER = 0x50001000, 0x50004000, 0x50005000, 0x50006000, 0x50008000
class Game:
    """one player: frame, mark, which buttons are pressed and which blows are allowed"""
    def __init__(s, patch=True, files=True):
        E = s.E = ppc_emu.Emu(None); E.pg.update((0x82000 + i, bytearray(PE[i << 12:i + 1 << 12].ljust(0x1000, b'\0'))) for i in range(len(PE) + 0xFFF >> 12)); s.log = []; s.frame, s.mark, s.pressed, s.sound = 0.0, 27.0, 0, []; s.files = files
        if patch:
            for r in T.rows({'on': 1}):
                a = int(r['address'], 16); b = bytes.fromhex(r['value']) if r['type'] == 'bytes' else struct.pack('>I', int(r['value'], 16))
                if r['type'] == 'be32' and E.u(a) != int(r['original'], 16): raise SystemExit('%s: another word there' % r['id'])
                E.wr(a, b)
        for o in (P, OTHER): E.w(o, VT); E.w(o + 0x6D4, W)
        E.w(VT + 0x28, 0x50009000); E.wr(BLOCK, struct.pack('>15f', -1, -1, 13, 27, *[-1] * 11)); s.mask(1); s.state(1)
        h = E.hook; num = lambda v: (lambda e: v)
        def shown(e): s.frame_asked = 1; e.fr[1] = float(s.frame)
        def block(e): e.wr(BLOCK + 0xC, struct.pack('>f', s.mark)); return BLOCK
        def effect(e): s.log.append(('effect', e.rd(e.g[3] & 0xFFFFFFFF, 24).split(b'\0')[0].decode(), (e.g[5] - P) & 0xFFFFFFFF)); return 7 if s.files else -1
        def go(e): s.log.append(('go', e.g[3] & 0xFFFFFFFF, e.g[4], e.g[5])); s.state(e.g[4]); return 1
        h[T.FRAME_OF], h[T.BLOCK_OF], h[0x8234DBB8], h[T.GO] = shown, block, effect, go
        h[T.PLAY] = lambda e: s.log.append(('sound', hex(e.g[3] & 0xFFFFFFFF), e.g[4], e.g[5])) or 0
        h[0x8224EC48], h[0x8224ECD0] = lambda e: s.pressed & 1, lambda e: s.pressed >> 1
        for a, v in ((0x8223EF08, 0), (0x82249DE8, 1), (T.SAY, 0), (0x822386B0, 77), (0x822386F0, 88), (0x82234348, 0), (0x82243700, 1), (0x8223DA28, 0), (0x50009000, 5), (0x822834F0, 0), (0x82283568, 0), (0x8223CDD8, 0)): h[a] = num(v)
    def state(s, k): s.E.w(P + 0x214, k, 1)
    def mask(s, on): s.E.w(P + 0x630, 0xC if on else 0)
    def press(s, frame, button=1, allowed=1): s.frame, s.pressed = frame, button; s.mask(allowed); s.log = []; r = s.E.call(0x822410A0, P); s.pressed = 0; return r
    def words(s, who=P): s.E.wr(W + 0x100, bytes(0x14)); s.E.call(0x82233B28, who, W + 0x100); return s.E.u(W + 0x100)
    def timed(s): return bool(s.words() & T.MARK)
    def allow(s, before=0):
        """82244BB4 on: what 82244920 makes of its mask in this state and frame"""
        E = s.E; E.w(0x50007000 + 0x54, 0x111); keep = list(E.g); E.g[1], E.g[31], E.g[26] = 0x50007000, P, before; E.hook[0x82244BB8] = lambda e: setattr(e, 'lr', 0xDEAD0000); E.lr = 0xDEAD0000; E.run(0x82244BB4, 9999); r = E.g[26], E.g[11]; E.g[:] = keep; return r


g, o = Game(), Game(False)
same = []
for x in (g, o):
    for b, al in ((0, 1), (1, 1), (2, 1), (3, 1), (1, 0), (2, 0), (3, 0)): x.state(1); same.append((x is g, b, al, x.press(5.0, b, al) & 0xFF, tuple(x.log)))
ok('outside a window every button does what it did', [y[1:] for y in same if y[0]] == [y[1:] for y in same if not y[0]], same)
def one(f, mark=27.0, **k):
    x = Game(**k); x.state(2); x.mark = mark; x.press(f); return x
hits = [i / 2 for i in range(0, 80) if one(i / 2).timed()]; ok('mark 27: from after frame 21 to frame 29', hits == [i / 2 for i in range(43, 59)], hits)
ok('no mark, no window', not any(one(i, -1.0).timed() for i in range(0, 40)))
x = one(25.0); ok('the sign on bone 2, then the sound, then the blow', x.log == [('effect', 'eff_com_critical.dat', 0x42C), ('sound', '0x40fb0064', 0x7F, 1), ('go', P, 2, 77)], x.log)
x = one(25.0, files=False); ok('without the file: no sound, the blow all the same', [l[0] for l in x.log] == ['effect', 'go'] and x.timed(), x.log)
x = one(15.0); ok('an ordinary blow: neither', [l[0] for l in x.log] == ['go'], x.log)
x = Game(); x.state(2); x.press(25.0, 2); ok('the art button too', x.log[-1] == ('go', P, 3, 88) and x.timed())
x.state(1); ok('the mark is gone once the blow is over', not x.timed()); x.state(3); ok('another player has none', not x.words(OTHER) & T.MARK)
x = Game(); x.state(2); r = x.press(10.0, 1, 0); x.press(25.0); a = x.timed(); x.press(25.0); ok('too early spoils that blow, not the next', r & 0xFF == 0 and not a and x.timed(), (r, a))
x = Game(); x.state(2); x.press(10.0, 2, 0); x.press(25.0); ok('so does the art button', not x.timed())
x = Game(); x.state(2); got = [x.press(25.0) and x.timed() for _ in range(9)]; ok('six in a row, not the seventh, then again', got == [True] * 6 + [False, True, True], got)
x = Game(); x.state(4); got = []
for i in range(0, 30): x.frame = i / 1.0; got += [i] if x.allow() == (0xC, 0x111) else []
ok('a block lets a blow out in frames 6 to 12', got == list(range(6, 13)), got)
x.frame = 8.0; x.press(8.0); ok('and that blow is timed', x.timed())
x = Game(); x.state(4); x.press(3.0, 1, 0); x.frame = 8.0; ok('unless pressed too early', x.allow()[0] == 0)
x.state(1); x.allow(); x.state(4); ok('standing still forgets that', x.allow()[0] == 0xC)
x = Game(); x.state(2); ok('in a blow the mask stays as it is', x.allow(5) == (5, 0x111))
w = Game(); w.E.w(P + 0x330, 0x1230); w.state(2); w.press(25.0); ok('the other flags of the blow stay', w.words() == 0x201230, hex(w.words()))
# the effect list: every other common effect is found under its own name and number, before and after, and what technics play is never number 80
x, y = Game().E, Game(False).E; x.hook.clear(); y.hook.clear(); [E.w(a, 0x50009000) for E in (x, y) for a in (0x8273F3A8, 0x8273F3B8)]      # both packs are loaded
LIST, find = 0x8274CAC0, 0x8234D7D8
def number(E, name): E.wr(W + 0x200, name + b'\0'); r = E.call(find, W + 0x200, W + 0x300, W + 0x304) & 0xFF; return r and (E.u(W + 0x304), E.u(W + 0x300))
names = [y.rd(y.u(LIST + 4 * i), 40).split(b'\0')[0] for i in range(110)]; ok('the 109 other common effects are found as before', all(number(x, n) == number(y, n) == (1, i) for i, n in enumerate(names) if i != 80), [n for i, n in enumerate(names) if i != 80 and number(x, n) != number(y, n)])
ok("number 80 is AOTI's sign", number(x, b'eff_com_critical') == (1, 80) and number(y, b'eff_com_critical') == 0)
hands = {family: names[y.u(0x82016F4F + 6 * hand + family, 1)].decode() for hand in (0, 1) for family in range(6) if y.u(0x82016F4F + 6 * hand + family, 1)}
used = [y.u(0x82016F4F + k, 1) for k in range(12)]; ok("a technic's light in the hand (821D8B30) goes by numbers 75 to 87 without 80: %s" % sorted(used)[1:], 80 not in used and all(x.rd(0x82016F4F, 12) == y.rd(0x82016F4F, 12) for _ in (0,)))
print('ALL PASS' if not bad else '%d BAD' % bad); sys.exit(bool(bad))
