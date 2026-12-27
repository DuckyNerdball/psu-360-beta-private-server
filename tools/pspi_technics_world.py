"""A small world for the technics in the game's own code (tools/ppc_emu.py): casters, a rod, creatures, hit areas, lights and sounds are ours, every line of the technics is the program's (added 2026-12-26)."""
import math, os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ppc_emu      # noqa: E402
PE = open(os.path.expanduser('~/psu-work/xex/psu_demo.pe'), 'rb').read(); W = 0xFFFFFFFF; NONE = 0xFFFFFFFFFFFFFFFF
MGR, LISTHEAD, HEAP = 0x50000000, 0x50000484, 0x51000000
OWNER, WEAPON, ENEMY, ROWS, VT, STUB = 0x50100000, 0x50200000, 0x50300000, 0x50400000, 0x50500000, 0x50600000
F = lambda b: struct.unpack('>f', b)[0]


class World:
    def __init__(s, patches=(), me=1):
        E = s.E = ppc_emu.Emu(None); E.wr(0x82000000, PE); s.me = me; s.t = 0; s.at = HEAP; s.blocks = {}; s.areas = {}; s.lights = {}; s.nexta = 1; s.nextl = 1; s.log = []; s.hits = []; s.sounds = []; s.nodes = []; s.casters = {}; s.enemies = []; s.charge = 1; s.lives = {}
        for _, a, v, was, _ in patches:
            b = v if isinstance(v, bytes) else struct.pack('>I', v); o = a - 0x82000000; assert PE[o:o + len(b)] == (was if isinstance(was, bytes) else struct.pack('>I', was)), hex(a); E.wr(a, b)
        E.w(0x828F878C, MGR); E.w(0x828F958C, 0x50010000); E.w(MGR + 0x480, LISTHEAD); E.w(LISTHEAD, LISTHEAD); E.w(LISTHEAD + 4, LISTHEAD)
        h = E.hook; R = lambda i: E.g[i]
        h[0x8219CE10] = lambda e: s.alloc(R(3) & W); h[0x825E97C8] = lambda e: s.free(R(3) & W); h[0x8226A368] = h[0x825E97C8]
        h[0x8222DC10] = lambda e: s.casters.get(R(3) & W, {}).get('ptr', 0); h[0x821C7B58] = lambda e: next((c['weapon'] for c in s.casters.values() if c['armed'] and c['wid'] == R(3) & W), 0)
        h[0x822D9790] = lambda e: s.me; h[0x822342F0] = lambda e: 0; h[0x821BD588] = lambda e: 0; h[0x821BD450] = lambda e: 1; h[0x825EAB98] = lambda e: 0
        h[0x821DA3D0] = lambda e: s.note('load', R(3) & 255) or 1; h[0x821D9EB8] = lambda e: s.note('unload', R(3) & 255) or 1; h[0x821D95C8] = lambda e: 0x60000000 | (R(3) & 255) << 16 | (R(4) & 255) << 8 | R(5) & 255 if s.part(R(3) & 255, R(5) & 255) else 0
        h[0x821D8B30] = lambda e: s.light('charge', None); h[0x821A5018] = lambda e: s.light(R(4) & W, s.where(R(5)))
        h[0x821A5168] = lambda e: s.stop(R(3)); h[0x821A5200] = lambda e: s.shift(R(3), R(4)); h[0x821A51B8] = lambda e: int(R(3) not in s.lights)
        h[0x8218EDB0] = lambda e: s.area(e); h[0x8218D8E0] = lambda e: s.place(R(3) & W, R(5)); h[0x8218D978] = lambda e: s.place(R(3) & W, R(5)); h[0x8218DB20] = lambda e: s.place(R(3) & W, R(5)); h[0x8218D6A8] = h[0x8218D370] = lambda e: 1
        h[0x8218D578] = lambda e: s.switch(R(3) & W, 0); h[0x8218D4B0] = lambda e: s.switch(R(3) & W, 1); h[0x8218D330] = lambda e: s.close(R(3) & W)
        h[0x8218E918] = lambda e: len(s.touch(R(3) & W)); h[0x8218E920] = lambda e: s.touch(R(3) & W)[R(6) & W]; h[0x8218DE40] = lambda e: R(3); h[0x82170230] = lambda e: R(3); h[0x8218DD58] = h[0x8218DD30] = lambda e: 0; h[0x8218D8B8] = lambda e: 0
        for a in (0x823242E8, 0x82324290, 0x82324398, 0x823244E0, 0x82324488, 0x825EA250, 0x825EA350): h[a] = lambda e, a=a: s.sounds.append((s.t, a)) or 0
        h[0x821C8700] = lambda e: s.tip(R(3), R(4)); h[0x821C7CB0] = lambda e: s.node(R(3), R(4)); h[0x8218F1E0] = lambda e: 0; h[0x821D9F58] = lambda e: s.join(R(3) & W); h[0x8218CD50] = h[0x8218CD80] = lambda e: 0
        E.hook = h; s.vt(VT + 0x3000, {o: (lambda e: 0) for o in range(0, 0x80, 4)}); E.w(0x50020000, VT + 0x3000); h[0x82264780] = lambda e: 0x50020000      # the scenery: nothing in the way
        s.vt(VT, {**{o: (lambda e: 0) for o in range(0, 0x400, 4)}, 0x30: lambda e: s.owner_of(R(3))['here'], 0x28: lambda e: e.u(R(3) + 0x30), 0x3C: lambda e: 0, 0x38: lambda e: 0, 0x40: lambda e: 0}); s.vt(VT + 0x1000, {**{o: (lambda e: 0) for o in range(0, 0x200, 4)}, 0x88: lambda e: e.u(R(3) + 0x100), 0x98: lambda e: 3, 0x8C: lambda e: e.u(R(3) + 0x104 + 4 * (R(5) & 3)), 0x168: lambda e: 0})
        s.vt(VT + 0x2000, {**{o: (lambda e: 0) for o in range(0, 0x200, 4)}, 0x34: lambda e: s.vec(R(4), s.foe(R(3))['at']) or 1, 0x40: lambda e: s.vec(R(4), s.foe(R(3))['at']) or 1, 0x28: lambda e: e.u(R(3) + 0x30), 0x2C: lambda e: s.hits.append((s.t, e.u(R(3) + 0x30), R(4) & W, R(5) & W)) or 0, 0x24: lambda e: 0, 0x38: lambda e: s.vec(R(4), s.foe(R(3))['at']) or 1})
    def vt(s, at, f):
        for o, g in f.items(): a = at + 0x800 + 16 * (o // 4); s.E.w(at + o, a); s.E.hook[a] = g
    part = lambda s, number, i: i < 2
    def note(s, *a): s.log.append((s.t,) + a)
    def alloc(s, n): a = s.at; s.at += n + 0x3F & ~0x1F; s.E.wr(a, b'\xEE' * n); s.blocks[a] = n; s.E.wr(a + n, b'\x77' * 16); return a
    def free(s, a): assert a in s.blocks, 'given back twice or never had: %X' % a; n = s.blocks.pop(a); assert s.E.rd(a + n, 16) == b'\x77' * 16, 'written behind the object'; return 0
    def where(s, m): return tuple(F(s.E.rd(m + 12 + 16 * i, 4)) for i in range(3))
    def light(s, what, at):
        i = s.nextl << 32 | 7; s.nextl += 1; s.lights[i] = dict(what=what, at=at, t=s.t, m=None, until=s.t + s.lives[what & 255] if what != 'charge' and what & 255 in s.lives else None); s.note('light', what, at); return i
    def stop(s, i):
        if i in s.lights: s.note('light off', s.lights.pop(i)['what'])
        return 0
    def shift(s, i, m):
        if i in s.lights: s.lights[i]['at'] = s.where(m); s.lights[i]['m'] = struct.unpack('>16f', s.E.rd(m, 64))
        return 0
    def area(s, e):
        i = s.nexta; s.nexta += 1; assert i < 500; s.areas[i] = dict(r=struct.unpack('>d', struct.pack('>Q', e.g[8]))[0], on=0, at=None, t=s.t, moved=s.t); s.note('area', i, round(s.areas[i]['r'], 3)); return i
    def place(s, i, p): assert i in s.areas, 'moves an area it does not have'; s.areas[i]['at'] = tuple(F(s.E.rd(p + 4 * k, 4)) for k in range(3)); return 1
    def switch(s, i, on):
        if i in s.areas: s.areas[i]['on'] = on
        return 1
    def close(s, i):
        if i in s.areas: s.areas.pop(i); s.note('area off', i)
        return 0
    def touch(s, i):
        a = s.areas.get(i); return [x['ptr'] for x in s.enemies if math.dist(a['at'], x['at']) <= a['r'] + x['r']] if a and a['on'] else []
    def owner_of(s, p): return next(c for c in s.casters.values() if c['ptr'] == p & W)
    def foe(s, p): return next(x for x in s.enemies if x['ptr'] == p & W)
    def tip(s, w, out): c = next(c for c in s.casters.values() if c['weapon'] == w & W); s.vec(out, (c['at'][0], c['at'][1] + 12, c['at'][2])); return 1
    def node(s, o, m): c = s.owner_of(o); x, y, z = c['at']; s.E.wr(m, struct.pack('>16f', 1, 0, 0, x, 0, 1, 0, y + 10, 0, 0, 1, z, 0, 0, 0, 1)); return m
    def vec(s, a, v): s.E.wr(a, struct.pack('>3f', *v))
    def join(s, o):
        n = s.alloc(12); E = s.E; last = E.u(LISTHEAD); E.w(n, last); E.w(n + 4, LISTHEAD); E.w(n + 8, o); E.w(last + 4 if last != LISTHEAD else MGR + 0x480, n); E.w(LISTHEAD, n); s.nodes.append(n); return 1
    # ---- people
    def caster(s, gid, at=(0, 0, 0), yaw=0, links=()):
        """links: up to 4 (number, level from 0, the 0x28 bytes of its row as 823E08A8 lays them)"""
        E = s.E; k = len(s.casters); o, w, r = OWNER + 0x2000 * k, WEAPON + 0x1000 * k, ROWS + 0x1000 * k; c = dict(ptr=o, weapon=w, wid=0x1000 + gid, armed=True, here=1, at=at, gid=gid, links=r + 0x800); s.casters[gid] = c
        E.w(o, VT); E.w(o + 0x30, gid); E.w(o + 0x1C, 0x10000); E.w(o + 0x32C, 0); E.w(w, VT + 0x1000); E.w(w + 0x24, gid); E.w(w + 0x30, c['wid']); E.wr(w + 0x34, bytes([1, 0x18, 0, 0])); E.w(w + 0x100, r + 0x800)
        for b, (n, lv, row) in enumerate(links): E.wr(r + 0x40 * b, row); E.w(w + 0x104 + 4 * b, r + 0x40 * b); E.wr(r + 0x800 + 2 * b, bytes([n, lv]))
        s.stand(gid, at, yaw); return c
    def stand(s, gid, at, yaw=None):
        c = s.casters[gid]; c['at'] = at; x, y, z = at; s.E.wr(c['ptr'] + 0x54, struct.pack('>16f', 1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z, 0, 0, 0, 1))
        if yaw is not None: s.E.w(c['ptr'] + 0x124, yaw)
    def state(s, gid, n): s.E.w(s.casters[gid]['ptr'] + 0x214, n, 1)
    def enemy(s, i, at, r=2.): p = ENEMY + 0x400 * len(s.enemies); s.E.w(p, VT + 0x2000); s.E.w(p + 0x30, 0x400 + i); s.E.w(p + 0x1C, 0x40000); s.enemies.append(dict(id=0x400 + i, ptr=p, at=at, r=r)); return s.enemies[-1]
    # ---- time
    def cast(s, gid, button=0): return s.E.call(0x821D5610, s.casters[gid]['weapon'], button) & 255
    def objects(s): return [s.E.u(n + 8) for n in s.nodes]
    def tick(s):
        E = s.E; s.t += 1
        for i in [i for i, l in s.lights.items() if l['until'] == s.t]: s.lights.pop(i)
        for n in list(s.nodes):
            o = E.u(n + 8); E.call(E.u(E.u(o) + 4), o)
            if E.call(E.u(E.u(o) + 8), o) & 255: s.drop(n)
    def drop(s, n):
        E = s.E; o = E.u(n + 8); a, b = E.u(n), E.u(n + 4); E.w(a + 4 if a != LISTHEAD else MGR + 0x480, b); E.w(b, a); s.nodes.remove(n); s.free(n); E.call(E.u(E.u(o)), o, 1)
    def clear(s):
        """the block goes away: the manager throws all of them out"""
        for n in list(s.nodes): s.drop(n)
    def clean(s): return not s.nodes and not s.areas and not s.blocks and not s.lights


def row(entry, r1c, f, st, tgt, plus1, words, pp): return entry + bytes(r1c) + bytes([f, st, tgt, plus1]) + struct.pack('>5hh', *words, pp)


def game_rows():
    """{number: (entry, [three tiers' rows])} of the installed game's six files, only read"""
    import pc_items as P; out = {}
    for f in P.read_nbl(os.path.join(P.DATA, 'ga_ItemParam.nbl')):
        if f.name.startswith('itemTechParam_0'):
            d = bytes(f.d); u = lambda o: struct.unpack_from('>I', d, o)[0]; r = u(8); t, k, a, p = [u(r + 4 * j) for j in range(4)]; e = int(f.name[14:16])
            for x in range(k):
                en = d[a + 20 * x:a + 20 * x + 20]; q = [d[p + 32 * (x * t + y):][:32] for y in range(t)]; out[(e - 1) * 10 + x + 1] = [en + z[0x1C:0x20] + bytes([z[0xF], z[0x18], z[0], z[1]]) + z[2:12] + z[0x16:0x18] for z in q]
    return out
