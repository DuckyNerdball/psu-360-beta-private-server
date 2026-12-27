"""More than 36 photon arts (tools/arts_limit.py) in the game's own code (added 2026-12-26): the packets as the server builds them, turned round and taken in by the game (82212840, 82213168; 82212B80, 82213228), the
look-ups, a disk's and a link's answer, the link request, the arts window and the link window, with 0, 1, 36, 37, 60, 61, 128, 182 and 255 arts, beside the unchanged game as far as that goes (36).
About 25 minutes; COUNTS=36,37 (or empty) tests fewer lists.
usage: python -X utf8 tools/arts_limit_test.py [<program>]"""
import os, random, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import arts_limit as A, ppc_emu, unused_weapons as U      # noqa: E401, E402
IMAGE = open(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else U.PROGRAM), 'rb').read(); COUNTS = tuple(int(x) for x in os.environ['COUNTS'].split(',') if x) if 'COUNTS' in os.environ else (0, 1, 36, 37, 60, 61, 128, 182, 255); GID = 0x12345
MASTER, PLAYER, MASTER2, PKT, POOL, HEAP, OUT, OBJ, SORT = 0x50000000, 0x50002000, 0x50004000, 0x50010000, 0x50030000, 0x50100000, 0x50050000, 0x50060000, 0x50070000; bad = 0; W = 0xFFFFFFFF
random.seed(7); ALL = [(4, f, k) for f in range(1, 14) for k in range(7)] + [(5, f, k) for f in range(14, 24) for k in range(12)] + [(6, f, k) for f in range(1, 7) for k in range(10)]; random.shuffle(ALL); ARTS = ALL[:255]


def ok(name, good, x=''):
    global bad; bad += not good
    if not good: print('BAD', name, x)
    return good


def row(i, new=0):
    """an art as the server writes it: the list entry, then its numbers (little-endian u16, u16, u32, 12 head bytes, 12 of pairs, zeros)"""
    t, f, k = ARTS[i]; return struct.pack('<I4B', 1000 + i, t, f, k, (i + new) % 30) + struct.pack('<HHI', 100 + i, 50 + i, 70000 + i) + bytes((i + j) & 0xFF for j in range(12)) + bytes((3 * i + j) & 0xFF for j in range(12)) + bytes(0x30 - 32)


def bag(n):
    m = min(n, 36); b = bytearray(9160); b[0x2D] = m; b[0x10:0x14] = struct.pack('<I', GID)
    for i in range(m): e = row(i); b[0x2C + 0x24 + 8 * i:0x2C + 0x2C + 8 * i] = e[:8]; b[0x1AC0 + 0x30 * i:0x1AF0 + 0x30 * i] = e[8:]
    return bytes(b)


def part(n, start, count, new=0):
    word = count if n <= 36 else count | start << 16 | n << 24; return bytes(0x10) + struct.pack('<I', GID) + bytes(0x18) + struct.pack('<I', word) + b''.join(row(start + i, new) for i in range(count)) + bytes(0x38 * (36 - count))


