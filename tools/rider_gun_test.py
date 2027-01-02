"""The rider's gun in the beta's own code (added 2026-12-28; dev tool, reads only): the patch of tools/rider_gun_patch.py is laid over the program and run in tools/ppc_emu.py with the game's own checks, target picking, angles and message round it.
Since 2026-12-29 it begins where the player does: the button by the board, the game's own getting on (8223FE90, 82230840), the ride, the shot, getting off and the palette's upkeep, with what the server answers in between. The first ride in the real game showed why:
the bench had put the gun into the rider's hand itself, while the game had put it away.
The second ride (2026-12-30) showed the rest: the game puts the weapons away once more as the server's yes comes (82244898), which this bench had left out, and the player does not stand ready to shoot (mark 2) when they get on.
The same on the memory of that ride: tools/rider_gun_live_test.py.
usage: python -X utf8 tools/rider_gun_test.py [game_patch.json of another version, to see what it does: 0.6.480's fails at the hand]"""
import bisect, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import json, ppc_emu, rider_gun_patch as R, unused_weapons as U      # noqa: E401, E402
IMG = bytearray(open(os.path.expanduser(U.PROGRAM), 'rb').read()); bad = []; V = {k: x['value'] for k, x in R.sheet()['values'].items()}
def ok(what, good, more=''): print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:500])); bad.extend([] if good else [what])
OTHER = [(int(x['address'], 16), bytes.fromhex(x['value'].replace('0x', ''))) for x in json.load(open(sys.argv[1], encoding='utf-8'))['rows'] if x['id'].startswith('rider-gun-')] if sys.argv[1:] else None
ROWS = OTHER or [(a, v if isinstance(v, bytes) else struct.pack('>I', v)) for n, a, v, was, why in R.rows()]; SHOT, STREAM = [next(g for g in R.sheet()['weapons'] if g['stream'] == k) for k in (0, 1)]
def program(patched=True):
    b = bytearray(IMG)
    for a, d in ROWS if patched else (): b[a - 0x82000000:a - 0x82000000 + len(d)] = d
    return bytes(b)
f4 = lambda *v: struct.pack('>%df' % len(v), *v)
STARTS = [struct.unpack_from('>I', IMG, 939008 + k)[0] for k in range(0, 169464, 8)]      # .pdata: where every function begins
def whole(a): k = bisect.bisect_right(STARTS, a) - 1; return STARTS[k], STARTS[k + 1]
OWN = [(at, at + len(d)) for at, d in ROWS if len(d) > 4] + [(0x8263A550, 0x8263B400), (0x82606000, 0x82608200), (0x825B3000, 0x825B3500)] + [whole(a) for a in (0x82240238, 0x82236C10, 0x82233D90, 0x82224B50, 0x82233748, 0x8224B160, 0x82249710, 0x82245DF0, 0x82245A78, 0x8220C2F0, 0x82234CC0, 0x825B6608, 0x82233948, 0x8223E4D8, 0x8230EB90, 0x8263ED60, 0x8263EE38,
                                                                       0x82283F98, 0x82285480, 0x8223FE90, 0x82244898, 0x822443D0, 0x8224B548, 0x82246E70, 0x82230840, 0x82237070, 0x82238868, 0x8224D138, 0x8224E278, 0x8224DF50, 0x8224E160, 0x8224E0E0, 0x8224E3A0, 0x8224E1F0, 0x8224DFA8, 0x8224DDD8, 0x8224DE50, 0x8224DEE0, 0x8224E020, 0x822440D8, 0x82244700, 0x822387B8, 0x82243B10, 0x82243780, 0x822434C8, 0x822434D0, 0x8223A870, 0x822387E8, 0x82249DE8, 0x82249F50, 0x8224A018, 0x822EB988, 0x8223BFD0, 0x821E72D8)]
class Hooks(dict):
    def __init__(s): super().__init__(); s.known = {}
    def __contains__(s, pc):
        if dict.__contains__(s, pc): return True
        if pc not in s.known: s.known[pc] = not any(a <= pc < b for a, b in OWN)
        return s.known[pc]
    def __getitem__(s, pc): return dict.__getitem__(s, pc) if dict.__contains__(s, pc) else lambda e: 0
