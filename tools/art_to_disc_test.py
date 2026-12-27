"""tools/art_to_disc.py's piece in the game's own code (added 2026-12-27; tools/ppc_emu.py): windows, texts and the network are stand-ins, the packet's making (821CF748) is the game's. usage: python -X utf8 tools/art_to_disc_test.py"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, art_to_disc as D      # noqa: E401, E402
E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser('~/psu-work/xex/psu_demo.pe'), 'rb').read()); bad = 0; W_ = 0xFFFFFFFF
for _, a, v, was, _ in D.rows(): b, w = (x if isinstance(x, bytes) else struct.pack('>I', x) for x in (v, was)); assert E.rd(a, len(w)) == w; E.wr(a, b)
_, lab = D.code(); LIST, VT, ITEM, PLAYER, PVT, NODE, NVT, DLG, ART, CFG = [0x50000000 + 0x2000 * i for i in range(10)]; R = lambda i: E.g[i] & W_
def ok(what, good, x=''):
    global bad; bad += not good; print('ok  ' if good else 'BAD ', what, '' if good else x)


def fn(at, f): E.hook[at] = f; return at
def call(at, *a):
    keep = list(range(0x60000000, 0x60000012)); E.g[14:32] = keep; r = E.call(at, *a); assert E.g[14:32] == keep, 'a register of the caller is lost'; return r


def world(icon=0, lines=True, player=True, item=True, place=3, art=True):
    global log; log = []; E.hook.clear(); E.wr(LIST, bytes(0x14000)); note = lambda *x: log.append(x) or 0
    fn(0x8226BBB0, lambda e: {0x77: LIST, 0x88: DLG}.get(R(3), 0)); E.w(LIST, VT); E.w(VT + 0xF8, fn(VT + 0x1000, lambda e: 5)); E.w(VT + 0xDC, fn(VT + 0x1010, lambda e: (note('row', R(4)), ITEM if item else 0)[1])); E.w(ITEM + 0x2C, icon, 2)
    fn(0x8226CDA0, lambda e: 0x1000000 + R(5) if (R(3), R(4)) == (0xD, 1) and (lines or R(5) < 285) else 0); fn(0x82299B20, lambda e: note('asks', R(3), R(4) - 0x1000000, R(5), R(6), R(7))); fn(0x82294530, lambda e: note('says', R(4) and R(4) - 0x1000000))
    E.w(DLG + 0x14, NODE); E.w(NODE + 0x14, LIST); E.w(NODE, NVT); E.w(NVT + 0x24, fn(NVT + 0x1000, lambda e: 0x1122334455667788)); E.w(VT + 0xD0, fn(VT + 0x1020, lambda e: 0x99)); fn(0x8228AF28, lambda e: place if E.u(R(3)) == 0x99 else 0)
    E.w(0x828F93C0, PLAYER if player else 0); E.w(PLAYER, PVT); E.w(PLAYER + 0x338, 0xABCD0001); E.w(PVT + 0x28, fn(PVT + 0x1000, lambda e: 0x2468)); E.w(ART, 0x1234); E.w(ART + 4, 0x04010000); fn(0x8222CF90, lambda e: ART if art and (R(3), R(4)) == (PLAYER, place) else 0)
    fn(0x8227BA10, lambda e: note('closes', E.rd(R(3), 8).hex())); fn(0x8220C148, lambda e: note('sends', E.rd(R(3), 0x3C).hex())); fn(0x82243650, lambda e: note('counts', R(3), R(4))); fn(0x82291828, lambda e: note('opens', R(3), E.u(R(4) + 0x20), E.u(R(4) + 0x1C, 1)))


world(); fn(0x821CD628, lambda e: LIST); fn(0x82160100, lambda e: E.wr(R(3), bytes(0x60)) or 0); E.w(VT + 0x24, fn(VT + 0x1030, lambda e: 1)); call(0x82292310, 1, 0, 0); ok("the menu opens its list with a function for a pick, as the disk's list has it", log == [('opens', LIST, lab['pick'], 2)], log)
seen = []; fn(0x82290FC0, lambda e: seen.append((R(3), E.u(R(4) + 0x20)))or 0); call(0x82292310, 1, 0, 1); ok('the other list of 82292310 (weapons) stays without', seen == [(LIST, 0)] and len(log) == 1, seen)
world(); call(lab['pick'], 0x77); ok('a pick asks AOTI\'s question', log == [('row', 5), ('asks', LIST, 285, lab['yes'], 0, 1)], log)
world(lines=False); call(lab['pick'], 0x77); ok('without the new lines: "Remove this photon art?"', log[1:] == [('asks', LIST, 0x62, lab['yes'], 0, 1)], log)
world(icon=0x45C); call(lab['pick'], 0x77); ok('a linked art: it says so and asks nothing', log == [('row', 5), ('says', 286)], log); world(icon=0x45C, lines=False); call(lab['pick'], 0x77); ok('   without the lines it is silent', log == [('row', 5), ('says', 0)], log)
world(item=False); call(lab['pick'], 0x77); one = log; world(); call(lab['pick'], 0x11); ok('an empty row, a window that is gone: nothing', one == [('row', 5)] and not log, (one, log))
for place in (0, 3, 35, 36, 200):
    world(place=place); call(lab['yes'], 0x88); p = bytes.fromhex(log[1][1]) if len(log) > 1 else b''; good = [x[0] for x in log] == ['closes', 'sends', 'counts'] and log[0][1] == '1122334455667788' and log[2][1:] == (PLAYER, 0x3C)
    ok('yes, place %d: the list closes, 0105 with action 12h, the place and the code' % place, good and p[0x34:0x3C] == bytes([0, 0x12, place, p[0x37]]) + bytes.fromhex('04010000') and struct.unpack('>II', p[0x2C:0x34]) == (0xABCD0001, 0x2468), (log, p.hex()))
world(); call(lab['yes'], 0x88); mine = bytes.fromhex(log[1][1]); E.w(PLAYER + 0x5CC, ART + 0x100); E.w(ART + 0x100 + 4, 0x5555); call(0x82246488, PLAYER, 0, 3); theirs = bytes.fromhex([x for x in log if x[0] == 'sends'][1][1]); ok("its head is that of the game's own learned disk (what neither sets left out)", mine[:7] == theirs[:7] and mine[0x2C:0x34] == theirs[0x2C:0x34] and theirs[0x35] == 7, (mine.hex(), theirs.hex()))
for name, k in (('nobody there', dict(player=False)), ('the art is not in the list', dict(art=False))): world(**k); call(lab['yes'], 0x88); ok('yes, but %s: nothing is sent' % name, not [x for x in log if x[0] == 'sends'], log)
world(); call(lab['yes'], 0x11); ok('yes, but the window is gone: nothing', not log, log)
print('ALL PASS' if not bad else '%d BAD' % bad)
