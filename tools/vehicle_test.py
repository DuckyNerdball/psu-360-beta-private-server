"""The beta's own vehicle code on our server's messages (added 2026-12-28; dev tool, reads only). The program runs in tools/ppc_emu.py: everything of the vehicles, their manager and the maths is the game's; the engine around them (camera, sound,
effects, drawing, other bodies) answers nothing, and the ground is the ring's real collision.ynr. 1: the ten messages the game sends, laid out as sheets/packets.json has them, and what the beta's own offline server answers beside what
ours answered (vehiclebot.py keep:): after the game's byte turning they have to be the same. 2: our bytes make the vehicles (822753D0, 8226E590), seat the player, start the engine. 3: the airboard drives: it hovers, runs, turns where the
stick points, slides along walls, stands still again, lets its rider off, and in another player's game it goes where the messages say. usage: python -X utf8 tools/vehicle_test.py <DATA folder> <kept.json> [--lap: a whole round of the ring, some
five minutes] [--wrong: the engine's message is not answered, 3 has to fail]
[--bike=<ss_vehicle_bike.nbl>: the land bike with that file instead, kept.json from the bike's mission: top speed, turning, walls, stopping, speed-ups and what a player whose own file is Sega's sees; added 2026-12-28; --part=ride | walls | stop: one of its three]"""
import collections, json, math, os, random, re, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, ppc_emu, quests360 as Q3, unused_weapons as U      # noqa: E401, E402
DATA, KEPT = sys.argv[1], json.load(open(sys.argv[2])); LAP, WRONG = '--lap' in sys.argv, '--wrong' in sys.argv; BIKE = next((a[7:] for a in sys.argv if a.startswith('--bike=')), None); KIND_ = 0 if BIKE else 4; MAP, SPOT, TURN = 800, (-470., 0., -260.), 0x4000      # vehicle_test_mission.py's first board
IMG = open(os.path.expanduser(U.PROGRAM), 'rb').read(); f4 = lambda *v: struct.pack('>%df' % len(v), *v); bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:600])); bad.extend([] if good else [what])


# ---- the stage
OWN = [(0x8215B900, 0x82160000), (0x8226E000, 0x82278700), (0x823C4300, 0x823C6400), (0x8221DC00, 0x8221DC98), (0x82606000, 0x82608200), (0x825B3000, 0x825B3500), (0x825F6500, 0x825F6A00), (0x8263A000, 0x8263ADA8), (0x8263ED60, 0x8263EF80),
       (0x82183D80, 0x82183E00), (0x8218F160, 0x8218F700), (0x82128B00, 0x82128B40), (0x82153150, 0x82153170), (0x825B2180, 0x825B21A0), (0x821E3240, 0x821E3250), (0x822C37F0, 0x822C3800), (0x821F29F8, 0x821F2A00), (0x8221AC00, 0x8221B400),
       (0x82170F80, 0x82171100), (0x82212D18, 0x82212D80), (0x8220C2F0, 0x8220C360), (0x82205700, 0x82205C80), (0x82219490, 0x82219520), (0x82331DA0, 0x82331E40), (0x82118E68, 0x82118E98)]
class Hooks(dict):
    """a function outside OWN is the engine's: answered with 0"""
    def __init__(s): super().__init__(); s.known = {}
    def __contains__(s, pc):
        if dict.__contains__(s, pc): return True
        if pc not in s.known: s.known[pc] = not any(a <= pc < b for a, b in OWN)
        return s.known[pc]
    def __getitem__(s, pc): return dict.__getitem__(s, pc) if dict.__contains__(s, pc) else lambda e: 0