PL, SENSOR, VEH, ITEM, DATA, MARKS, PAD, VT, BUF, ANIM, BAG, ROW = 0x61000000, 0x61010000, 0x61020000, 0x61030000, 0x61031000, 0x61032000, 0x61033000, 0x61040000, 0x61050000, 0x61080000, 0x61090000, 0x610A0000
class Memory(ppc_emu.Emu):
    """the program's pages as they are asked for"""
    def __init__(s, img): super().__init__(None); s.img = img
    def page(s, p):
        o = p * 0x1000 - 0x82000000
        if p not in s.pg and 0 <= o < len(s.img): s.pg[p] = bytearray(s.img[o:o + 0x1000].ljust(0x1000, b'\0'))
        return ppc_emu.Emu.page(s, p)
PROGRAM = {True: program(), False: program(False)}; GUN_TABLE, MAG_TABLE, BLADE_TABLE = 0x8201879C, 0x8270AC00, VT + 0x800; MAG = 0x117      # MAG: an R-Mag with a machinegun's number
class World:
    """a player and what they wear, right hand and left; state F: on a vehicle already"""
    def __init__(s, kind=4, weapon=0x14, state=0xF, heading=0, may=True, pressed=True, patched=True, near=(), own=(), right=0, hand=1, held=False):
        s.e = e = Memory(PROGRAM[patched]); e.hook = H = Hooks(); s.sent, s.fired, s.layer, s.foot, s.away, s.out, s.sets, s.worn, s.may = [], [], [], [], [], [], {}, {}, may
        e.wr(0x828E8248, f4(*[float(i % 5 == 0) for i in range(16)])); e.wr(0x82714400, struct.pack('>fI', 60., 60)); e.w(0x828F93C0, PL); riding = state in (0xD, 0xF)
        e.w(PL, VT); e.w(PL + 0x30, 7); e.w(PL + 0x338, 0x1234); e.w(PL + 0x394, 0xEF0 if riding else 0xFFFFFFFF); e.w(PL + 0x214, state, 1); e.wr(PL + 0x114, f4(100., 20., -50.)); e.w(PL + 0x124, heading & 0xFFFFFFFF); e.w(PL + 0x264, SENSOR); e.w(PL + 0x26C, MARKS); e.w(PL + 0x6D4, PAD); e.w(PAD + 0x1C, held, 1)
        for o, f in ((0x28, lambda E: 7), (0xE0, lambda E: 5), (0x21C, None), (0x158, lambda E: 1), (0x2A4, None), (0x28C, None), (0x2B0, None), (600, None)): e.w(VT + o, 0x7F001000 + o); H[0x7F001000 + o] = f or (lambda E: 0)
        e.w(PL + 0x6A0, 5); e.w(PL + 0x6A8, VEH); e.w(PL + 0x6AC, 0)
        H[0x8226B4F8] = lambda E: VEH if E.g[3] & 0xFFFFFFFF == 0xEF0 else 0; e.w(VEH + 0x1C, 0x40000); e.w(VEH + 0x1F0, kind); e.w(VEH + 0x19C, VT + 0x400); [e.w(VT + 0x400 + 4 * i, 0x7F000100 + 4 * i) for i in range(8)]; H[0x7F000104] = lambda E: 1; H[0x7F000108] = lambda E: 3 if kind in (0, 3, 4) else 7; H[0x7F000114] = lambda E: s.fired.append('vehicle') or 1
        e.w(PL + 0x2C8, 0); e.w(PL + 0x2CC, PL); e.w(PL + 0x2D0, 7); e.w(PL + 0x2D4, 10 if weapon & 0xFF == 0x17 else 7); H[0x822388B8] = lambda E: hand if E.g[4] == 2 else 0; e.w(PL + 0x234, 2 * hand)
        # what they wear: the item, its table of functions, its place in the bag; the move sets of both
        e.w(PL + 0x1F0 + 8, 0xFFFFFFFF); e.w(PL + 0x1F0 + 0xC, 0xFFFFFFFF); e.w(PL + 0x1F0 + 0x10, 0x2A if state == 0xF else 0xFFFFFFFF); H[0x8230DD70] = lambda E: 1; H[0x8230DFC8] = lambda E: 0; H[0x8230DF98] = lambda E: E.g[3] + 0xE if E.g[3] < 0x40 else E.g[3]
        def ref(n, by): s.sets[n] = s.sets.get(n, 0) + by; s.sets = {k: x for k, x in s.sets.items() if x}
        H[0x8230E770] = lambda E: ref(E.g[4] & 0xFF, 1); H[0x8230E7E0] = lambda E: ref(E.g[4] & 0xFF, -1); s.type = {}
        for h, t in ((0, right), (1, weapon)):
            it = ITEM + 0x400 * h; e.w(it, MAG_TABLE if t == MAG else GUN_TABLE if h and t in (0x13, 0x14, 0x15, 0x16, 0x17) else BLADE_TABLE); e.w(it + 0x30, 0x5000 + h); e.wr(DATA + 0x10 * h, bytes([1, t & 0xFF, 0, 0])); s.type[it] = t
            if t: s.worn[h] = it; e.w(PL + 0x2D8 + 4 * (h + 1), it); e.call(0x8224E1F0, PL + 0x1F0, t & 0xFF)
        hand_of = lambda E: (E.g[3] - ITEM) // 0x400
        for o in range(0, 0x178, 4): e.w(BLADE_TABLE + o, struct.unpack_from('>I', IMG, GUN_TABLE - 0x82000000 + o)[0]); e.w(MAG_TABLE + o, struct.unpack_from('>I', IMG, GUN_TABLE - 0x82000000 + o)[0])
        def fire(E): s.fired.append((E.u(PL + 0x124), E.u(PL + 0x224, 2), E.g[5], E.g[6])); return 1
        H[0x821C7BD0] = lambda E: DATA + 0x10 * hand_of(E); H[0x821C81E8] = hand_of; H[0x821C8218] = lambda E: s.type[E.g[3]] & 0xFF; H[0x821E3650] = fire; H[0x821E3B98] = lambda E: s.may; H[0x821E3740] = lambda E: E.g[5] == 1 and s.type[E.g[3]] == 0x17; H[0x821E32B0] = lambda E: ROW; e.wr(ROW, bytes.fromhex('030003000301000000010000' + '080000004100C903FA048908')); H[0x821E3788] = lambda E: s.fired.append('stream ends') if s.type[E.g[3]] == 0x17 and s.streams() else 0
        H[0x8222D1F0] = lambda E: BAG; H[0x8224C098] = lambda E: 2; H[0x8224C198] = lambda E: ITEM + 0x400 * E.g[4] if s.type.get(ITEM + 0x400 * E.g[4]) else 0; H[0x8227BF78] = lambda E: 3 if E.g[3] in s.worn.values() else 0; H[0x82238BC0] = lambda E: 1; H[0x82243C80] = lambda E: 1; H[0x82243DF8] = lambda E: 1; H[0x8224F308] = lambda E: 1; e.w(PL + 0x724, 0); H[0x8224B358] = lambda E: ITEM + 0x400 * E.g[4]
        H[0x822463F0] = lambda E: s.away.append(E.g[4]) or 1; H[0x82246358] = lambda E: s.out.append(E.g[4]) or 1; H[0x82246DB8] = lambda E: 0
        H[0x8224EC48] = lambda E: pressed; H[0x8223F280] = lambda E: 0 if s.may else 1; H[0x821F9F80] = lambda E: s.layer.append(tuple(E.g[k] & 0xFFFFFFFF for k in (3, 4, 5, 6))); H[0x8230E518] = lambda E: 1; e.w(PL + 0x168, ANIM); [e.w(ANIM + o, 0x61081000 + o * 0x100) for o in (4, 0x1C)]
        H[0x8220C148] = H[0x8220C1F8] = lambda E: s.sent.append(E.rd(E.g[3], E.u(E.g[3]))); H[0x8222DE20] = lambda E: PL; H[0x8223E310] = lambda E: s.foot.append(E.g[4]); H[0x82237C88] = lambda E: 0
        def put(at, l):
            for i, (x, y, z, group, attr) in enumerate(l): q = at + 0x38 * i; e.wr(q, f4(math.dist((x, y, z), (100, 20, -50)))); e.w(q + 4, i + 1); e.w(q + 0x14, 0x9000 + i); e.w(q + 0x18, group); e.w(q + 0x1C, attr); e.wr(q + 0x20, f4(x, y, z))
        e.w(SENSOR + 8, PL); e.w(SENSOR + 0x24, heading & 0xFFFFFFFF); e.wr(SENSOR + 0x28, f4(100., 30., -50.)); near = sorted([*near, *own], key=lambda x: math.dist(x[:3], (100, 20, -50))); e.w(SENSOR + 0xF00, len(near)); put(SENSOR + 0xF08, near)
        reach = 102. if weapon & 0xFF == 0x17 else 155.; H[0x821C8238] = lambda E: E.wr(E.g[4], f4(reach)) or 1; H[0x8224FA90] = H[0x8224FAF0] = H[0x82245FA8] = lambda E: 0
    def streams(s): return s.fired.count('stream ends') < sum(isinstance(f, tuple) for f in s.fired)
    def pad(s): s.e.call(0x82240238, PL); return s
    def ahead(s, yaw, pitch):
        """the game's own way ahead for a heading and a pitch, as the bullet takes it (821C9198)"""
        s.e.w(PL + 0x124, yaw); s.e.w(PL + 0x224, pitch, 2); s.e.call(0x82234CC0, PL, 0x61060000); return struct.unpack('>3f', s.e.rd(0x61060000, 12))
    def hear(s, p): s.e.wr(BUF, p); s.e.call(0x82236C10, BUF); return s
    # the way there and back, as the game goes it
    def answer(s):
        """the server's answers to what was put away: out of the hand, its moves unloaded (8222D3A0)"""
        for i in s.away: s.e.w(PL + 0x2D8 + 4 * (i + 1), 0); s.e.call(0x8224DFA8, PL + 0x1F0, s.type[ITEM + 0x400 * i] & 0xFF); s.worn.pop(i, None)
    def get_on(s): s.e.call(0x8223FE90, PL); s.answer(); s.e.w(PL + 0x214, 0xC, 1); s.e.call(0x82244898, PL, 0xEF0, 0); s.answer(); s.e.w(PL + 0x394, 0xEF0); s.e.w(PL + 0x214, 0xD, 1); s.e.call(0x82230840, PL); s.e.w(PL + 0x214, 0xF, 1); s.e.w(PL + 0x71C, 0); return s
    def get_off(s):
        """off, the riding moves away (010F kind 6), then the palette asks for what it shows"""
        s.e.w(PL + 0x394, 0xFFFFFFFF); s.e.w(PL + 0x214, 1, 1); s.e.call(0x8224E3A0, PL + 0x1F0, 0x2A)
        for h in (0, 1):
            if s.type[ITEM + 0x400 * h]: s.e.call(0x822440D8, PL, h)
        s.e.call(0x82244700, PL); return s
    def frames(s, n):
        """so many frames of a ride as 82242168 has them: the pause runs, the button's marks are cleared, the pad, then the mark is told (0104) and every game plays it (8223A870)"""
        for k in range(n):
            e = s.e; e.w(PL + 0x71C, max(0, e.u(PL + 0x71C) - 1)); e.w(PL + 0x634, e.u(PL + 0x634) & ~0x60); s.pad(); e.w(PL + 0x234, e.u(PL + 0x234) & ~0x60 | e.u(PL + 0x634) & 0x60); e.call(0x8223A870, PL)
        return s
