"""Sega's own code against sheets/line_units.json (added 2026-12-26): 823A94D0 puts a shield and its units together, 823A7910 makes the bytes the games are told, 823DACB0's rule says what fits. Run in tools/ppc_emu.py on
the files of a DATA folder; every unit alone and many sets of four, in every shield; then the detail block of each unit (823E1E28, 82212030). usage: python -X utf8 tools/line_units_test.py <DATA folder> [<program>]"""
import json, os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unused_weapons_test as T, pc_items as P      # noqa: E401, E402

E = T.E; BLOCK, OBJ, CODE, STUB, BYTES, HERE = 0x50400000, 0x50410000, 0x50420000, 0x50430000, 0x50440000, 0x50450000
sheet = json.load(open(os.path.join(P.SHEETS, 'line_units.json'), encoding='utf-8')); UNITS = {r['code']: r for r in sheet['rows']}; SLOT = {'head': 1, 'arm': 2, 'body': 3, 'extra': 4}
AIL = {r['id']: r['levels'] for r in json.load(open(os.path.join(P.SHEETS, 'ailments.json'), encoding='utf-8'))['rows']}
E.wr(STUB, bytes.fromhex('3C605000') + bytes.fromhex('60630000') + bytes.fromhex('4E800020')); assert T.ITEMS == 0x50000000      # lis r3, 5000; ori; blr: the item tables' object
E.w(OBJ, HERE); E.w(HERE + 0x94, STUB); E.wr(0x8216FD80, bytes.fromhex('386000004E800020'))      # the clock stands
E.w(T.ITEMS + 0x110, T.item['itemLineUnitParam'])
for v in range(3): E.w(T.ITEMS + 0x104 + v * 4, next(a for k, a in T.item.items() if k.startswith('itemShieldParam_%02d' % (v + 1))))
SHIELDS = [c for c in T.details if c[:2] == '02']; s16 = lambda a: struct.unpack('>h', E.rd(a, 2))[0]


def put(code, ident):
    E.wr(CODE, struct.pack('>I', ident) + bytes.fromhex(code) + bytes(0x18)); E.call(0x823A94D0, BLOCK, OBJ, CODE)


def wear(line, units):
    E.wr(BLOCK, bytes(0x188)); [E.w(BLOCK + a, 0xFFFFFFFF) for a in (0x70, 0xB8, 0x100, 0x120, 0x138, 0x150, 0x168, 0x17C, 0x180, 0x184)]
    E.w(BLOCK + 0xFC, 1); E.w(BLOCK + 0x100, 0x100); put(line, 0x100); alone = [s16(BLOCK + 0x22 + i * 2) for i in range(8)]
    for u in units: g = int(u[2:4], 16); E.w(BLOCK + 0x104 + g * 0x18, 1); E.w(BLOCK + 0x108 + g * 0x18, 0x200 + g); put(u, 0x200 + g)
    E.wr(BYTES, bytes(16)); E.call(0x823A7910, BLOCK, BYTES)
    return [s16(BLOCK + 0x22 + i * 2) - alone[i] for i in range(8)], E.rd(BYTES, 12)


def ours(line, units):
    g = {}; [g.update({k: g.get(k, 0) + v for k, v in UNITS[u]['gives'].items() if k in ('atp', 'dfp', 'ata', 'evp', 'sta', 'luck', 'tp', 'mst')}) for u in units]
    b = [int(T.details[line]['detail'][0x24:0x26], 16) >> 4, 10, 0, 10, 0, 10, 0, 0, 0, 0, 0, 0]
    for u in units:
        r = UNITS[u]['gives']
        for k, at in (('tech_area', 1), ('tech_speed', 2), ('tech_pp', 9), ('blow_reach', 3), ('shot_range', 5), ('shot_speed', 6), ('skill_pp', 10), ('bullet_pp', 11), ('suv', 7), ('glow', 8)):
            if k in r: b[at] = r[k]
    return [g.get(k, 0) for k in ('atp', 'dfp', 'ata', 'evp', 'sta', 'luck', 'tp', 'mst')], bytes(b)


def main():
    dice = random.Random(26); by = {s: [c for c, r in UNITS.items() if r['slot'] == s] for s in SLOT}; sets = [(SHIELDS[i % len(SHIELDS)], [c]) for i, c in enumerate(UNITS)] + [(s, []) for s in SHIELDS] + [
        (dice.choice(SHIELDS), [dice.choice(by[s]) for s in SLOT if dice.random() < .8]) for _ in range(400)]
    wrong = 0
    for line, units in sets:
        a, b = wear(line, units), ours(line, units)
        if a != b: wrong += 1; print('BAD', line, [UNITS[u]['name'] for u in units], a, b) if wrong < 9 else None
    # what is said about a unit: ours, swapped back by the game (82212030), is what Sega's own 823E1E28 writes
    def detail(code):
        E.wr(CODE, bytes.fromhex(code) + bytes(0x1C)); E.wr(BYTES, bytes(0x20)); E.call(0x823E1E28, T.ITEMS, BYTES, CODE); return E.rd(BYTES, 0x18)


    for c, r in UNITS.items():
        row = bytes.fromhex(r['row']); E.wr(BYTES + 0x40, bytes(4) + (row[:4] + row[5:3:-1] + row[7:5:-1] + row[8:]).ljust(0x14, b'\0')); E.call(0x82212030, BYTES + 0x40, 8); mine = E.rd(BYTES + 0x44, len(row)); sega = detail(c)[4:4 + len(row)]
        if mine != sega: wrong += 1; print('BAD detail', c, mine.hex(), sega.hex()) if wrong < 9 else None
    print('%d shields and sets of units, and what is said about each unit: %s' % (len(sets), 'as Sega\'s code adds them, the twelve bytes too' if not wrong else '%d wrong' % wrong)); sys.exit(bool(wrong))


if __name__ == '__main__': main()