E = ppc_emu.Emu(None); E.hook = H = Hooks(); E.wr(0x82000000, IMG); heap = [0x60000000]; F = lambda a, n=1: struct.unpack('>%df' % n, E.rd(a, 4 * n))
def alloc(e): a = heap[0]; n = e.g[3] & 0xFFFFFF; heap[0] += (n + 0x4F) & ~0xF; E.wr(a, bytes(n)); return a
def copy(e): e.wr(e.g[3], e.rd(e.g[4], e.g[5] & 0xFFFFFFFF)); return e.g[3]
def power(e): e.fr[1] = math.pow(e.fr[1], e.fr[2])
def tangent(e): e.fr[1] = math.tan(e.fr[1])
H.update({0x8219CE10: alloc, 0x8226A328: alloc, 0x82639F90: copy, 0x8263ADA8: power, 0x8263B7F8: tangent, 0x8263AA80: lambda e: random.getrandbits(15)}); random.seed(1)
E.wr(0x828E8248, f4(*[float(i % 5 == 0) for i in range(16)]))      # the matrix that turns nothing, made at the program's start
SENT = []; H[0x8220C148] = H[0x8220C1F8] = lambda e: SENT.append(e.rd(e.g[3], e.u(e.g[3])))
ME, LOC = [0], 0x61E00000; H[0x822D9790] = lambda e: ME[0]; H[0x8211E6F0] = lambda e: LOC; E.wr(LOC, bytes(0x40)); [E.wr(LOC + o, struct.pack('>IHH', 0, MAP, 0)) for o in (4, 0xC)]
BY = {}; now = [0]
def make(e): now[0] = e.g[3] & 0xFFFFFFFF; return False
def base(e):      # the engine's base class gives it its number and lets it be found by it
    o = e.g[3] & 0xFFFFFFFF; BY[0xEF0 + now[0]] = o; E.w(o + 0x30, 0xEF0 + now[0]); return o
H[0x8226E590] = make; H[0x82226EE8] = base; H[0x8226A318] = lambda e: e.w((e.g[3] & 0xFFFFFFFF) + 0x1C, e.u((e.g[3] & 0xFFFFFFFF) + 0x1C) | e.g[4] & 0xFFFFFFFF); H[0x8226B4F8] = lambda e: BY.get(e.g[3] & 0xFFFFFFFF, 0)
SW = {0x07: 0x8221AF80, 0x08: 0x8221AFD0, 0x09: 0x82212D18, 0x0A: 0x8221B028, 0x0B: 0x8221B0C0, 0x0C: 0x8221B1E0, 0x0F: 0x82212D18, 0x10: 0x8221B2F0}      # xex/swaps.tsv
HA = {0x07: 0x82274550, 0x08: 0x822745A8, 0x09: 0x822745E0, 0x0A: 0x82274718, 0x0B: 0x822748A8, 0x0C: 0x822756D0, 0x0F: 0x82274AC8, 0x10: 0x82274F20}; BUF = 0x61D00000      # 8201B320 on
def turned(b): E.wr(BUF, b); E.call(SW[b[5]], BUF); return E.rd(BUF, len(b))
def hear(h): b = bytes.fromhex(h) if isinstance(h, str) else h; turned(b); E.call(HA[b[5]], BUF)
def wire(sub, body): return struct.pack('<I', 0x2C + len(body)) + bytes([0x12, sub, 3, 0]) + bytes(0x24) + body

# ---- 1: the messages. The game's senders, our reading of them, the offline server's answers beside ours
P = 0x61000000; E.wr(P, f4(100., 5., -30.) + bytes(4) + struct.pack('>3i', 0, TURN, 0)); rows = {r['cmd']: r for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'packets.json'), encoding='utf-8'))['rows'] if r['server'] == 'game' and r['cmd'][:2] in ('0F', '12')}
def said(f, *a): del SENT[:]; E.call(f, *a); return SENT[-1]
C2S = {0x0F00: 0x822058A0, 0x0F01: 0x82212D18, 0x0F02: 0x82205A00, 0x0F04: 0x82219498, 0x0F05: 0x82331DA8, 0x0F06: 0x82331DA8, 0x0F08: 0x82212D18}
def read(cmd, p):
    """a message of the game's as it goes over the line (its own byte turning), read with the sheet's row"""
    E.wr(BUF, p); E.call(C2S[int(cmd, 16)], BUF); b = E.rd(BUF, len(p)); r = rows[cmd]; f = {'u8': '<B', 'u16': '<H', 'u32': '<I', 'f32': '<f'}
    return dict({x['name']: struct.unpack_from(f[x['type']], b, x['off'])[0] for x in r['fields'] if x['type'] in f}, size=len(p) == r['size'] and p[4:6].hex().upper() == cmd)
