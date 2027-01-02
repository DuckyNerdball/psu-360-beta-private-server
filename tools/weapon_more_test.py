"""The program with the code for numbers past 0D (tools/weapon_more.py) against the program without it (added 2026-12-30). Its own code runs twice in tools/ppc_emu.py on the item files of a DATA folder that its
own loader has loaded, once without the weapon-more rows: every number 00 to 0D of the 27 types and 4 makers gives the same numbers, hold, model and description; 0E to 7F is refused or a record's (without the
code 0E takes the next maker's first weapon), but the place 0E of itemWeaponList stays a plain one; without the
file every number past 0E is refused as before. usage: python -X utf8 tools/weapon_more_test.py <DATA folder>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gen, mag_types_patch_test as T, unused_weapons as U, weapon_more as W      # noqa: E401, E402

real = gen.patch_rows; plain = [r for r in real() if not r['id'].startswith('weapon-more-')]; g = U.Game(sys.argv[1]); left = 1


def machine(rows, game): gen.patch_rows = lambda: rows; return T.program(game, True, 'real', left)


def ask(E, c):
    if c[4:6] > '0e' and E is A: return None      # a number past the map, which the program never got: it reads what stands behind it
    a = T.out(E, 0x823E1E28, c, 0x18, 1); b = T.out(E, 0x823E2398, c, 0x10); r = E.call(0x823E2D30, T.ITEMS, T.code(E, c)) & 0xFFFFFFFF; E.wr(T.OUT, bytes(0x20)); m = E.call(0x821CB638, T.OUT, T.code(E, c)) & 0xFF
    return a, b, E.rd(r, 0x40).hex() if r else None, (m, E.rd(T.OUT + 8, 4).hex()) if m else 0, E.call(0x821DA4D8, 0, T.code(E, c)) & 0xFFFF


def codes(numbers): return ['01%02x%02x%02x' % (t, n, m) for t in range(1, 28) for m in range(4) for n in numbers]


A, B = machine(plain, g), machine(plain + W.rows(True), g); bad = []; records = g.more
low = codes(range(14)); bad += [(c, ask(A, c), ask(B, c)) for c in low if ask(A, c) != ask(B, c)]; print('%d numbers of 00 to 0D: %d differ' % (len(low), len(bad)))
more = 0
for c in codes(range(14, 0x80)):
    x = ask(B, c); r = records.get(c)
    if r is None: ok = x[0][0] == x[1][0] == 0 and x[2] is None and x[3] == (ask(A, c)[3] if c[4:6] == '0e' else 0)
    else: more += 1; ok = x[0][0] and x[1][0] and x[2] == r[3].hex() and x[3] == (1, '%04x%04x' % r[:2]) and x[4] == r[2]
    if not ok: bad.append((c, x, r and r[:3]))
print('%d records found, every other number up to 7F refused: %s' % (more, 'yes' if more == len(records) and not bad else 'NO'))
g2 = U.Game(sys.argv[1]); g2.param = [f for f in g2.param if f.name != W.FILE]; D = machine(plain + W.rows(True), g2); n = [c for c in codes(range(14, 0x30)) if ask(D, c)[0][0] or ask(D, c)[2]]; print('without the file: %d numbers past 0D taken' % len(n)); bad += n
print(*bad[:5], sep='\n'); print('all as they should be' if not bad else '%d wrong' % len(bad)); sys.exit(bool(bad))
