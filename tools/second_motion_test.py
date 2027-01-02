"""A weapon's motion in the blow or shot, tried in a saved memory of the real game (added 2026-12-30): a character stands there with a weapon in the hand; the program's own code (tools/ppc_emu.py, today's whole patch laid
over) takes that away, gives him ours, moves it picture by picture (821CB728) and works out where its parts are (821F4100). Left out: the console's own functions, locks, pictures.
usage: python -X utf8 tools/second_motion_test.py <saved memory> [<DATA>] [rounds, 300]
       the saved memory with a weapon in the hand: "E:/PSU backups/pspenemies-scratch/live-2239" (idx.json and mem.bin of the running game, 2026-12-25)
       DATA: item files that have the motions in them (release motions2 gone in); without it the game's own files are read and the motions get their names here, which only works while motions2 isn't in them"""
import json, os, random, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import free_space, gen, nbl, patch_check, pc_items as P, ppc_emu, ppc_vmx, second_motion as S, second_motion_patch as M, unused_numbers as N, unused_weapons as U, weapon_effects as W      # noqa: E401, E402
MANAGER, NAMES, NOTE, OURS = 0x828F8740, 0x828F89B8, 0xA0F00000, 0xA0F02000
PACKS, ANOTHER, BOTH, RIGHT, LEFT = 0xA1000000, 0x200000, 0, 1, 2
TWIN = (4, 6, 7, 8, 19)