say = [('0F00', (0x82274228, 4, 2, MAP, P, P + 0x10, 0, 0), dict(Id=0xEF2, X=100, Y=5, Z=-30, Turn=TURN, Map=MAP, Number=2, Kind=4)), ('0F01', (0x822742B8, 3), dict(Id=0xEF3)), ('0F02', (0x82274308, 1, 0xEF0, 0), dict(Who=1, Id=0xEF0, Seat=0, Off=0)),
       ('0F02', (0x82274350, 1, 0xEF0, 0, 7), dict(Who=1, Id=0xEF0, Seat=0, Off=1, Hurt=7)), ('0F04', (0x822743A0, 1, 0xEF0), dict(Who=1, Id=0xEF0)), ('0F05', (0x822743F0, 0xEF0, MAP), dict(Id=0xEF0, Map=MAP)), ('0F06', (0x82274440, 0xEF0), dict(Id=0xEF0)),
       ('0F08', (0x82274480, 0xEF0, 1), dict(Id=0xEF0, Count=1))]
wrong = []
for cmd, call, want in say:
    got = read(cmd, said(*call))
    if not got['size'] or any(got[k] != v for k, v in want.items()): wrong.append((cmd, got, want))
ok('%d messages the game writes, read by the sheet\'s rows' % len(say), not wrong, wrong)
OFF, ROOM, SAID = 0x62000000, 0x62010000, []; E.w(ROOM, 0x62020000); E.w(0x62020044, 0x82700000); H[0x82700000] = lambda e: SAID.append(e.rd(e.g[4], e.u(e.g[4]))); E.call(0x823C59E0, OFF)
def server(f, p, lid, *more): b = bytearray(p); struct.pack_into('>H', b, 8, lid); E.wr(0x62030000, bytes(b)); del SAID[:]; E.call(f, OFF, ROOM, 0x62030000, *more); return SAID[-1] if SAID else b''
E.wr(P, f4(*SPOT)); body = lambda b: b[0x2C:].hex()
server(0x823C4E30, said(0x82274228, KIND_, 0, MAP, P, P + 0x10, 0, 0), 0); E.wr(0x62040000, bytes(0x200)); E.call(0x823C4AE8, OFF, 0x62040000); table = E.rd(0x6204002C, 0x3C); ours = turned(bytes.fromhex(KEPT['table'])); ok('a vehicle\'s row in the table (1207)', table == ours[0x2C:0x68], (table.hex(), ours[0x2C:0x68].hex()))
same = lambda name, a, k: ok(name, len(a) == 0x3C and body(a)[:28] == body(turned(bytes.fromhex(KEPT[k])))[:28], (body(a), body(turned(bytes.fromhex(KEPT[k])))))
# 120A ends with its field +38: 823C5078 never writes +3A (what lay on the stack goes out) and 82274718 never reads it
same('getting on (120A)', server(0x823C5078, said(0x82274308, 0, 0xEF0, 0), 0), 'on'); same('the seat is taken: no', server(0x823C5078, said(0x82274308, 1, 0xEF0, 0), 1), 'no')
mv = bytes.fromhex(KEPT['moves'][0]); t = turned(mv); q = bytearray(0x54); q[0:8] = struct.pack('>I4B', 0x54, 0xF, 3, 2, 0); q[0x2C:0x4E] = t[0x2C:0x4E]; q[0x50] = t[0x52]; a = server(0x823C5238, q, 0); ok('driving (120B)', body(a)[:78] == body(t)[:78], (body(a), body(t)))      # up to its last field, +52
same('getting off', server(0x823C5078, said(0x82274350, 0, 0xEF0, 0, 0), 0), 'off'); b = turned(bytes.fromhex(KEPT['back'][1])); fresh = server(0x823C4F90, said(0x822742B8, 0), 0), server(0x823C4E30, said(0x82274228, KIND_, 0, MAP, P, P + 0x10, 0, 0), 0)
ok('away and made anew (1209, 1208)', body(fresh[0]) == body(turned(bytes.fromhex(KEPT['back'][0]))) and body(fresh[1]) == body(b), (body(fresh[1]), body(b)))

