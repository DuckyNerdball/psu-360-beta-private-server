"""Sega's own code against sheets/shield_stats.json (added 2026-12-26): 823A94D0 and 823A9360 put shield and weapon together, 823A7640 is what an attack with the right or left hand, or the one who is hit, gets. Run in
tools/ppc_emu.py on the files of a DATA folder: every shield, alone and with each weapon of a set and some others in either hand; and that a part that comes off takes its share along.
usage: python -X utf8 tools/shield_stats_test.py <DATA folder> [<program>]"""
import json, os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_units_test as L      # noqa: E402  (Sega's shield and unit sum in the emulator, and its own check)

E, T, P = L.E, L.T, L.P; BLOCK, OBJ, CODE = L.BLOCK, L.OBJ, L.CODE; NONE = 0xFFFFFFFF
sheet = json.load(open(os.path.join(P.SHEETS, 'shield_stats.json'), encoding='utf-8')); GIVES = {r['code']: r['gives'] for r in sheet['rows']}; SETS = {r['weapon']: r for r in sheet['sets']}
ORDER = ('atp', 'dfp', 'ata', 'evp', 'sta', 'luck', 'tp', 'mst'); signed = lambda v: struct.unpack('>i', struct.pack('>I', v & 0xFFFFFFFF))[0]
row = lambda c: bytes.fromhex(T.details[c]['detail']); le = lambda b, a: struct.unpack_from('<H', b, a)[0]


def hold(code, hand):
    """823D8A38: the hand's flag up, its id in, then 823A9360 with the item"""
    E.w(BLOCK + 0x6C + hand * 0x48, 1); E.w(BLOCK + 0x70 + hand * 0x48, 0x300 + hand); E.wr(CODE, struct.pack('>I', 0x300 + hand) + bytes.fromhex(code) + bytes(0x18)); E.call(0x823A9360, BLOCK, OBJ, CODE)


def got(): return [[signed(E.call(0x823A7640, BLOCK, i, h)) for i in range(8)] for h in (0, 1, NONE)]
def ours(line, right, left):
    base = dict.fromkeys(ORDER, 0)
    if line: d = row(line); base.update(dfp=le(d, 6), mst=le(d, 8), evp=le(d, 0xA)); base.update(GIVES.get(line, {}))
    def bonus(c): s = SETS.get(c); return s['gives'] if s and (not s['shield'] or s['shield'] == line) else {}
    r, l = bonus(right), bonus(left); return [[base[k] + sum(b.get(k, 0) for b in w) for k in ORDER] for w in ((r,), (l,), (r, l))]


def wear(line):
    E.wr(BLOCK, bytes(0x188)); [E.w(BLOCK + a, NONE) for a in (0x70, 0xB8, 0x100, 0x120, 0x138, 0x150, 0x168, 0x17C, 0x180, 0x184)]
    if line: E.w(BLOCK + 0xFC, 1); E.w(BLOCK + 0x100, 0x100); L.put(line, 0x100)


dice = random.Random(5); others = dice.sample([c for c in T.details if c[:2] == '01' and int(c[2:4], 16) < 26 and c not in SETS], 12); wrong = n = 0
for line in [None] + L.SHIELDS:
    for right, left in [(None, None)] + [(w, None) for w in list(SETS) + others[:3]] + [(None, w) for w in SETS] + [('01090100', '01060200'), ('01180201', '01030202')]:
        wear(line); [hold(c, h) for c, h in ((right, 0), (left, 1)) if c]; a, b = got(), ours(line, right, left); n += 1
        if a != b: wrong += 1; print('BAD', line, right, left, a, b) if wrong < 9 else None
for w, s in SETS.items():
    if not s['shield']: continue
    wear(s['shield']); hold(w, 0); E.w(BLOCK + 0x100, NONE); E.call(0x823A94D0, BLOCK, 0, 0); n += 1
    if got() != [[0] * 8] * 3: wrong += 1; print('BAD shield off', w, got())
    wear(s['shield']); hold(w, 0); E.w(BLOCK + 0x70, NONE); E.call(0x823A9360, BLOCK, 0, 0); n += 1
    if got() != ours(s['shield'], None, None): wrong += 1; print('BAD weapon away', w, got())
print('%d shields with weapons in either hand: %s' % (n, 'as Sega\'s code adds them, and off at once with either part' if not wrong else '%d wrong' % wrong)); sys.exit(bool(wrong))
