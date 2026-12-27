"""821D5610 (the cast) with ring_beams.py beside the unchanged program: every technic of the installed game, three tiers, and every other first byte (added 2026-12-26). usage: python -X utf8 pspi_technic_cast_test.py"""
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pspi_technics_world import *; import pspi_technic_ring_beams as R      # noqa: E702, E402
MAKERS = {0x821EE3B0: 4, 0x821EBF50: 4, 0x821EB458: 4, 0x821EC500: 4, 0x821E87D0: 6}


def run(w, number, row, button, fail):
    E = w.E; seen = []; c = w.casters[1]; E.wr(0x50700000, row); E.w(c['weapon'] + 0x104 + 4 * button, 0x50700000); E.wr(c['links'], bytes(8)); E.wr(c['links'] + 2 * button, bytes([number, 0]))
    E.hook[0x8219CE10] = lambda e: seen.append(('memory', e.g[3])) or (0 if fail == 'memory' else 0x50710000)
    for a, n in MAKERS.items(): E.hook[a] = lambda e, a=a, n=n: seen.append((a,) + tuple(e.g[3:3 + n]) + ((e.g[7], e.g[8]) if n == 6 else ())) or e.w(0x50710076, 5 if fail == 'made' else 2, 1) or e.w(0x50710077, 5 if fail == 'made' else 1, 1) or e.w(0x50710000, 0x50720000) or 0x50710000
    E.w(0x50720000, 0x50720100); E.hook[0x50720100] = lambda e: seen.append(('given back', e.g[4])) or 0
    keep = list(range(0x60000000, 0x60000012)); E.g[14:32] = keep; r = w.cast(1, button); assert E.g[14:32] == keep; return r, seen


a, b = World(), World(R.rows()); [w.caster(1, links=[(1, 0, bytes(40))]) for w in (a, b)]; n = same = 0; G = game_rows()
for number, tiers in sorted(G.items()):
    for row_ in tiers:
        for button in range(4):
            for fail in (None, 'memory', 'made'): x, y = run(a, number, row_, button, fail), run(b, number, row_, button, fail); n += 1; same += x == y; assert x[1] or row_[0] & 15 == 1, number
print(len(G), 'technics of the installed game, three tiers, four buttons, also without memory:', same, 'of', n, 'as before')
m = s2 = 0
for first in range(256):
    if first & 15 != 6: x, y = [run(w, 9, bytes([first, 0x10]) + G[1][0][2:], 1, None) for w in (a, b)]; m += 1; s2 += x == y
print('every other first byte:', s2, 'of', m, 'as before; first byte x6 before:', run(a, 9, b'\x06' + G[1][0][1:], 0, None))
print('ALL PASS' if (same, s2) == (n, m) else 'BAD')