# ---- 2: the vehicles come to life
def ground(f):
    d, r = f.d, f.root(); nv, nt = struct.unpack_from('>I', d, r)[0], struct.unpack_from('>I', d, r + 8)[0]; v = np.frombuffer(d, '>f4', nv * 3, f.p(r + 4)).reshape(nv, 3).astype(float); t = np.frombuffer(d, '>u2', nt * 8, f.p(r + 12)).reshape(nt, 8).astype(np.int64)
    return v[t[:, :3]], t[:, 4] << 16 | t[:, 5]      # three corners; what may run on it (bit 0 land vehicles, 0x20000 the floater)
TRI, KIND = ground(Q3.package(open(next(p for p in (os.path.join(DATA, s, 'xf_sn_sd%04d_00.nbl' % MAP) for s in ('Scene', 'Scene2')) if os.path.exists(p)), 'rb').read())['collision.ynr']); LO, HI = TRI.min(1), TRI.max(1)
def ray(p, d, mask):
    """the first of the ring's triangles that p to p + d meets, of the kind asked for: (place, normal, kind)"""
    p, d = np.array(p), np.array(d); a, b = np.minimum(p, p + d) - .01, np.maximum(p, p + d) + .01; best = None
    for i in np.where((KIND & mask != 0) & (LO <= b).all(1) & (HI >= a).all(1))[0]:
        v0, v1, v2 = TRI[i]; e1, e2 = v1 - v0, v2 - v0; h = np.cross(d, e2); det = e1 @ h
        if abs(det) < 1e-9: continue
        s = p - v0; u = s @ h / det; c = np.cross(s, e1); v = d @ c / det; w = e2 @ c / det
        if -1e-6 <= u <= 1 + 1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6 and 0 <= w <= 1 and (best is None or w < best[0]): n = np.cross(e1, e2); n = n / np.linalg.norm(n); best = w, p + w * d, n if n @ d < 0 else -n, int(KIND[i])
    return best and best[1:]
WORLD, HIT = 0x61F00000, 0x61F00200; E.w(WORLD, WORLD + 0x100); E.w(WORLD + 0x104, 0x82700010); H[0x82264780] = lambda e: WORLD
def cast(e):
    r = ray(F(e.g[4], 3), F(e.g[5], 3), e.g[6] & 0xFFFFFFFF)
    if r is None: return 0
    E.wr(HIT, f4(*r[0]) + f4(*r[1]) + bytes(8) + struct.pack('>I', r[2])); return HIT
H[0x82700010] = cast
a = nbl.read(os.path.join(DATA, 'Object', 'ss_vehicle_airboard.nbl')); f = next(x for x in a['files'] if x['name'] == 'vehicle_airboard_param.ynr'); d = a['body'][f['pos']:f['pos'] + f['size']]; E.wr(0x61C00000, d); E.w(0x828F7454, 0x61C00000 + struct.unpack('>I', d[8:12])[0])      # what 8215BAF8 leaves
def bike_sheet(path): a = nbl.read(path); f = next(x for x in a['files'] if x['name'] == 'vehicle_bike_param.ynr'); d = a['body'][f['pos']:f['pos'] + f['size']]; E.wr(0x61C10000, d); E.w(0x828F7464, 0x61C10000 + struct.unpack('>I', d[8:12])[0]); return struct.unpack('>f', d[0x44:0x48])[0]      # and 8215C690's
if BIKE: top_ = bike_sheet(BIKE)
E.call(0x82276120); M = E.u(0x828F965C); hear(KEPT['table']); E.call(0x822753D0, M + 4); there = {i: F(o + 0x114, 3) + (E.u(o + 0x124),) for i, o in BY.items()}
ok('our table makes %d vehicles, each in its place' % len(BY), len(BY) == 6 and there[0xEF0] == SPOT + (TURN,) and all(E.u(o + 0x1F0) == KIND_ and E.u(o + 0x1FC) for o in BY.values()), there)
PL, told = 0x61A00000, []; E.wr(PL + 0x1000, b''.join(struct.pack('>I', 0x82700400 + 4 * i) for i in range(0x100))); E.w(PL, PL + 0x1000); [H.__setitem__(0x82700400 + 4 * i, (lambda i: lambda e: told.append((4 * i, [e.g[k] & 0xFFFFFFFF for k in range(4, 8)])) or 0)(i)) for i in range(0x100)]
H[0x8222DC10] = lambda e: PL if e.g[3] & 0xFFFFFFFF == 0 else 0      # player 0: only what the vehicle tells it is kept
E.w(PL + 0x1C, 0x800); V = BY[0xEF0]; BODY = E.u(V + 0x1FC); SUB = V + 0x19C; hear(KEPT['on']); ok('our answer seats the player: it is told vehicle, "on", seat', [t for t in told if t[0] == 0x200] == [(0x200, [0xEF0, 0, 0, 0])], told)


