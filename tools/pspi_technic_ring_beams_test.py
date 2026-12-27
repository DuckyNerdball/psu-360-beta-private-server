"""Foverse and Nagrants (ring_beams.py) in the game's own code over their whole life (added 2026-12-26). usage: python -u -X utf8 pspi_technic_ring_beams_test.py"""
import sys, math, random; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pspi_technics_world import *; import pspi_technic_ring_beams as R      # noqa: E702, E402
ROWS_, bad = R.rows(), 0; T = 2 * math.pi / 65536
FO = [((1092, 0, 400, 600, 0), 1), ((910, 0, 500, 1200, 0), 2), ((728, 0, 600, 1800, 0), 3)]; NA = [((16000, 333, 750, 26, 0), 3), ((20000, 417, 750, 23, 0), 3), ((23000, 500, 750, 19, 0), 3)]
FE = bytes.fromhex('06300000') + bytes(8) + b'\xff' * 8; NE = bytes.fromhex('06100000') + struct.pack('>2h', 0, 1700) + bytes(4) + b'\xff' * 8


def ok(name, good, x=''):
    global bad; bad += not good
    if not good: print('BAD', name, x)


def fov(t): return row(FE, (0, 1, 0x16, 5), 0, 0, 1, FO[t][1], FO[t][0], 20)
def nag(t): return row(NE, (0, 1, 0x16, 5), 0, 0, 10, NA[t][1], NA[t][0], 36)
def world(patches=ROWS_, me=1): w = World(patches, me); w.lives = {}; w.part = lambda n, i: i < 2; return w
def lives(w, n): w.lives = {1: 60} if n == 5 else {0: 90, 1: 105}