class World:
    def __init__(s, folder, data, given, on=True):
        s.E = E = ppc_vmx.fit(ppc_emu.Emu(folder)); im = bytearray(patch_check.image().ljust(0x9A0000, b'\0')); s.rows = [r for r in gen.patch_rows() if not r['id'].startswith('weapon-motion-')] + M.rows(on)
        for r in s.rows: b = free_space.value(r); a = int(r['address'], 16) - 0x82000000; im[a:a + len(b)] = b
        for a in range(0, 0x710000, 0x1000): E.wr(0x82000000 + a, bytes(im[a:a + 0x1000]))
        E.wr(0x8297BA00, bytes(im[0x97BA00:0x97D600])); E.stub = (0x826FF5F0, 0x82700240, lambda E, pc: 0)
        for a in (0x825FBD28, 0x825FBD60, 0x825C6978, 0x823F77E8): E.hook[a] = lambda E: E.g[3]
        E.hook[0x825F0568] = lambda E: 0; s.freed = 0; page = E.page      # 82203ED8: a pack nobody uses any more; ours didn't come from the game's memory
        def pack_goes(E): s.freed += 1; return 0
        E.hook[0x82203ED8] = pack_goes
        def guarded(p):
            if not p: raise MemoryError('the program reads at 0 (pc %X)' % E.pc)
            return page(p)
        E.page = guarded; run = E.run; s.spoilt = []; s.own = 0; names = ['r1'] + ['r%d' % i for i in range(14, 32)] + ['f%d' % i for i in range(14, 32)]
        def watched(a, limit):      # every function must give back r1, r14-r31 and f14-f31 as they were (E.call puts them back itself, so it is looked at here); the test's own values stand in them
            if not s.own: E.g[14:32], E.fr[14:32] = [0x5A000000 | i << 8 | i for i in range(14, 32)], [1.5 + i for i in range(14, 32)]
            now = lambda: [E.g[1]] + E.g[14:32] + E.fr[14:32]; before = now(); run(a, limit); bad = [n for n, x, y in zip(names, now(), before) if x != y]
            if bad: s.spoilt.append('%X gives back other registers: %s' % (a, bad))
        E.run = watched; s.m = E.u(MANAGER); s.base = E.u(s.m + 8); s.group = next(k for k in range(0, 18, 3) if any(E.u(s.base + (k + i) * 0xA8, 1) == 2 for i in range(3)))
        there = next(s.at(k) for k in range(3) if E.u(s.at(k), 1) == 2); s.like = E.rd(E.u(E.u(there + 0xC) + 8), 0xC4); s.owner = E.u(there + 0x10); s.packs, s.kept = {}, {}
        s.g = U.Game(data); s.D = U.C.afs_read(s.g.raw[U.AFS])[0]; s.R = N.rows(s.g.param); s.given = given; s.labels = {}; d = M.sheet(); M.build(d, s.labels); M.build(d, s.labels); s.data = int(d['data_address'], 16)

    def at(s, k): return s.base + (s.group + k) * 0xA8
    def model(s, c): c = c[:4] + '%02x' % s.R[c][2] + c[6:]; return (*s.g.model(c), c)
    def lay(s, c):
        """a weapon's pack as the game has it loaded, once"""
        no, piece, code = s.model(c)
        if no in s.packs: return no, piece, code
        E, raw = s.E, S.given(c, s.D[no]) if s.given and c in S.spec() else s.D[no]; q = nbl.part(raw); at = PACKS + len(s.packs) * ANOTHER; pk = at - 0x10000; b = bytearray(q['body'])
        for p in q['ptrs']: struct.pack_into('>I', b, p, struct.unpack_from('>I', b, p)[0] + at)
        E.wr(at, bytes(b)); E.wr(pk, s.like); names, rows, things = pk + 0x4000, pk + 0x1000, pk + 0x2000; t = names
        for i, f in enumerate(q['files']):
            d = at + f['pos']; r = d + E.u(d + 8); E.wr(t, f['name'].encode() + b'\0'); E.wr(rows + i * 0x14, struct.pack('>4IHH', things + i * 0x20, 0, 0, 0, t - names + 1, 0)); t += len(f['name']) + 1
            E.wr(things + i * 0x20, struct.pack('>7I', 0x820B33E4 if f['name'].endswith('.yna') else 0x820B3330, int.from_bytes(f['ident'], 'big'), f['size'], d, r, r, r))
        E.w(pk + 0x5C, rows); E.w(pk + 0x60, names - 1); E.w(pk + 0x70, len(q['files'])); s.packs[no] = pk; return no, piece, code

    def give(s, c, hand, glow=0, beside=False):
        """What the game does when a character takes a weapon (821CC230; the pack has come: 821CBE40). -> its place"""
        E = s.E; keep = [k for k in range(3) if E.u(s.at(k), 1) == 2 and not (beside and {k, hand} == {RIGHT, LEFT})]; [s.away(s.at(k)) for k in keep]      # what he holds is put away first
        no, piece, code = s.lay(c); b = E.u(s.m + 0xC); L = [b + i * 0x14 for i in range(12)]
        if not any(E.u(e + 8) and E.u(e + 0xE, 2) == no for e in L): e = next((e for e in L if not E.u(e + 8)), None) or next(e for e in L if not E.u(e + 0xC, 2)); E.wr(e, bytes(0x14)); E.w(e + 8, s.packs[no]); E.w(e + 0xE, no, 2)
        E.wr(NOTE, struct.pack('>I', s.owner) + bytes.fromhex(code) + struct.pack('>3h', no, piece, hand) + bytes([0xFF, glow])); pl = E.call(0x821CC230, s.m, NOTE, limit=90000000) & 0xFFFFFFFF
        if not pl: raise SystemExit('%s: no place' % c)
        E.w(pl + 0xB, 1, 1)
        if E.u(pl, 1) == 1 and not E.call(0x821CBE40, pl, E.u(pl + 0xC), limit=90000000) & 0xFF: raise SystemExit(c + ': not taken')
        return pl
    def pictures(s, pl, n=1):
        for _ in range(n): s.E.call(0x821CB728, pl, limit=90000000)
    def pose(s, pl, p=0):
        E = s.E; mo = E.u(pl + 0x2C + 4 * p); E.call(0x821F4100, mo, limit=90000000); t = E.u(mo + 0x64); return [struct.unpack('>16f', E.rd(t + 0x40 * i, 64)) for i in range(E.u(E.u(pl + 0x3C + 4 * p) + 0x28))]
    def number(s, pl, p=0): return struct.unpack('>h', s.E.rd(pl + 6 + 2 * p, 2))[0]
    def state(s, pl, p=0): a = s.data + 4 * s.number(pl, p); return (*s.E.rd(a, 2), s.E.u(a + 2, 2))
    def runs(s, pl, p=0):
        """(which motion file runs in the hand by its data, frame, its end, over) or None"""
        E = s.E; mo = E.u(pl + 0x2C + 4 * p); pr = E.u(mo + 0xA8); i = E.u(pr) if pr else 0
        if not i: return None
        f = E.call(0x821F7D88, E.u(i + 4)) & 0xFFFFFFFF; return (E.u(f) if f else 0), E.flt(i + 0x2C), E.flt(i + 0x18), E.u(i + 0x30) >> 16 & 1
    def file(s, pl, name):
        E = s.E; pk = E.u(E.u(pl + 0xC) + 8); E.wr(NOTE + 0x100, name.encode() + b'\0'); return E.call(0x825EC9D8, pk, NOTE + 0x100, 0x594E4D00, 0) & 0xFFFFFFFF
    def use(s, pl, mode=2, code=None):
        E = s.E; E.wr(OURS, bytes(0x200)); E.w(OURS + 0x7C, pl); E.wr(OURS + 0x34, bytes.fromhex(code) if code else E.rd(pl + 0x14, 4)); E.call(s.labels['use'], OURS, mode, limit=90000000)
    def away(s, pl): return s.E.call(0x821CA5E0, pl, limit=90000000) & 0xFF
    def leave(s): s.E.call(0x821CB3C8, s.m, s.E.call(0x8222DC10, s.owner) & 0xFFFFFFFF, s.owner, limit=90000000)
    def drop(s):
        for k in range(3):
            if s.E.u(s.at(k), 1) == 2: s.away(s.at(k))
            if s.E.u(s.at(k), 1): s.E.call(0x821CB048, s.at(k), 1, limit=90000000)
    def known(s): E = s.E; t = E.u(E.u(NAMES)); return sum(E.u(t + 4 * i) != 0 for i in range(0x400))