class Game:
    def __init__(s, changed):
        E = s.E = ppc_emu.Emu(None); s.changed = changed; E.wr(0x82000000, IMAGE); s.asked = []; s.at = HEAP
        if changed:
            for _, a, v, _, _ in A.rows(): E.wr(a, v if isinstance(v, bytes) else struct.pack('>I', v))
        E.w(0x828F8744, MASTER); E.w(0x828F8754, MASTER2); E.w(0x828F93C0, PLAYER); E.w(PLAYER + 0x338, GID); E.w(0x82767080, SORT); s.weapons = []
        E.hook[0x825F2B00] = s.pool; E.hook[0x82170F80] = lambda e: e.w(e.g[3] + 0x10, int.from_bytes(e.rd(e.g[3] + 0x10, 4), 'little')) or 0      # the pool; the packet head turned round
        E.hook[0x823DE0D0] = lambda e: 0; E.hook[0x8222D1F0] = lambda e: OBJ; E.hook[0x8224C640] = lambda e: s.weapons.append(e.rd(e.g[4] + 4, 4)) or 0      # links kept inside the list and the weapons in hand: not looked at here
    def pool(s, e):
        n = e.g[4] & W; s.asked.append(n); a = s.at; e.wr(a, b'\xEE' * (n + 64)); s.at += n + 64 + 0x1000 & ~0xFFF; return a
    def take(s, turn, handler, b):
        s.E.wr(PKT, b + b'\xAA' * 0x40); s.E.call(turn, PKT); s.E.call(handler, PKT); ok('nothing behind the packet is touched', s.E.rd(PKT + len(b), 0x40) == b'\xAA' * 0x40, hex(turn))
    def bag(s, n): s.take(0x82212840, 0x82213168, bag(n))
    def parts(s, n, first=36):
        for i in range(first, n, 36): s.take(0x82212B80, 0x82213228, part(n, i, min(36, n - i)))
    def look(s): s.E.call(0x823DD460, PLAYER + 0x5C4, s.E.u(MASTER + 0x90))      # the player's list on the block, as 0A06 does (821CCC38)
    def list(s): E = s.E; a, n = E.u(PLAYER + 0x5C8), E.u(PLAYER + 0x5C5, 1); return n, [E.rd(a + 8 * i, 8) for i in range(n)]
    def rows(s, n): r = s.E.u(MASTER + 0x98); return [s.E.rd(r + 0x30 * i, 0x30) for i in range(n)]


REF, SEEN = ppc_emu.Emu(None), {}; REF.wr(0x82000000, IMAGE)


def want(i, new=0):
    """(list entry, numbers) as the unchanged game turns them round (822123D0)"""
    if (i, new) not in SEEN: e = row(i, new); REF.wr(PKT, e[8:]); REF.call(0x822123D0, PKT, ARTS[i][0]); SEEN[i, new] = struct.pack('>I', 1000 + i) + e[4:8], REF.rd(PKT, 0x30)
    return SEEN[i, new]


def filled(changed, n): g = Game(changed); g.bag(n); g.parts(n); g.look(); return g


def window(g, fn, *args):
    """a list window filled: the places it lists, in its order, with their page; its stack before and after"""
    E, got = g.E, []; base = 0x7018D000; E.wr(base - 0x2000, bytes(0x2000)); E.wr(base, b'\x5A' * 0x100); E.wr(OBJ, bytes(0x400)); vt = OBJ + 0x200; E.w(OBJ, vt); E.w(vt + 0xE4, 0x50090000); E.w(vt + 0xD0, 0x50090010); E.w(vt + 0x98, 0x50090020)
    E.w(OBJ + 0x14, OBJ + 0x100); E.w(OBJ + 0x114, OBJ); E.hook[0x50090000] = lambda e: got.append((e.u(e.g[4] + 0x18), e.u(e.g[4] + 0x61, 1))) or 0; E.hook[0x50090010] = lambda e: 1; E.hook[0x50090020] = lambda e: g.kind
    for a, v in {0x8226CDA0: 1, 0x822D9790: 1, 0x8222DC10: PLAYER, 0x822C3CA8: 1, 0x821C7A60: 1, 0x8228AF28: 1, 0x821C7B58: OBJ, 0x821C7BD0: OBJ + 0x300, 0x823DEA50: 1}.items(): E.hook[a] = lambda e, v=v: v
    E.wr(OBJ + 0x300, bytes([1, g.family, 0, 0])); E.wr(SORT, bytes(0x4000)); keep = list(range(0x60000000, 0x60000012)); E.g[14:32] = keep; r = E.call(fn, OBJ, *args)
    ok('window: its registers and the stack above it are as before', E.g[14:32] == keep and E.rd(base, 0x100) == b'\x5A' * 0x100 and r == 1, (hex(fn), r)); return got