# ---- 3: the ride. Each frame: the manager's step, what the pad code hands over (82245FA8: go 0 or 1, the stick), the vehicle's step
def answer():
    """our server's answers (LobbyVehicles.cs) to what the game says"""
    said_ = SENT[:]; del SENT[:]
    for p in said_:
        i = struct.unpack('>I', p[0x2C:0x30])[0]
        if p[5] == 7 and not WRONG: hear(wire(0xF, struct.pack('<I', i) + p[0x30:0x34]))
        if p[5] == 3: hear(wire(0xB, struct.pack('>I', i) + struct.pack('<6f', *struct.unpack('>6f', p[0x30:0x48])) + struct.pack('<3H', *struct.unpack('>3H', p[0x48:0x4E])) + struct.pack('<HHBB', 100, 10, p[0x50], 0)))
        if p[5] == 2: hear(wire(0xA, struct.pack('<IIBBBBHH', *struct.unpack('>II', p[0x2C:0x34]), p[0x34], p[0x35], 0, 0, 100, 0)))
    return said_
def frame(go=0., stick=0.):
    E.call(0x822753D0, M + 4); r = answer()
    if ME[0] == 0:
        if go: E.call(E.u(E.u(SUB) + 0xC), SUB, fargs=(go,))
        E.wr(P + 0x100, f4(stick, 0.)); E.call(E.u(E.u(SUB) + 0x10), SUB, P + 0x100, E.u(V + 0x124), fargs=(0.,))
    E.call(E.u(E.u(V) + 4), V); return r + answer()
at = lambda: F(V + 0x114, 3); speed = lambda: math.hypot(*F(BODY + 0x138, 3)[::2]); turn = lambda: ((E.u(V + 0x124) + 0x8000) % 0x10000 - 0x8000) * 360 / 65536
WAY = [(137, -191), (380, -520), (651, -863), (966, -1120), (1309, -1291), (1509, -1577), (1394, -1891), (1109, -2049), (651, -2106), (251, -2106), (-149, -2077), (-606, -2091), (-863, -2177), (-1091, -2391), (-1520, -2400), (-1891, -2291), (-2291, -1949), (-2086, -1663), (-2086, -1349), (-2206, -1006), (-1949, -749),
       (-1749, -463), (-1463, -177), (-1234, 109), (-949, 251), (-720, 94), (-520, -149), (-291, -177)]