def part_name(E, pl): return E.rd(E.u(0x82746AB0 + 4 * E.u(pl + 4, 2)), 0x20).split(b'\0')[0].decode()[:-2]


def free_room(E):
    """Free bytes of the program's own memory areas (825FB900): what isn't given back would be missing."""
    out = []
    for area in (0x82934690, 0x8293466C):
        b, last, n = E.u(E.u(area + 0x1C) + 4), E.u(area + 0x20), 0
        while b and b != last: n += E.u(b + 8); b = E.u(b + 4)
        out.append(n)
    return out


def main():
    folder = sys.argv[1].rstrip('/\\') + '/'; data = next((a for a in sys.argv[2:] if not a.isdigit()), None); rounds = int(next((a for a in sys.argv[2:] if a.isdigit()), 300)); bad = []; say = lambda *a: print(*a, flush=True)
    def check(ok, *what):
        if not ok: bad.append(' '.join(map(str, what))); say('   WRONG:', *what)
    w = World(folder, data or P.DATA, not data); E = w.E; spec = S.spec(); far = lambda a, b: max(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q))
    w.drop(); empty = w.known(); room = free_room(E); say('the memory has %d motions known without his weapon' % empty)
    for c, r in spec.items():
        t = int(c[2:4], 16); hand = BOTH if t in TWIN else LEFT if t in (20, 21, 22, 23) else RIGHT; pl = w.give(c, hand); n = E.u(pl + 1, 1); a = r['aoti']; idle, shuts = a['idle'] >= 0, a['after'] >= 0 and a['after'] != a['idle']; line = []
        # u, e and the one for the rest, as the pack has them
        names = sorted({v for v in r['names'].values()}); U_ = [w.file(pl, x) for x in names if x[0] == 'u']; E_ = [w.file(pl, x) for x in names if x[0] == 'e']; rest = [w.file(pl, 'w' + x[1:]) for x in names if x[0] == 'u']
        check(len(U_) == n and all(U_), c, r['name'], 'files', names); check(len(E_) == (n if shuts else 0) and all(E_), c, r['name'], 'closing files'); check(all(bool(x) == idle for x in rest), c, r['name'], 'has a motion at rest' if any(rest) else 'has none at rest')
        w.pictures(pl, 5); still = [w.pose(pl, p) for p in range(n)]; moved = 0.
        for _ in range(3): w.pictures(pl, 7); moved = max(moved, *[far(still[p], w.pose(pl, p)) for p in range(n)])
        check((moved > 1e-3) == idle, c, r['name'], 'at rest it moves by', moved)
        mode = 0 if t == 15 or c == '01110003' else 2 if t < 14 else 1; w.use(pl, {0: 1, 1: 0, 2: 9}[mode], c); check(w.state(pl)[0] == 0, c, r['name'], 'starts at the wrong moment'); w.use(pl, mode, c)
        opened, shut, over, most = None, None, None, 0.
        for k in range(1, 181):
            w.pictures(pl); q = w.runs(pl); most = max(most, *[far(still[p], w.pose(pl, p)) for p in range(n)]) if k % 6 == 0 else most
            if q and q[0] in E_: shut = shut or k
            if q and q[3] and opened is None and q[0] in U_: opened = k
            if q and (idle and q[0] in rest and k > 1 or shuts and shut and q[3]) and over is None: over = k
        check(most > 1e-3, c, r['name'], 'nothing moves in use'); check((shut is not None) == shuts and (not shuts or abs(shut - a['delay'] * 2) <= 1), c, r['name'], 'closes after', shut); check(shuts or idle or over is None, c, r['name'], 'over')
        turns = a['flags'] & 1; check((opened is None) == bool(turns) or idle or shuts, c, r['name'], 'ends' if turns else 'goes on')
        if shuts or idle: check(over is not None, c, r['name'], 'does not come back')
        w.use(pl, mode, c); w.pictures(pl, 2); q = w.runs(pl); check(q and q[0] in U_, c, r['name'], 'no second time')
        if shuts:      # each new blow puts the closing off
            for _ in range(4): w.pictures(pl, 20 if a['delay'] > 12 else 2); w.use(pl, mode, c)
            check(w.runs(pl)[0] in U_ and w.state(pl)[2] == a['delay'] * 2, c, r['name'], 'closes between two blows')
        w.drop(); check(w.known() == empty, c, r['name'], 'leaves', w.known() - empty, 'motions known')
        say('%s %-18s %s: in use moves by %.2f%s%s' % (c, r['name'], 'moves at rest' if idle else 'still at rest', most, ', over and over' if turns else ', %.2f s' % ((opened or 0) / 60), ', closes after %.2f s, shut at %.2f s' % (shut / 60, over / 60) if shuts and shut and over else ', then as at rest' if idle else ''))
    # two weapons with parts of one name at once, one in each hand: each its own motion
    for c, d in (('01110003', '01140702'), ('01130702', None), ('01170602', '010b0503')):
        a = w.give(c, BOTH if c[2:4] == '13' else RIGHT); b = w.give(d, LEFT, beside=True) if d else None
        if b and E.u(a, 1) == 2: w.use(a, 0 if c == '01110003' else 1 if c[2:4] > '0d' else 2, c); w.use(b, 1 if d[2:4] > '0d' else 2, d); w.pictures(a, 3); w.pictures(b, 3); x, y = w.runs(a), w.runs(b); check(x and y and x[0] == w.file(a, next(v for v in spec[c]['names'].values() if v[0] == 'u')) and y[0] == w.file(b, next(v for v in spec[d]['names'].values() if v[0] == 'u')), c, d, 'mix their motions')
        w.drop()
    check(w.known() == empty, 'two at once leave', w.known() - empty)
    # two characters whose weapons have parts of one name and other motions (Tippo Rabna and Robopitch Grenade are both wp_xxx_gr_un_01_07_r): the memory has one character, he stands for both
    one = E.call(0x8222DC10, w.owner) & 0xFFFFFFFF; E.hook[0x8222DC10] = lambda E: one; first = w.owner, w.group
    for c, d in (('01110803', '01110003'), ('01110003', '01110a03'), ('010f0603', '010f0903')):
        a = w.give(c, RIGHT); w.owner, w.group = first[0] + 1, next(k for k in range(0, 18, 3) if E.u(w.base + k * 0xA8 + 0x10) == 0xFFFFFFFF); b = w.give(d, RIGHT); second = w.owner, w.group = w.owner, (b - w.base) // 0xA8 // 3 * 3
        w.use(a, 0 if c != '01110803' else 1, c); w.use(b, 0 if d != '01110a03' else 1, d); w.pictures(a, 4); w.pictures(b, 4); x, y = w.runs(a), w.runs(b); up = lambda pl, c: w.file(pl, next(iter(spec[c]['names'].values())))
        check(x and y and x[0] == up(a, c) and y[0] == up(b, d), c, d, 'mix their motions')
        w.leave(); w.pictures(a, 3); check(w.runs(a)[0] == up(a, c), c, 'loses its motion when the other goes'); w.owner, w.group = first; w.leave(); w.drop(); check(w.known() == empty, c, d, 'leave', w.known() - empty)
    # and two with one name for the motion at rest: each its own, also after it was put away
    called = {(w.g.text('AE', c) or '').strip(): c for c in sorted(w.R, reverse=True)}      # of two with one name the first
    for c, d in (('Rod', 'Helixen'), ('Ryo-Sabed', 'Masamunera'), ('Double Cannon', 'Rappy Tip')):
        if c not in called or d not in called: check(False, c, d, 'not in the game'); continue
        c, d = called[c], called[d]
        a = w.give(c, BOTH if int(c[2:4], 16) in TWIN else RIGHT); w.owner, w.group = second; b = w.give(d, RIGHT); own = lambda pl: w.file(pl, next(n for n in W.listed(w.D[E.u(pl + 2, 2)]) if n.endswith('.ynm') and n[:-4] + '.ynj' in W.listed(w.D[E.u(pl + 2, 2)]) and part_name(E, pl) == n[:-4]))
        for k in range(2):
            w.pictures(a, 3); w.pictures(b, 3); x, y = w.runs(a), w.runs(b); check(x and y and x[0] == own(a) and y[0] == own(b), c, d, 'mix their motions at rest', k)
            if not k: no = b, d; w.away(b); w.give(d, RIGHT)
        w.leave(); w.owner, w.group = first; w.leave(); w.drop(); check(w.known() == empty, c, d, 'leave', w.known() - empty)
    del E.hook[0x8222DC10]
    # the places in the program: what calls whom
    pl = w.give('010b0503', RIGHT); calls = []; note = lambda n, r=0: (lambda E: (calls.append((n, E.g[3] & 0xFFFFFFFF, E.g[4] & 0xFFFFFFFF)), r)[1]); lab = w.labels; weapon = lambda pl, c: (E.wr(OURS, bytes(0x200)), E.w(OURS + 0x7C, pl), E.wr(OURS + 0x34, bytes.fromhex(c)))
    for a, n in ((0x82231118, 'attack'), (0x821E26D8, 'mark'), (0x821E2778, 'trail'), (0x821A5168, 'kill'), (0x821CBA28, 'both ends')): E.hook[a] = note(n)
    E.hook[0x821C87F8] = note('shot', 1); weapon(pl, '010b0503')
    E.g[30], E.g[31] = OURS, 0x12340000; w.own = 1; E.call(lab['begins'], 0x12340000); w.own = 0; check(calls == [('attack', 0x12340000, calls[0][2])] and w.state(pl)[0] == 1, 'the beginning of an attack', calls); calls.clear()
    E.g[30], E.g[31] = 0, 0x12340000; w.own = 1; E.call(lab['begins'], 0x12340000); w.own = 0; check(len(calls) == 1, 'an attack with nothing in the hand', calls); calls.clear(); w.pictures(pl, 120); check(w.state(pl)[0] == 2, 'the claw is shut')
    check(E.u(0x8201873C) == lab['mark'] and E.u(0x820188CC) == lab['shot'] and E.u(0x8201874C) == lab['trail'], 'the tables'); E.call(E.u(0x8201873C), OURS, 0); check(calls[0][:2] == ('mark', OURS) and w.state(pl)[0] == 1, 'a mark', calls); calls.clear()
    E.call(E.u(0x8201874C), OURS); check([x[0] for x in calls] == ['trail'], 'the end of a trail without an effect', calls); calls.clear(); w.drop()
    for glow, kills in ((34, 2), (1, 0), (0, 0), (80, 0)):
        pl = w.give('010b0503', RIGHT, glow); weapon(pl, '010b0503'); E.wr(pl + 0x98, struct.pack('>2Q', 7 << 32 | 1, 8 << 32 | 2)); E.wr(pl + 0x92, bytes([1, 1])); E.call(lab['trail'], OURS); k = [x for x in calls if x[0] == 'kill']
        check(len(k) == kills and all(x[2] == 1 for x in k) and (not kills or E.rd(pl + 0x98, 16) == b'\xff' * 16 and E.rd(pl + 0x92, 2) == bytes(2)), 'the end of a trail, effect', glow, k); calls.clear(); E.wr(pl + 0x98, b'\xff' * 16); w.drop(); calls.clear()
    for glow, shown in ((34, 0), (5, 1), (6, 1), (7, 1)):
        pl = w.give('01040b03', BOTH, glow); E.call(lab['saber'], pl); check([x[0] for x in calls if x[0] == 'both ends'] == ['both ends'] * shown, 'a double saber in the hand, effect', glow, calls); calls.clear(); E.wr(pl + 0x98, b'\xff' * 16); w.drop(); calls.clear()
    pl = w.give('01110803', RIGHT); weapon(pl, '01110803')
    for r5, was, on in ((0, 1, 1), (1, 1, 1), (2, 1, 0), (0, 0, 0)):
        E.wr(w.data + 4 * w.number(pl), bytes([0, 1, 0, 0])); E.hook[0x821C87F8] = note('shot', was); E.call(E.u(0x820188CC), OURS, 0, r5, 0x55); check(w.state(pl)[0] == on and [x[2] for x in calls] == ([0x55] if r5 < 2 else []), 'a shot', r5, was, calls); calls.clear()
    for a in (0x82231118, 0x821E26D8, 0x821E2778, 0x821A5168, 0x821CBA28, 0x821C87F8): del E.hook[a]
    w.drop(); check(w.known() == empty, 'after the places', w.known() - empty)
    # the area is left with a weapon in the hand, in the middle of a motion: the weapons' manager itself ends (821CB5C0)
    for c in ('01110703', '010b0503', '01130602'):
        x = World(folder, data or P.DATA, not data); F = x.E; x.drop(); n0 = x.known(); y = x.give(c, BOTH if c[2:4] == '13' else RIGHT); x.pictures(y, 4); x.use(y, 1 if c[2:4] > '0d' else 2, c); x.pictures(y, 6); F.call(0x821CB5C0, x.m, limit=90000000)
        check(x.known() == n0, c, 'an area is left with it:', x.known() - n0, 'names stay'); w.spoilt += x.spoilt
    # a name still known from before with a file that is gone: the new one counts
    pl = w.give('010b0503', RIGHT); up = next(iter(v for v in spec['010b0503']['names'].values() if v[0] == 'u')); w.drop()
    seen = []; E.hook[0x821F7AA8] = lambda E: (seen.append(E.rd(E.g[4], 8)), 1)[1]; pl = w.give('010b0503', RIGHT); del E.hook[0x821F7AA8]; w.drop()
    for q in seen: E.wr(NOTE + 0x200, q + b'\0'); E.call(0x821F7AA8, 0xBAD0BAD0, NOTE + 0x200)
    pl = w.give('010b0503', RIGHT); w.use(pl, 2, '010b0503'); w.pictures(pl, 3); check(w.runs(pl)[0] == w.file(pl, up), 'an old file of the same name is played', w.runs(pl)); w.drop(); check(w.known() == empty and len(seen) == 2, 'after the old names', w.known() - empty, seen)
    # many rounds: taken, used, put away, taken again, changed, left, in the middle of motions
    random.seed(9); plain = ['01130500', '01010000', '01110100', '01150000', '01040000']; codes = list(spec); done = {}
    blocks = lambda: sum(E.u(w.at(k) + 0x2C + 4 * p) != 0 for k in range(3) for p in range(2)); hold = None
    for i in range(rounds):
        what = random.choice(['give', 'give', 'plain', 'away', 'leave', 'use', 'use', 'use']); done[what] = done.get(what, 0) + 1
        try:
            if what in ('give', 'plain'):
                c = random.choice(codes if what == 'give' else [x for x in plain if x in w.R]); t = int(c[2:4], 16); hand = BOTH if t in TWIN else random.choice((RIGHT, LEFT)) if 0xF < t or t == 11 else RIGHT; hold = (w.give(c, hand), c)
            elif what == 'away' and hold and E.u(hold[0], 1) == 2:
                w.away(hold[0]); 
                if random.random() < .6: hold = (w.give(hold[1], (hold[0] - w.at(0)) // 0xA8), hold[1])
            elif what == 'leave': w.leave(); hold = None
            elif what == 'use' and hold and E.u(hold[0], 1) == 2: [w.use(hold[0], m, hold[1]) for m in (0, 1, 2)]
            for k in range(3):
                if E.u(w.at(k), 1) == 2:
                    w.pictures(w.at(k), random.randrange(1, 40)); [w.pose(w.at(k), p) for p in range(E.u(w.at(k) + 1, 1)) if E.u(w.at(k) + 0x2C + 4 * p)]
            if hold and E.u(hold[0], 1) == 2 and hold[1] not in spec: check(w.state(hold[0])[:2] == (0, 0) and w.runs(hold[0]) is None, 'round', i, hold[1], 'has a motion of the one before')
        except (SystemExit, MemoryError, RuntimeError) as x: check(False, 'round', i, what, hold, x); break
    w.leave(); w.drop()
    check(free_room(E) == room, 'memory not given back', [x - y for x, y in zip(room, free_room(E))]); check(w.known() == empty, 'after the rounds', w.known() - empty, 'motions are left known'); check(all(not E.u(E.u(w.m + 0xC) + i * 0x14 + 0xC, 2) for i in range(12)), 'a pack is still counted as used'); check(blocks() == 0, 'a model is left')
    say('%d rounds %s: %s' % (rounds, done, 'nothing left behind' if not bad else ''))
    check(not w.spoilt, sorted(set(w.spoilt))[:6])
    say('all right' if not bad else '%d WRONG' % len(bad)); [say('  ', b) for b in bad[:40]]; return bool(bad)


if __name__ == '__main__': sys.exit(main())