def ring(t, yaw, walk, foes, ticks, start):
    """Infinity's rule (08A93710, 08A93948, 08A93A80) at 60 a second: the hits as (tick, creature), when each ball goes and when all ends"""
    (sp, _, r, life, _), n = FO[t]; r /= 100; ang = yaw & 0xFFFF; balls = [dict(m=set(), h=10) for _ in range(n)]; out, gone = [], []
    for k in range(start + 1, ticks):
        life -= 1
        if life <= 0: return out, gone, k
        old, ang = ang, ang + sp & 0xFFFF; x, y, z = walk(k); alive = 0
        for i, b in enumerate(balls):
            if b['h'] <= 0: continue
            alive += 1
            if ang < old: b['m'].clear()
            a = (ang + i * (65536 // n)) * T; p = (x + 15 * math.cos(a), y + 10, z - 15 * math.sin(a))
            for f in foes:
                if f['id'] not in b['m'] and math.dist(p, f['at']) <= r + f['r']:
                    b['m'].add(f['id']); out.append((k, f['id'])); b['h'] -= 1
                    if not b['h']: gone.append(k)
                    break
        if not alive: return out, gone, k
    return out, gone, None


def begun(w): return next((x[0] for x in w.log if x[1] == 'area'), None)


# ---- Foverse beside Infinity's rule
random.seed(5)
for case in range(9):
    t = case % 3; yaw = random.randrange(65536); w = world(); lives(w, 5); go = (random.uniform(-.3, .3), random.uniform(-.3, .3)); w.caster(1, (0, 0, 0), yaw, [(5, 10 * t, fov(t))])
    for i in range(8): a, d = random.random() * 6.28, random.uniform(5, 32); w.enemy(i, (d * math.cos(a), random.uniform(4, 14), d * math.sin(a)), 1.5)
    walk = lambda k: (go[0] * (k % 200), 0, go[1] * (k % 200)); ok('cast', w.cast(1) == 1); far = 0
    while w.nodes and w.t < 2000:
        w.stand(1, walk(w.t + 1)); w.tick()
        if begun(w) and w.t > begun(w) and w.lights:
            l = next((l for l in w.lights.values() if l['what'] != 'charge' and l['what'] & 255 == 0), None); c = walk(w.t)
            if l and l['m']:
                far = max(far, math.dist(l['at'], (c[0], 10, c[2])))
    s = begun(w); want, gone, end = ring(t, yaw, walk, w.enemies, 5000, s); got = [(k, i) for k, i, _, _ in w.hits]
    ok('Foverse tier %d: hits' % (t + 1), got == want, (got[:6], want[:6])); ok('a ball goes after ten', [x[0] for x in w.log if x[1] == 'area off'][:len(gone)] == gone); ends = max(x[0] for x in w.log if x[1] in ('light off',)); ok('the end', ends == end, (ends, end)); ok('the lights go with the caster', far < .01, far)
    ok('named as button and weapon', all(g == 1 and n == 0x1001 for _, _, g, n in w.hits)); ok('all given back', w.clean(), (w.areas, w.blocks, w.lights)); print('Foverse tier', t + 1, 'hits', len(got), 'as Infinity', got == want, 'started', s, 'ended', end)


# ---- Nagrants: where the beams are
def beams(t, yaw, at, ticks):
    (reach, sp, r, k, _), n = NA[t]; reach /= 100; sp /= 100; k /= 100; a = yaw * T; c, s = math.cos(a), math.sin(a); turn = lambda v: (c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2]); f = turn((0, 0, 17)); p0 = (at[0] + f[0], at[1] + 10, at[2] + f[2]); g = turn((0, 0, reach)); aim = tuple(p + q for p, q in zip(p0, g)); out = []
    for v in ((-5, 4, .4), (0, 5, .4), (5, 4, .4)):
        n_ = math.hypot(*v); d = turn([x / n_ for x in v]); p = p0; path = []
        for _ in range(ticks):
            p = tuple(x + y * sp for x, y in zip(p, d)); path.append(p); q = tuple(x - y for x, y in zip(aim, p)); m = math.hypot(*q) or 1; d = tuple((1 - k) * x + k * y / m for x, y in zip(d, q)); m = math.hypot(*d); d = tuple(x / m for x in d)
        out.append(path)
    return out


for case in range(6):
    t = case % 3; yaw = random.randrange(-32768, 32768); w = world(); lives(w, 49); w.caster(1, (30, 0, -20), yaw, [(49, 10 * t, nag(t))]); a = yaw * T; f = (math.sin(a), math.cos(a))
    for i in range(12): d, side = random.uniform(20, 250), random.uniform(-15, 15); w.enemy(i, (30 + f[0] * d + f[1] * side, random.uniform(4, 16), -20 + f[1] * d - f[0] * side), 3.)
    ok('cast', w.cast(1) == 1); want = None; worst = late = 0; born = {}; there = int(NA[t][0][0] / NA[t][0][1]) - 8
    while w.nodes and w.t < 900:
        w.tick()
        for i, l in w.lights.items():
            if l['what'] != 'charge' and l['what'] & 255 == 1:
                born.setdefault(i, w.t)
                if want is None: want = beams(t, yaw, (30, 0, -20), 200)
                j = sorted(born).index(i); off = math.dist(l['at'], want[j][w.t - born[i]]); worst, late = (max(worst, off), late) if w.t - born[i] < there else (worst, max(late, off))
    b = sorted(born.values()); ok('three, 20 ticks apart', len(b) == 3 and b[1] - b[0] == b[2] - b[1] == 20, b); ok('Nagrants tier %d: the beams\' ways' % (t + 1), worst < .05 and late < 5, (worst, late))      # once there they turn on the spot, where the last bits of a float decide
    exp = []
    for j in range(3):
        m = set()
        for k in range(104):
            hit = [e['id'] for e in w.enemies if e['id'] not in m and math.dist(want[j][k], e['at']) <= 7.5 + 3]; m |= set(hit); exp += [(b[j] + k, e) for e in hit]
    got = [(k, i) for k, i, _, _ in w.hits]; ok('hits: each creature once a beam', sorted(got) == sorted(exp), (sorted(got)[:8], sorted(exp)[:8])); ok('all given back', w.clean(), (w.areas, w.blocks, w.lights))
    print('Nagrants tier', t + 1, 'hits', len(got), 'as reckoned', sorted(got) == sorted(exp), 'beams at', b, 'off by at most %.3f on the way, %.1f at its end' % (worst, late), 'ended', w.t)


# ---- two casters, a second cast, the caster gone
def many(n, make):
    w = world(); lives(w, n); w.caster(1, (0, 0, 0), 0, [(n, 0, make(0)), (n, 0, make(0))]); w.caster(2, (300, 0, 0), 0x4000, [(n, 10, make(1))]); w.enemy(1, (15, 10, 0) if n == 5 else (0, 12, 22), 3); w.enemy(2, (300, 10, 15) if n == 5 else (322, 12, 0), 3); return w


for n, make, name in ((5, fov, 'Foverse'), (49, nag, 'Nagrants')):
    before = bad; one = []
    for g in (1, 2):
        w = many(n, make); w.cast(g)
        while w.nodes and w.t < 2500: w.tick()
        ok('alone', w.clean()); one += [h for h in w.hits]
    w = many(n, make); w.cast(1); w.cast(2)
    while w.nodes and w.t < 2500: w.tick()
    ok(name + ': two at once are as each alone', sorted(w.hits) == sorted(one) and w.clean() and len(w.hits) > 1, (len(w.hits), len(one)))
    w = many(n, make); w.cast(1); [w.tick() for _ in range(100)]; first = w.objects()[0]; w.cast(1, 1); w.tick(); w.tick(); left = first in w.objects()
    ok(name + ': a second cast ' + ('ends the first' if n == 5 else 'leaves the first'), left == (n == 49), left); [w.tick() for _ in range(30)]
    if n == 5: ok('one ring', sum(1 for l in w.lights.values() if l['what'] != 'charge' and l['what'] & 255 == 0) == 1 and len(w.areas) == 1, w.lights)
    w.cast(2); [w.tick() for _ in range(60)]; ok('another\'s cast ends nobody\'s', len(w.objects()) >= 2)
    for how in ('leaves', 'down', 'other map', 'weapon away', 'block cleared', 'block cleared at once', 'other technic on the button'):
        for remote in (0, 1):
            w = many(n, make); w.me = 2 if remote else 1; w.cast(1); w.cast(2); [w.tick() for _ in range(0 if how.endswith('at once') else 45)]; c = w.casters[1]; had = len(w.areas)
            if how == 'leaves': del w.casters[1]
            if how == 'down': w.state(1, 7)
            if how == 'other map': c['here'] = 0
            if how == 'weapon away': c['armed'] = False
            if how.startswith('other technic'): w.E.w(c['links'], 1, 1)
            if how.startswith('block'): w.clear(); [w.tick() for _ in range(2)]; ok('%s %s: nothing stays' % (name, how), not (w.areas or w.blocks or w.nodes) and not [l for l in w.lights.values() if l['until'] is None], (w.areas, w.blocks, w.lights)); continue
            try: [w.tick() for _ in range(3)]
            except KeyError as e: ok('%s %s' % (name, how), False, e); continue
            mine = [o for o in w.objects() if w.E.u(o + 0x50) == 1]; stays = remote and how in ('weapon away', 'other technic on the button'); ok('%s, %s, %s: %s' % (name, how, 'a friend\'s' if remote else 'one\'s own', 'goes on' if stays else 'ends'), bool(mine) == bool(stays), mine)
            ok('the other one goes on', any(w.E.u(o + 0x50) == 2 for o in w.objects()))
            while w.nodes and w.t < 3000: w.tick()
            ok('nothing stays', w.clean(), (how, w.areas, w.blocks, w.lights))
    w = many(n, make); w.E.hook[0x821DA3D0] = lambda e: 0; ok('its files not there', w.cast(1) == 0)
    w = many(n, make); w.E.hook[0x8219CE10] = lambda e: 0; ok('no memory', w.cast(1) == 0 and not w.nodes)
    print('ok ' if bad == before else 'BAD', name, 'two casters, a second cast, the caster gone, block cleared, no files, no memory')
print('ALL PASS' if not bad else '%d BAD' % bad)
