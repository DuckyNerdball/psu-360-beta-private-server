"""Foverse in the game's own code: its light lies flat and its balls stand in line with the places that hit (added 2026-12-27; until then the ring stood upright). usage: python -X utf8 tools/pspi_technic_ring_flat_test.py"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pspi_technics_world import World      # noqa: E402
import pspi_technic_ring_beams as R, pc_items as P      # noqa: E401, E402
row = next(r for r in json.load(open(os.path.join(P.SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows'] if r['code'] == '06010400'); bad = n = 0
for tier in range(3):
    t = row['tiers'][tier]; w = World(R.rows()); w.lives = {}; w.caster(1, (100, 5, 50), 0x3000, [(5, 10 * tier, bytes.fromhex(t['head'] + t['pairs']))]); w.cast(1); worst = tall = 0; before = None; turns = []
    for k in range(400):
        w.tick(); ring = [l for l in w.lights.values() if l['m']]
        if not ring or len(w.areas) < tier + 1: continue
        m = ring[0]['m']; at = [m[3], m[7], m[11]]; spots = sorted(tuple(round(v, 3) for v in a['at']) for a in w.areas.values() if a['at']); balls = []
        for b in range(tier + 1):
            g = b * 2 * math.pi / (tier + 1); v = (15 * math.cos(g), 15 * math.sin(g), 0); balls.append(tuple(sum(m[4 * i + j] * v[j] for j in range(3)) + at[i] for i in range(3)))      # the node's own turn about z; 15, where they hit, for its 7.5
        tall = max(tall, *(abs(b[1] - at[1]) for b in balls)); worst = max(worst, max(min(math.dist(b, s) for s in spots) for b in balls)); n += 1
        g = math.atan2(-(balls[0][2] - at[2]), balls[0][0] - at[0]); turns += [(g - before) % (2 * math.pi)] if before is not None else []; before = g
    good = worst < .02 and tall < .001 and at[1] == 15 and abs(sum(turns) / len(turns) - int(t['pairs'][8:12], 16) * 0 - (1092, 910, 728)[tier] * 2 * math.pi / 65536) < 1e-4; bad += not good
    print('ok  ' if good else 'BAD ', 'level %d: %d ball(s), flat to %.4f, at most %.4f from where they hit, %.2f turns a second, %.0f above the feet' % (10 * tier + 1, tier + 1, tall, worst, sum(turns) / len(turns) * 60 / 2 / math.pi, at[1] - 5))
print('ALL PASS' if not bad and n else 'BAD')