if BIKE:
    PART = next((a[7:] for a in sys.argv if a.startswith('--part=')), 'ride walls stop'); WALLS = [i for i in range(len(TRI)) if KIND[i] & 0x10 and abs((lambda n: n[1] / (np.linalg.norm(n) or 1))(np.cross(TRI[i][1] - TRI[i][0], TRI[i][2] - TRI[i][0]))) < .3]; ALL = TRI, KIND, LO, HI
    def through(p, q):
        """does the way of the bike's middle from p to q pass a wall that stands (the walls its own feelers ask for, kind bit 10)?"""
        global TRI, KIND, LO, HI
        TRI, KIND, LO, HI = ALL[0][WALLS], ALL[1][WALLS], ALL[2][WALLS], ALL[3][WALLS]; r = ray((p[0], p[1] + 8, p[2]), (q[0] - p[0], q[1] - p[1], q[2] - p[2]), 0x10); TRI, KIND, LO, HI = ALL; return r is not None
    floor = lambda p: ray((p[0], p[1] + 40, p[2]), (0, -200, 0), 1) is not None
    def fresh():
        """a new bike in its place with player 0 on it"""
        global V, BODY, SUB
        hear(KEPT['off']); hear(KEPT['back'][0]); BY.pop(0xEF0, None); E.call(0x822753D0, M + 4); hear(KEPT['back'][1]); E.call(0x822753D0, M + 4); V = BY[0xEF0]; BODY = E.u(V + 0x1FC); SUB = V + 0x19C; hear(KEPT['on']); E.call(E.u(E.u(V) + 4), V); SENT.clear()
    def put(x, z, deg): y = ray((x, 200, z), (0, -400, 0), 1)[0][1]; E.wr(V + 0x114, f4(x, y + 10, z)); E.w(V + 0x124, int(deg * 65536 / 360) & 0xFFFFFFFF); E.wr(BODY + 0x138, f4(0, 0, 0))
    want = top_ * 2.7778; fresh(); [frame(1.) for _ in range(150)]; top = speed(); ok('the bike\'s own sheet says %g, the airboard\'s %g: it runs %.0f units a second (%.0f expected)' % (top_, F(E.u(0x828F7454) - struct.unpack('>I', E.rd(0x61C00008, 4))[0] + 0x44)[0], top, want), abs(top / want - 1) < .03, top)
    fresh(); [frame(1.) for _ in range(60)]; h = turn(); [frame(1., 1.) for _ in range(45)]; r = turn() - h; ok('it turns: %.0f degrees in 0.75 s at full speed' % r, r < -8, r)
    for boost in (False, True) if 'ride' in PART else ():
        fresh(); k = n = air = hits = low = 0; q = at(); most = 0; log = []
        while k < len(WAY) and n < 60 * 130:
            if boost and not E.u(V + 0x234) & 0x20: E.call(0x822708C0, V)      # one speed-up after the other
            p = at(); e = (math.atan2(WAY[k][0] - p[0], WAY[k][1] - p[2]) - math.radians(turn()) + math.pi) % (2 * math.pi) - math.pi
            for m in frame(1. if abs(e) < (.5 if boost else .9) else 0., max(-1., min(1., -(e * 1.6 - F(BODY + 0x158)[0]) * 1.6))): log.append((n, m))
            n += 1; q = at(); most = max(most, speed()); hits += through(p, q); air += not floor(q); k += math.hypot(WAY[k][0] - q[0], WAY[k][1] - q[2]) < max(90, speed() * .75)
        ok('%sa round of the ring in %.0f s, up to %.0f units a second: through no wall, %d frames without ground' % ('speed-ups all the way: ' if boost else '', n / 60, most, air), k == len(WAY) and hits == 0 and air < 40, (k, n, hits, air, at()))
        if not boost: RIDE = [(n_, m) for n_, m in log if m[5] == 3]
    # straight at the walls, as fast as it goes
    bad_ = []; tried = 0; worst = 0
    for x, z in () if 'walls' not in PART else ((-200, -200), (1400, -1650), (300, -2080), (-2250, -2000), (-1300, 0)):
        for deg in range(0, 360, 45):
            for boost in ((True,) if deg % 90 else (False, True)):
                fresh(); put(x, z, deg); out = 0
                for n in range(100):
                    if boost and not E.u(V + 0x234) & 0x20: E.call(0x822708C0, V)
                    p = at(); frame(1.); q = at(); out += through(p, q) or not floor(q)
                tried += 1; worst = max(worst, out)
                if out > 0: bad_.append((x, z, deg, boost, out, tuple(round(v) for v in q)))
    if tried: ok('%d runs straight on against whatever is there: through no wall, never off the ground' % tried, not bad_, (len(bad_), bad_[:6]))
    for boost in (False, True) if 'stop' in PART else ():
        fresh(); [frame(1.) for _ in range(30)]
        if boost: E.call(0x822708C0, V)
        [frame(1.) for _ in range(70 if boost else 110)]; v, p, n = speed(), at(), 0
        while speed() > .05 and n < 1800 or n < 30: frame(); n += 1
        q = at(); [frame() for _ in range(30)]; SENT.clear(); told.clear(); E.call(E.u(E.u(SUB) + 4), SUB, 1, 0, 0); s = answer(); ok('B let go at %.0f: it stands after %.1f s and %.0f units, and A lets the rider off' % (v, n / 60, math.dist(p, q)), n < 1800 and [m[5] for m in s] == [2] and E.u(M + 0x2C) == 0xFFFFFFFF, (n, [m.hex() for m in s]))
    if 'ride' not in PART: print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
    # another player, whose own file is Sega's, sees that ride
    bike_sheet(os.path.join(DATA, 'Object', 'ss_vehicle_bike.nbl')); ME[0] = 1; E.w(PL + 0x1C, 0); fresh(); far = []; i = 0; true = {n: struct.unpack('>3f', m[0x30:0x3C]) for n, m in RIDE}; last = RIDE[0][0]; gap = [b[0] - a[0] for a, b in zip(RIDE, RIDE[1:])]
    for n in range(RIDE[0][0], RIDE[-1][0]):
        if i < len(RIDE) and RIDE[i][0] <= n:
            m = RIDE[i][1]; told_at = struct.unpack('>3f', m[0x30:0x3C]); p = at(); far.append(math.hypot(p[0] - told_at[0], p[2] - told_at[2])) if i > 3 else None; i += 1
            hear(wire(0xB, m[0x2C:0x30] + struct.pack('<6f', *struct.unpack('>6f', m[0x30:0x48])) + struct.pack('<3H', *struct.unpack('>3H', m[0x48:0x4E])) + struct.pack('<HHBB', 100, 10, m[0x50], 0)))
        frame()
    far.sort(); ok('a friend with Sega\'s file sees it within %.0f units as a rule, %.0f at worst, of the place told next (one every %.2f s)' % (far[len(far) // 2], far[-1], sum(gap) / len(gap) / 60), far[len(far) // 2] < 25 and far[-1] < 150, far[-5:])
    print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))

E.call(E.u(E.u(V) + 4), V); sent = [p for _ in range(120) for p in frame(1.)]; x, y, z = at(); top = speed()
ok('two seconds of B: it runs ahead, %.0f units a second, %.0f above the ground' % (top, y - ray((x, y + 50, z), (0, -200, 0), 1)[0][1]), x > SPOT[0] + 100 and abs(z - SPOT[2]) < 5 and 100 < top < 160 and 0 < y - ray((x, y + 50, z), (0, -200, 0), 1)[0][1] < 25, (x, y, z, top))
ok('it tells the server where it is, %d times' % sum(p[5] == 3 for p in sent), 2 <= sum(p[5] == 3 for p in sent) <= 10 and all(p[4] == 0xF for p in sent), [p[4:6].hex() for p in sent])
h = turn(); [frame(1., 1.) for _ in range(60)]; r = turn() - h; [frame(1., -1.) for _ in range(100)]; l = turn() - h - r; ok('stick right %.0f degrees, then left %.0f' % (r, l), r < -20 and l > 5, (r, l))
del told[:]; E.call(E.u(E.u(SUB) + 4), SUB, 1, 0, 0); ok('A while it runs: it lets nobody off', not SENT and not told, SENT); del SENT[:]
n = 0
while speed() > .05 and n < 900 or n < 60: frame(); n += 1
ok('B let go: it stands after %.1f s' % (n / 60), n < 900, speed()); [frame() for _ in range(30)]; got = E.call(E.u(E.u(SUB) + 4), SUB, 1, 0, 0); s = answer()
ok('A then: it asks to get off (0F02), our answer puts the player down', got & 0xFF == 1 and [p[5] for p in s] == [2] and s[0][0x35] == 1 and (0x200, [0xEF0, 0, 0, 0]) in told and E.u(M + 0x2C) == 0xFFFFFFFF, (got, [p.hex() for p in s], told)); frame(); ok('and nobody is on it', E.u(V + 0x1F4) in (0, 1), E.u(V + 0x1F4))
# HP 0: the board breaks. The rider is put on the ground below it, the server hears it (0F04), and a new board with all its HP comes (1209, 1208)
hear(KEPT['on']); [frame() for _ in range(5)]; del told[:]; k = bytearray(bytes.fromhex(KEPT['moves'][0])); k[0x30:0x3C] = struct.pack('<3f', *at()); struct.pack_into('<H', k, 0x4E, 0); del SENT[:]; hear(bytes(k)); s = SENT[:]; down = [t[1] for t in told if t[0] == 0x200]
ok('HP 0: the rider is thrown off onto the ground (way 2) and the server is told', [p[5] for p in s] == [4] and len(down) == 1 and down[0][0] == 0xEF0 and down[0][2] == 2 and E.u(M + 0x28 + 0x38, 2) == 0, ([p.hex() for p in s], told)); del SENT[:]
hear(KEPT['thrown']); [frame() for _ in range(5)]; hear(KEPT['back'][0]); BY.pop(0xEF0); E.call(0x822753D0, M + 4); hear(KEPT['back'][1]); E.call(0x822753D0, M + 4); V = BY.get(0xEF0, 0); BODY = E.u(V + 0x1FC); SUB = V + 0x19C; del told[:]; hear(KEPT['on'])
ok('a new board with 100 HP stands in its place, and can be ridden', V and at() == SPOT and E.u(M + 0x28 + 0x38, 2) == 100 and (0x200, [0xEF0, 0, 0, 0]) in told, (at(), told)); E.call(E.u(E.u(V) + 4), V); x = at()[0]; [frame(1.) for _ in range(60)]; ok('and it runs', at()[0] > x + 40, at())
# a speed-up on the way (object type 57 with effect 2, as Karen's Rescue has them): what the vehicle's step does when it touches one (8226ECB8)
SPEED = 0x61B80000; E.wr(SPEED + 0x800, bytes.fromhex('0302000000000000' + 'ff' * 16)); E.w(SPEED + 0x1E8, SPEED + 0x800); is_one = E.call(0x82118E68, SPEED) & 0xFF; before = speed(); E.call(0x822708C0, V); fast = 0; n = 0
while E.u(V + 0x234) & 0x20 and n < 900: frame(1.); n += 1; fast = max(fast, speed())
ok('a speed-up: from %.0f to %.0f units a second, for %.1f s' % (before, fast, n / 60), is_one == 1 and 1.8 < fast / before < 2.2 and 60 < n < 600, (is_one, before, fast, n)); hear(KEPT['off']); frame()
ME[0] = 1; E.w(PL + 0x1C, 0); hear(KEPT['on'])      # the same in the game of somebody else, who sees player 0 ride
for k in KEPT['moves']: hear(k); [frame() for _ in range(30)]
want = struct.unpack_from('<3f', bytes.fromhex(KEPT['moves'][-1]), 0x30); [frame() for _ in range(90)]; x, y, z = at(); ok('another player\'s game shows it where our messages say, %.0f units off' % math.hypot(x - want[0], z - want[2]), E.u(V + 0x1F4) == 3 and math.hypot(x - want[0], z - want[2]) < 15, ((x, y, z), want, E.u(V + 0x1F4)))

if LAP:
    ME[0] = 0; E.w(PL + 0x1C, 0x800); hear(KEPT['off']); hear(KEPT['back'][0]); BY.pop(0xEF0); E.call(0x822753D0, M + 4); hear(KEPT['back'][1]); E.call(0x822753D0, M + 4); V = BY[0xEF0]; BODY = E.u(V + 0x1FC); SUB = V + 0x19C; hear(KEPT['on']); E.call(E.u(E.u(V) + 4), V)
    k = n = air = 0
    while k < len(WAY) and n < 60 * 240:
        p = at(); e = (math.atan2(WAY[k][0] - p[0], WAY[k][1] - p[2]) - math.radians(turn()) + math.pi) % (2 * math.pi) - math.pi; frame(1. if abs(e) < .9 else 0., max(-1., min(1., -(e * 1.6 - F(BODY + 0x158)[0]) * 1.6))); n += 1; air += ray((p[0], p[1] + 30, p[2]), (0, -120, 0), 1) is None; k += math.hypot(WAY[k][0] - p[0], WAY[k][1] - p[2]) < 70
    ok('a whole round of the ring in %.0f s, %d frames off the ground' % (n / 60, air), k == len(WAY) and air < 30, (k, n, at()))
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