order = lambda ids: sorted(ids, key=lambda i: ARTS[i])
for n in COUNTS:
    before = bad; g = filled(True, n); E = g.E; have, L = g.list()
    ok('%d arts: the list' % n, have == n and L == [want(i)[0] for i in range(n)], have); ok('%d arts: their numbers' % n, g.rows(n) == [want(i)[1] for i in range(n)]); ok('the pool: what is asked', g.asked[:3] == [0x11B4, 0x10E0, 0x3000], g.asked)
    b, r = E.u(MASTER + 0x90), E.u(MASTER + 0x98); ok('nothing behind the block and the rows', E.rd(b + 0x11B4, 64) == E.rd(r + 0x3000, 64) == b'\xEE' * 64)
    ok('room for 255', E.u(PLAYER + 0x5C7, 1) == 255); at = E.u(PLAYER + 0x5C8)
    ok('an art by its place', all(E.call(0x823DCB30, PLAYER + 0x5C4, i) & W == at + 8 * i for i in range(n)) and E.call(0x823DCB30, PLAYER + 0x5C4, n) & W == 0)
    ok('the place of an art', [E.call(0x823DCB58, PLAYER + 0x5C4, at + 8 * i) for i in range(n)] == list(range(n))); E.wr(OUT, bytes([0, 0, 0, 0, 9, 9, 9, 0]))
    ok('an art nobody knows', E.call(0x823DCB58, PLAYER + 0x5C4, OUT) == 0x100 and E.call(0x821CCD88, OUT) & W == 0)
    ok('its numbers', all(E.call(0x821CCD88, at + 8 * i) & W == r + 0x30 * i for i in range(n)))
    disk = lambda t, f, k: bytes([t, f, k, 0]) if t != 5 else bytes([5, f - 13, k - 1 & 0xFF, 0])
    known = [E.wr(OUT, disk(*ARTS[i])) or E.call(0x823DDE98, PLAYER + 0x5C4, OUT) & 0xFF for i in range(255) if ARTS[i][0] != 5 or ARTS[i][2]]
    ok('is this disk known', known == [int(i < n) for i in range(255) if ARTS[i][0] != 5 or ARTS[i][2]], known[:40]); E.call(0x823DD668, b, 7, n); ok('the counts after an item changes', (E.u(b, 1), E.u(b + 1, 1)) == (7, n)); E.w(b, 0, 1)
    # one art's new level, in its part only
    for p in {0, n // 2, n - 1} if n else ():
        s = p // 36 * 36; g.weapons.clear(); g.take(0x82212B80, 0x82213228, part(n, s, min(36, n - s), 5)); ok('0A0B again for place %d' % p, g.list()[1][p] == want(p, 5)[0] and g.rows(n)[p] == want(p)[1] and len(g.weapons) == min(36, n - s))
    g = filled(True, n); E = g.E; g.kind, g.family = 0, 1
    got = window(g, 0x82291828, OUT); ok('%d arts: the arts window lists each once, by kind of weapon, on its page' % n, [p for p, _ in got] == order(range(n)) and all(t == ARTS[p][0] - 4 for p, t in got), got[:5])
    for kind, t, fs in ((0, 4, range(1, 14)), (1, 5, range(14, 24)), (3, 6, (24,))):
        for f in fs if n in (37, 182, 255) else list(fs)[:2]:
            g.kind, g.family = kind, f; got = [p for p, _ in window(g, 0x822919E0, OUT, 0, 0)]; ok('%d arts: the link window of weapon %d' % (n, f), got == order([i for i in range(n) if ARTS[i][0] == t and (t == 6 or ARTS[i][1] == f)]), got[:5])
    # the unchanged game beside it
    if n <= 36:
        o = filled(False, n); ok('the same as the unchanged game: list, numbers', o.list() == g.list() and o.rows(n) == g.rows(n)); ok('the unchanged pool', o.asked[:3] == [0x9B4, 0x10E0, 0x6C0]); o.kind, o.family = 0, 1; ok('the same window', window(o, 0x82291828, OUT) == window(g, 0x82291828, OUT))
        for f in range(1, 14): o.family = g.family = f; g.kind = 0; ok('the same link window', window(o, 0x822919E0, OUT, 0, 0) == window(g, 0x822919E0, OUT, 0, 0))
    print('ok ' if bad == before else 'BAD', n, 'arts: taken in, found, listed, linked')


def learn(changed, n, place):
    """a disk's answer 0105 action 7: (did the game take it, the count, the entry at the place, its numbers)"""
    g = filled(changed, min(n, 36 if not changed else 255)); E = g.E; t, f, k = 4, 1, 6
    for a, v in {0x822334A8: 1, 0x821C7B58: OBJ, 0x821C7BD0: OUT, 0x8224BA70: 0, 0x821C7A60: 1, 0x822C5EC0: 0, 0x823242E8: 0, 0x821BD450: 1, 0x82233AE8: 0}.items(): E.hook[a] = lambda e, v=v: v
    E.wr(OUT, bytes([t, f, k, 2])); e = struct.pack('>I4B', 0, t, f, k, 2) + bytes([place & 0xFF]) * 0x30; E.wr(PKT, bytes(0x34) + bytes([3, 7, place, 4]) + bytes(4) + bytes(8) + e[8:]); before = E.rd(E.u(PLAYER + 0x5C8), 8 * 256)
    r = E.call(0x82237668, PLAYER, PKT) & 0xFF; at = E.u(PLAYER + 0x5C8); after = E.rd(at, 8 * 256); return r, E.u(PLAYER + 0x5C5, 1), after[8 * place + 4:8 * place + 7] == bytes([t, f, k]), after[:8 * place] == before[:8 * place] and after[8 * place + 8:8 * n] == before[8 * place + 8:8 * n]


before = bad
for n in (0, 1, 35, 36, 37, 60, 127, 128, 200, 254): ok('a disk learned as art %d' % (n + 1), learn(True, n, n) == (1, n + 1, True, True), learn(True, n, n))
ok('place 255 is none', learn(True, 200, 255)[0] == 0); ok('as the unchanged game to the 36th', all(learn(True, n, n) == learn(False, n, n) for n in (0, 1, 20, 35))); ok('the unchanged game refuses the 37th', learn(False, 36, 36)[0] == 0)
ok('one given up for another', learn(True, 255, 200) == (1, 255, True, True), learn(True, 255, 200)); print('ok ' if bad == before else 'BAD', 'learning from a disk')


KEPT = {}


def kept(changed, n):
    """one filled list for tests that only read it"""
    if (changed, n) not in KEPT: KEPT[changed, n] = filled(changed, n)
    g = KEPT[changed, n]; g.E.hook = {k: v for k, v in g.E.hook.items() if k in (0x825F2B00, 0x82170F80, 0x823DE0D0, 0x8222D1F0, 0x8224C640)}; return g


def link(changed, n, place):
    """a link's answer 0105 action 3: what the weapon is given"""
    g = kept(changed, n); E = g.E; got = []; E.wr(OBJ, bytes(0x400)); E.w(OBJ, OBJ + 0x200); E.w(OBJ + 0x320, 0x50090000); E.hook[0x50090000] = lambda e: got.append((e.g[4] & W, e.g[5] & W)) or 1; E.hook[0x821C7B58] = lambda e: OBJ; E.hook[0x8227BF78] = lambda e: 0
    E.wr(PKT, bytes(0x34) + bytes([3, 3, place, 1]) + bytes(8)); r = E.call(0x822371F8, PLAYER, PKT) & 0xFF; at = E.u(PLAYER + 0x5C8); return r, [((a - at) // 8 if a else None, b) for a, b in got]


before = bad
for n in (1, 36, 37, 128, 182, 255):
    for p in {0, n // 2, n - 1}: ok('link place %d of %d' % (p, n), link(True, n, p) == (1, [(p, 1)]), link(True, n, p))
    ok('0xFF is none', link(True, n, 255) == (0, []))
    ok('a place past the end', link(True, n, min(n, 254)) == (1, [(None, 1)]) if n < 255 else True)
ok('as the unchanged game', all(link(True, 36, p) == link(False, 36, p) for p in range(36)) and link(False, 36, 255) == (0, []))


def ask(changed, n, place):
    """the game's own link request (82242A58): the place it sends, or none"""
    g = kept(changed, n); E = g.E; got = []; E.wr(OBJ, bytes(0x400)); E.w(OBJ, OBJ + 0x200); E.w(OBJ + 0x2A8, 0x50090000); E.hook[0x50090000] = lambda e: 1; E.hook[0x82233948] = lambda e: 0; E.hook[0x8224B358] = lambda e: OBJ; E.hook[0x82246510] = lambda e: got.append(e.g[5] & W) or 1
    E.call(0x82242A58, PLAYER, 3, place, 1); return got


for n in (1, 36, 37, 182, 255): ok('the link asked for', [ask(True, n, p) for p in range(0, 255, 7)] == [[p] if p < n else [] for p in range(0, 255, 7)])
ok('as the unchanged game', [ask(True, 36, p) for p in range(40)] == [ask(False, 36, p) for p in range(40)]); print('ok ' if bad == before else 'BAD', 'linking')

# a friend in the same block whose game lacks the rows: of this player he holds 0 arts, as always (0A04), and hears links by place
def friend(changed, place):
    g = kept(changed, 0); E = g.E; got = []; E.wr(OBJ, bytes(0x400)); E.w(OBJ, OBJ + 0x200); E.w(OBJ + 0x320, 0x50090000); E.hook[0x50090000] = lambda e: got.append((e.g[4] & W, e.g[5] & W)) or 1; E.hook[0x821C7B58] = lambda e: OBJ; E.hook[0x8227BF78] = lambda e: 0
    E.wr(PKT, bytes(0x34) + bytes([3, 3, place, 1]) + bytes(8)); return E.call(0x822371F8, PLAYER, PKT) & 0xFF, got


before = bad; ok('a friend without the rows hears of places to 127 what he always hears', all(friend(False, p) == friend(False, 0) == (1, [(0, 1)]) for p in range(128))); ok('from 128 on nothing is linked, as for 0xFF', all(friend(False, p) == (0, []) for p in range(128, 256)))
ok('a friend with them hears the same for every place', all(friend(True, p) == friend(False, 0) for p in range(255))); print('ok ' if bad == before else 'BAD', 'a friend without the rows')

# packets that don't fit are left alone; a game without the rows leaves the parts alone
before = bad; g = filled(True, 182); L = g.list(); R = g.rows(182)
for word, why in ((37 | 182 << 24, 'more than 36 rows'), (36 | 170 << 16 | 182 << 24, 'past the end'), (0 | 36 << 16 | 182 << 24, 'no rows')):
    p = bytearray(part(182, 0, 36, 9)); p[0x2C:0x30] = struct.pack('<I', word); g.take(0x82212B80, 0x82213228, bytes(p)); ok(why, g.list() == L and g.rows(182) == R)
p = bytearray(part(182, 36, 36, 9)); p[0x10:0x14] = struct.pack('<I', GID + 1); g.take(0x82212B80, 0x82213228, bytes(p)); ok("another player's", g.list() == L)
g.E.w(0x828F93C0, 0); g.take(0x82212B80, 0x82213228, part(182, 36, 36, 9)); ok('before the player stands there', g.E.rd(g.E.u(MASTER + 0x90) + 0x9B4 + 8 * 40, 8) == want(40, 9)[0]); g.E.w(0x828F93C0, PLAYER)
o = Game(False); o.bag(182); o.look(); L = o.list(); R = o.rows(36); o.parts(182, 0); ok('a game without the rows: 36 arts, the parts left alone', o.list() == L and o.rows(36) == R and L[0] == 36 and L[1] == [want(i)[0] for i in range(36)])
g = filled(True, 182); g.bag(20); g.look(); ok('a new bag with fewer', g.list() == (20, [want(i)[0] for i in range(20)])); print('ok ' if bad == before else 'BAD', 'odd packets, a game without the rows, a second bag')
print('ALL PASS' if not bad else '%d BAD' % bad)