deg = lambda v: ((v & 0xFFFF) + 0x8000 & 0xFFFF) * 360 / 65536 - 180
E9 = (0, 9)      # a creature: group 0, the marks the game gives what can be locked on (8) and struck by itself (1)
ok('without the patch X does nothing on a board', not World(patched=False, own=[(100, 20, 50) + E9]).pad().sent)
w = World(own=[(100, 32, 50) + E9]).pad(); m = w.sent[0] if w.sent else bytes(0x40)
ok('X with a handgun: Sega\'s own message for a shot on the move, 010F kind 1', len(w.sent) == 1 and m[4:6].hex() == '010f' and m[0x34] == 1 and len(m) == 0x40, [x.hex() for x in w.sent])
ok('the target marks are on', w.e.u(MARKS + 9, 1) == 1); ok('the pause: %d frames of 60 a second' % w.e.u(PL + 0x71C), w.e.u(PL + 0x71C) == 60 * SHOT['frames'] // 30); w.pad(); ok('and no second shot in it', len(w.sent) == 1)
wrong = []
for x, y, z in ((100, 32, 50), (180, 32, -10), (20, 32, -10), (100, 80, 40), (100, 5, 40), (200, 60, 0)):
    for head in (0, 0x1000, 0xF000):
        w = World(heading=head, own=[(x, y, z) + E9]).pad(); w.hear(w.sent[0]); back = w.e.u(PL + 0x124) == head and w.e.u(PL + 0x224, 2) == 0; yaw, pitch, *_ = w.fired[0]; fwd = w.ahead(yaw, pitch); d = (x - 100, y - 34, z + 50); n = math.sqrt(sum(c * c for c in d)); dot = sum(a * b / n for a, b in zip(fwd, d))
        row = SHOT['first_aim_row'] + max(0, min(8, round(deg(yaw - head) / 30) + 4)); (dot > .999 and back and w.layer == [(0x61081400 + 0x80, 0x2A * 50 + row, 0, 0), (0x61082C00 + 0xA4, 0x2A * 50 + row, 0, 0)] and not w.foot) or wrong.append((x, y, z, head, dot, back, w.layer, row, deg(yaw)))
ok('18 shots: the bullet leaves for the middle of the target, the heading is given back, the aiming move is the nearest of the nine', not wrong, wrong[:3])
w = World(own=[(100, 32, 50, 0, 8)], near=[(160, 32, 0) + E9, (100, 5, -48, 0x800000, 1)]).pad(); ok('one ahead goes before one a little nearer at the side, and the board itself (marks 1) is nobody', abs(deg(struct.unpack('>I', w.sent[0][0x38:0x3C])[0])) < 1, w.sent[0].hex())
w = World(near=[(100, 32, 0, 0x10000, 9), (110, 32, 20, 0, 1), (180, 32, 0) + E9]).pad(); a = deg(struct.unpack('>I', w.sent[0][0x38:0x3C])[0]); ok('nothing there: the nearest creature round about, not a player or a box (%.0f degrees)' % a, abs(a - math.degrees(math.atan2(80, 50))) < 1, a)
w = World(heading=0x2000, own=[(100, 32, 150) + E9]).pad(); ok('nobody within 150 units: straight ahead', struct.unpack('>2I', w.sent[0][0x38:0x40]) == (0x2000, 0), w.sent[0].hex())
ok('no PP (the gun\'s own check says no): no shot', not World(may=False, own=[(100, 32, 50) + E9]).pad().sent); ok('X not pressed: no shot, but the marks are on', not (w := World(pressed=False)).pad().sent and w.e.u(MARKS + 9, 1) == 1)
other = [(k, t) for k, t in ((4, 0x0F), (4, 0x13), (4, 0x15), (4, MAG), (4, 9), (4, 0), (0, 0x14), (3, 0x14), (0, 0x17)) if (w := World(kind=k, weapon=t, own=[(100, 32, 50) + E9], held=True).frames(3)).sent or w.fired or w.e.u(MARKS + 9, 1)]; ok('any other weapon, a mag that shoots, none, or another vehicle: as ever', not other, other)
w = World(kind=2, own=[(100, 32, 50) + E9]).pad(); ok('the tank fires its own', w.fired == ['vehicle'] and not w.sent, w.fired)
w = World(state=9); p = World(own=[(100, 32, 50) + E9]).pad().sent[0]; w.hear(p); ok('on foot the same message does what it always did (extra move 21)', w.foot == [0x15] and not w.layer and w.fired and w.fired[0][0] == 0, (w.foot, w.layer, w.fired))
# from the button by the board to the palette afterwards
saber = 9; BASE = 0xE
def way(right, weapon, hand=1, kind=4, patched=True, **k):
    w = World(kind=kind, weapon=weapon, right=right, hand=hand, state=1, patched=patched, own=[(100, 32, 50) + E9], **k); before = dict(w.sets); w.get_on(); riding = dict(w.sets); in_hand = w.e.u(PL + 0x2D8 + 8) != 0; w.pad() if not k.get('held') else w.frames(1); shots = len(w.sent); w.get_off(); return w, before, riding, in_hand, shots
for name, t in (('handgun', 0x14), ('machinegun', 0x17)):
    k = dict(held=True) if t == 0x17 else {}; w, before, riding, there, shots = way(0, t, **k); ok('%s: getting on leaves it in the hand' % name, there and not w.away, w.away); ok('  its moves and the riding ones are loaded', riding == {t + BASE: 1, 0x2A: 1}, riding); ok('  and X shoots', shots == 1, shots); ok('  off again: its moves as before, nothing asked for a second time', w.sets == before and not w.out, (w.sets, w.out))
    w, before, riding, there, shots = way(saber, t, **k); ok('%s beside a saber: only the saber goes away, and only it comes back' % name, there and w.away == [0] and w.out == [0] and shots == 1 and riding == {t + BASE: 1, 0x2A: 1}, (w.away, w.out, shots, riding))
    w, before, riding, there, shots = way(saber, t, hand=0, **k); ok('%s worn, but the saber in use: the same (until 2026-12-30 both went)' % name, there and w.away == [0] and shots == 1 and w.e.u(PL + 0x634) & 2 == 2 and riding == {t + BASE: 1, 0x2A: 1}, (w.away, w.out, shots, riding))
    w, before, riding, there, shots = way(0, t, kind=0, **k); ok('%s on a bike: put away' % name, not there and w.away == [1] and not shots, (w.away, shots))
gone = [(hex(t), w.away, shots) for t in (0x13, 0x15, 0x16, MAG) for w, _, r, there, shots in [way(0, t, held=True)] if there or w.away != [1] or shots or r != {0x2A: 1}]; ok('twin handguns, crossbow, card and a mag that shoots by itself: put away', not gone, gone)
# a machinegun's held button
w = World(weapon=0x17, held=True, own=[(180, 32, -10) + E9]).frames(1); ok('held: Sega\'s mark 20h is set, the stream begins, once', w.e.u(PL + 0x234) & 0x60 == 0x20 and len(w.fired) == 1 and w.fired[0][2:] == (1, 0), w.fired)
w.frames(47); ok('48 frames: one stream, and a message each 16, its bullet\'s 8 thirtieths', len(w.fired) == 1 and len(w.sent) == 3, (len(w.fired), len(w.sent)))
w.hear(w.sent[-1]) if w.sent else None; ok('every game lays the machinegun\'s own aiming move and fires no single shot', len(w.fired) == 1 and w.layer and w.layer[0][1] == 0x2A * 50 + STREAM['first_aim_row'] + 6, (w.fired, w.layer))
def points(w, state=0xF):
    """where the stream's own code (821E7354 to 821E7388) turns: its heading at +68 in radians"""
    e = w.e; e.w(PL + 0x214, state, 1); g = e.g; S = 0x610B0000; e.w(S + 0x28, PL); keep = list(g); g[1], g[11], g[31], g[30] = 0x7018D000, PL, S, S + 0x40; stop = []
    e.hook[0x821E738C] = lambda E: stop.append(struct.unpack('>f', E.rd(S + 0x68, 4))[0]) or 0; e.lr = 0xDEAD0000
    try: e.run(0x821E7368, 60)
    except Exception: pass
    e.g = keep; return math.degrees(stop[0]) if stop else None
a = points(w); ok('the stream points at the target (%s degrees)' % a, a is not None and abs(a - math.degrees(math.atan2(80, 40))) < 1, a); ok('on foot where the player looks', points(w, 2) == 0, points(w, 2))
w = World(weapon=0x17, held=True, own=[(180, 32, -10) + E9]).frames(5); w.e.w(PAD + 0x1C, 0, 1); w.frames(2); ok('let go: the mark is off and the stream ends', w.e.u(PL + 0x234) & 0x60 == 0 and w.fired[-1:] == ['stream ends'], w.fired)
w = World(weapon=0x17, held=True, own=[(180, 32, -10) + E9]).frames(5); w.may = False; w.frames(20); ok('out of PP: the mark is off, no message', w.e.u(PL + 0x234) & 0x60 == 0 and len(w.sent) == 1, (len(w.sent), w.fired))
def corner(kind, weapon):
    w = World(kind=kind, weapon=weapon); e = w.e; t = []; e.hook.update({0x8223D288: lambda E: 1, 0x82233D68: lambda E: 0xEF0, 0x82270B90: lambda E: VEH, 0x8226CDA0: lambda E: E.g[5], 0x82286D10: lambda E: t.append((E.g[3], E.g[4])), 0x82615758: lambda E: t.append(('hide', E.g[3], E.g[4])), 0x82615910: lambda E: t.append(('picture', E.g[3], E.g[4]))})
    W_ = 0x61070000
    for k, o in enumerate((0xA8, 0xAC, 0xB0)): e.w(W_ + o, k + 1)
    for o in (0xCC, 0xD0, 0xD4, 0xD8, 0x110, 0x114): e.w(W_ + o, 0x61071000 + o * 16); e.w(0x61071000 + o * 16 + 4, o)
    e.call(0x82283F98, W_); names = dict(t); t.clear(); e.call(0x82285480, W_); return names, sorted(x for x in t if x[1] in (0xCC, 0xD0, 0xD4, 0xD8))
ok('the corner with a handgun: attack, accelerate and get off, as the tank\'s', corner(4, 0x14) == corner(2, 0x14) and corner(4, 0x14)[0] == {1: 10, 2: 11, 3: 5}, corner(4, 0x14)); ok('with a machinegun the same', corner(4, 0x17) == corner(4, 0x14)); ok('without: as ever', corner(4, 9)[0] == {1: 0, 2: 11, 3: 5} == corner(0, 0x14)[0], corner(4, 9))
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
