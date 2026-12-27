"""The PSP technics in the game's own code (added 2026-12-26): tools/pspi_technics_world.py is a small world (casters, a rod, creatures, hit areas, lights and sounds are ours, every line of the technics is the program's).
1. Every technic the game had, over its whole life, with the rows technics-* and without: hits, areas, lights, places and PP tick by tick the same. 2. Grants, Damgrants, Sabarta, Sazonde and Samegid at three levels:
where they stand, how often and for how long they hit, whom, and that nothing is left behind; also with a caster who walks on, casts again, or is gone, and when the block is left. 3. What a game without the new files and
rows does when another player casts them. usage: python -X utf8 tools/pspi_technics_test.py [old]      (old: 1 too, about ten minutes)"""
import json, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pspi_technics_world import World, game_rows      # noqa: E402
import pspi_technics as T, pspi_technics_code as K      # noqa: E401, E402
P_ = K.rows(); ROWS = {r['name']: r for r in T.wanted_rows()}; bad = 0; sys.stdout.reconfigure(line_buffering=True)
arts = {r['name']: r for r in json.load(open(os.path.join(T.P.SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows'] if r['category'] == 'technic'}
def data(name, tier): t = arts[name]['tiers'][tier]; return bytes.fromhex(t['head'] + t['pairs'])      # what 0A0A brings, as the game reads it
def ok(what, good, x=''):
    global bad; bad += not good; print('ok  ' if good else 'BAD ', what, '' if good else x); return good


def world(patches, casters=1, lives=None):
    w = World(patches); E = w.E; w.lives = {0: 80, 1: 50, 2: 50, 3: 50} if lives is None else lives; E.hook[0x8239E120] = lambda e: (e.g[3] & 0xFFFFF000) + 0x300
    E.hook[0x8263A788] = lambda e: e.fr.__setitem__(1, math.atan2(e.fr[1], e.fr[2])) or 0; E.hook[0x8263B3F8] = lambda e: e.fr.__setitem__(1, math.asin(max(-1, min(1, e.fr[1])))) or 0; return w
def rod(w, gid, at, yaw, links):
    c = w.caster(gid, at, yaw, links); E = w.E; E.w(c['weapon'] + 0x30C, 90, 2); E.w(c['weapon'] + 0x30E, 200, 2); E.wr(c['weapon'] + 0x304, bytes([1, 0x18, 0, 0])); return c


def life(patches, number, tier, row):
    w = world(patches); c = rod(w, 1, (0, 0, 0), 0x1000, [(number, 10 * tier, row)]); [w.enemy(i, (d * .38, 8, d * .92), 4) for i, d in enumerate((12, 25, 45, 80))]; r = w.cast(1); trail = []
    for _ in range(160):
        if not w.nodes: break
        w.tick(); trail.append((tuple(w.E.rd(o + 0x20, 0x90) for o in w.objects()), tuple((i, l['at'], l['m']) for i, l in w.lights.items()), tuple((i, a['at'], a['on']) for i, a in w.areas.items()), w.E.u(c['weapon'] + 0x30C, 2)))
    return r, trail, w.hits, w.log, w.sounds, w.clean()


if 'old' in sys.argv:
    G = game_rows(); n = same = hits = 0; odd = []; mine = {r['number'] for r in ROWS.values()}
    for number in sorted(G):
        if G[number][0][:4] == bytes(4) or number in mine: continue
        for tier in range(3):
            got = []
            for p in ((), P_):
                try: got.append(life(p, number, tier, G[number][tier]))
                except BaseException as e: got.append(type(e).__name__)
            n += 1; same += got[0] == got[1]; hits += len(got[0][2]) if isinstance(got[0], tuple) else 0; odd += [(number, tier)] if isinstance(got[0], str) else []
    ok('the technics the game had: %d of %d lives the same tick by tick with the rows, %d hits in them (not run by this world either way: %s)' % (same, n, hits, odd), same == n)

TICK = 60
def left(w): return bool(w.nodes or w.areas or w.blocks or [x for x in w.lights.values() if x['what'] != 'charge'])      # 'charge': the flash of a shot's start, which burns out by itself (Foie leaves the same)
w = world((), lives={}); G0 = game_rows(); rod(w, 1, (0, 0, 0), 0, [(1, 0, G0[1][0])]); w.cast(1); [w.tick() for _ in range(400) if w.nodes]; ok('Foie, as the game always had it, leaves only that flash', not left(w) and len(w.lights) == 1, (w.lights, w.areas, w.blocks))
ONLY = [a for a in sys.argv[1:] if a in ('places', 'beam', 'cases', 'old_game', 'sounds')]      # one group alone
for name in ('Sabarta', 'Sazonde', 'Samegid', 'Grants') if not ONLY or 'places' in ONLY else ():
    if name not in ROWS: continue
    r = ROWS[name]
    for tier in range(3):
        t = r['tiers'][tier]; w = world(P_, lives={} if r['tiers'][tier].get('lasts') else {0: 80}); yaw = 0x4000; facing = (math.sin(yaw * math.pi / 0x8000), math.cos(yaw * math.pi / 0x8000)); e = bytes.fromhex(r['entry']); up, forward = (struct.unpack_from('>h', e, 4 + 2 * i)[0] / 100 for i in (0, 1)); radius = t['words'][2] / 10; forward = t['words'][0] / 10 or forward      # with a reach and nobody in it: that far ahead
        rod(w, 1, (100, 0, 50), yaw, [(r['number'], 10 * tier, data(name, tier))]); spot = (100 + facing[0] * forward, up, 50 + facing[1] * forward)
        inside = [w.enemy(i, (spot[0] + (radius * .5) * math.cos(i), spot[1], spot[2] + (radius * .5) * math.sin(i)), 1) for i in range(4)]; w.enemy(9, (spot[0] + radius + 6, spot[1], spot[2]), 1); far = w.enemies[-1]
        w.cast(1); ticks = 0; area = None
        while w.nodes and ticks < 700: w.tick(); ticks += 1; area = next((dict(a) for a in w.areas.values() if a['r'] == radius), None) or area
        times = sorted({h[0] for h in w.hits}); per = {x: sum(h[0] == x for h in w.hits) for x in times}; lasts = t.get('lasts'); every = t['plus1'] / 30 * TICK; long_ = t['words'][1] / 100 * TICK if lasts else 0; want = 1 + max(0, math.ceil(long_ / every) - 1) if lasts else 1
        gaps = {b - a for a, b in zip(times, times[1:])}
        ok('%s level %d: radius %.0f, %d hits%s, %d enemies each' % (name, 10 * tier + 1, area['r'], len(times), ' every %.2f s over %.1f s' % (every / TICK, (times[-1] - times[0]) / TICK) if len(times) > 1 else '', max([*per.values(), 0])),
           abs(area['r'] - radius) < .01 and abs(len(times) - want) <= 1 and (not gaps or gaps == {round(every)}) and set(per.values()) == {min(t['targets'], 4)} and not left(w), (area, times, per, want, gaps, w.clean(), len(w.nodes), w.areas, w.blocks, w.lights))
        if lasts: ok('   it ends after %.2f s, Infinity says %.1f' % (ticks / TICK, long_ / TICK), abs(ticks - long_) <= every + 6, (ticks, long_))
        if tier == 0: ok('   it stands %.0f before the caster, %.0f up' % (math.hypot(area['at'][0] - 100, area['at'][2] - 50), area['at'][1]), max(abs(a - b) for a, b in zip(area['at'], spot)) < 1, (area['at'], spot))
# a held beam
if 'Damgrants' in ROWS and (not ONLY or 'beam' in ONLY):
    r = ROWS['Damgrants']
    for tier in range(3):
        got = {}
        for name, number, row in (('Damgrants', 48, data('Damgrants', tier)), ('Damdiga', 33, G0[33][tier])):
            w = world(P_, lives={}); c = rod(w, 1, (0, 0, 0), 0, [(number, 10 * tier, row)]); [w.enemy(i, (0, 8, d), 3) for i, d in enumerate((8, 14, 20, 24, 28))]; w.cast(1); n = began = 0
            while w.nodes and n < 1500: w.tick(); n += 1; began = began or n * (w.E.u(c['weapon'] + 0x30C, 2) < 90)
            beats = []      # Sega's class spreads a beat over two ticks (Damdiga too)
            for h in w.hits: beats[-1].append(h) if beats and h[0] - beats[-1][0][0] <= 2 else beats.append([h])
            got[name] = (sorted({y[0][0] - x[0][0] for x, y in zip(beats, beats[1:])}), max([len(x) for x in beats] or [0]), len(beats), w.E.u(c['weapon'] + 0x30C, 2), n, left(w), max([len(x) - len({h[1] for h in x}) for x in beats] or [0]), max([sum(h[0] == k for h in w.hits) for k in {h[0] for h in w.hits}] or [0]), (90 - w.E.u(c['weapon'] + 0x30C, 2)) / max(1, n - began))
        t = r['tiers'][tier]; g, d = got['Damgrants'], got['Damdiga']; want = G0[33][tier][0x1A:0x1C]
        rate = lambda x, every: x[8] * every
        ok("Damgrants level %d: a beat every %s ticks, up to %d enemies a tick and a beat is two ticks (Damdiga, Sega's own, %d of %d in its row), nobody twice in one; %.1f PP a beat, the sheet says %d; it ends when the PP are out" % (10 * tier + 1, g[0], g[7], d[7], want[0], rate(g, t['plus1'] * 2), t['pp']),
           g[0] and all(abs(x - t['plus1'] * 2) <= 1 for x in g[0]) and g[7] == t['targets'] and d[7] <= want[0] and not g[5] and not g[6] and abs(rate(g, t['plus1'] * 2) - t['pp']) < .6, got)
# somebody goes in the middle of it, the block is left, two casters, a second cast
for name in ('Sabarta', 'Sazonde', 'Samegid') if not ONLY or 'cases' in ONLY else ():
    if name not in ROWS: continue
    r = ROWS[name]; row = data(name, 0); every = r['tiers'][0]['plus1'] * 2; start = lambda n=1: (w := world(P_, lives={}), [rod(w, g + 1, (300 * g, 0, 0), 0, [(r['number'], 0, row)]) for g in range(n)], [w.enemy(i, (300 * (i // 4), 5, r['tiers'][0]['words'][0] / 10 or struct.unpack('>h', bytes.fromhex(r['entry'])[6:8])[0] / 100), 3) for i in range(4 * n)])[0]
    for me, who in ((1, 'the caster himself'), (2, 'a friend beside him')):
        w = start(2); w.me = me; w.cast(1); [w.tick() for _ in range(every + 40)]; n = len(w.hits); find = w.E.hook[0x8222DC10]; w.E.hook[0x8222DC10] = lambda e: 0 if e.g[3] & 0xFFFFFFFF == 1 else find(e); other = w.E.hook.get(0x8226B4F8)
        w.E.hook[0x82170268] = lambda e: 0 if e.g[3] & 0xFFFFFFFF == 1 else w.casters.get(e.g[3] & 0xFFFFFFFF, {}).get('ptr', 0); k = 0
        while w.nodes and k < 700: w.tick(); k += 1
        ok('%s, seen by %s: the caster logs out or leaves: over %.2f s later, %d more hits, nothing left' % (name, who, k / TICK, len(w.hits) - n), k < 10 and len(w.hits) == n and not left(w) and (n > 0) == (me == 1), (n, k, len(w.hits), w.areas, w.blocks, w.lights))
    w = start(); w.cast(1); [w.tick() for _ in range(every + 40)]; w.clear(); ok('   the block is left: nothing stays', not left(w), (w.areas, w.blocks, w.lights))
    w = start(); w.cast(1); [w.tick() for _ in range(40)]; w.stand(1, (500, 0, 500)); a = [dict(x) for x in w.areas.values()]; [w.tick() for _ in range(every)]; ok('   the caster walks on: it stays where it was cast', [x['at'] for x in a] == [x['at'] for x in w.areas.values()] and w.areas)
    seen = {}
    for me in (1, 2):
        w = start(2); w.me = me; w.cast(1); [w.tick() for _ in range(15)]; w.cast(2); most = 0
        for _ in range(700):
            if not w.nodes: break
            w.tick(); most = max(most, len(w.areas))
        seen[me] = (sorted({h[1] for h in w.hits}), len({h[0] for h in w.hits}), most, left(w))
    ok('   two casters at once: each game shows both, tells the server only of its own hits', all(seen[g][0] and all((x - 0x400) // 4 == g - 1 for x in seen[g][0]) and seen[g][1] > 2 and seen[g][2] == 2 and not seen[g][3] for g in seen), seen)
# the sound of the cast: once for a technic that is thrown, on every tick for a held one, whose sound repeats (added 2026-12-27: Grants had a repeating one that nothing stopped)
if not ONLY or 'sounds' in ONLY:
    REPEAT = set(T.sheet()['repeating_sounds']); ONCE, HOLD = (0x825EA250, 0x825EA2E0, 0x82324290, 0x823242E8, 0x82324398), (0x825EA350, 0x825EA3E0, 0x823244E0, 0x82324488)
    for r in ROWS.values():
        for me in (1, 2):
            w = world(P_, lives={}); w.me = me; mine = int(r['entry'][16:24], 16); heard = []; rod(w, 1, (0, 0, 0), 0, [(r['number'], 0, data(r['name'], 0))]); rod(w, 2, (5, 0, 5), 0, [(1, 0, G0[1][0])])
            at_ = w.E.u(w.E.u(w.casters[1]['ptr']) + 0x40); w.E.hook[at_] = lambda e: 1      # where on the body another player's held technic sounds from (821EC750 asks for it); the small world has none of its own
            for f in ONCE + HOLD: w.E.hook[f] = lambda e, f=f: heard.append((w.t, f)) or 0 if mine in {e.g[i] & 0xFFFFFFFF for i in (3, 4, 5, 6)} else 0
            w.cast(1); [w.tick() for _ in range(130) if w.nodes]; w.clear(); once, hold = [t for t, f in heard if f in ONCE], [t for t, f in heard if f in HOLD]; again = r['entry'][16:24] in REPEAT
            ok('%s, %s: its sound is started %d time(s), renewed %d ticks%s' % (r['name'], 'one\'s own' if me == 1 else 'seen beside the caster', len(once), len(hold), ', and repeats' if again else ', and ends by itself'), (len(hold) > 50 and not once) if again else (1 <= len(once) <= 3 and not hold), (once, hold[:4]))
# a game without the files and the rows: a friend whose launcher is old sees another player cast one
old = {**game_rows()}; E = World(()).E; E.hook.clear(); refused = E.call(0x821D9C08, 0x50000000, 0xFFFF, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF) & 0xFF; new = {r['number'] for r in ROWS.values()}
ok("a game without them: an effect entry FFFF, which stands at these numbers in its list, is refused by Sega's own loader", refused == 0, refused)
for r in ROWS.values() if not ONLY or 'old_game' in ONLY else ():      # our server tells every game the technic's data (0A0A), so the old one has the new row and its own old list of effects
    for tier in range(3):
        for me in (2, 1):      # beside the caster; and a caster with an old game himself
            w = world((), lives={}); w.me = me; n = r['number']; w.E.hook.pop(0x821DA3D0); w.E.hook.pop(0x821D9EB8); w.E.hook.pop(0x821D95C8); w.E.w(0x50000008, 0x50760000); w.E.w(0x50760000, 0x50761000); w.E.wr(0x50761000, b'\xff' * 0x400); w.E.w(0x5000001C, 0x50000020); w.E.w(0x5000002C, 0x50000030)
            rod(w, 1, (0, 0, 0), 0, [(n, 10 * tier, data(r['name'], tier))]); rod(w, 2, (5, 0, 5), 0, [(1, 0, G0[1][0])]); [w.enemy(i, (0, 5, d), 3) for i, d in enumerate((10, 30, 60, 80))]
            got = w.cast(1); k = 0
            while w.nodes and k < 1500: w.tick(); k += 1
            again = w.cast(1); [w.tick() for _ in range(20)]; w.clear()
            ok('%s level %d in a game without the files and rows, %s: %s, over after %.1f s, %d hits, nothing left' % (r['name'], 10 * tier + 1, 'seen beside the caster' if me == 2 else 'cast with it', 'shown' if any(x['what'] != 'charge' for x in w.lights.values()) else 'nothing shown', k / TICK, len(w.hits)), not left(w) and k < 1500 and (me == 1 or not w.hits), (got, again, k, w.log[:8], w.areas, w.blocks, w.lights))
print('ALL PASS' if not bad else '%d BAD' % bad)
