"""sheets/suv.json: the SUV units' weapons (added 2026-12-27, 'always sega way').
usage: python -X utf8 tools/suv.py <folder with AOTI 360's ga_ItemParam.nbl and ga_PlyCommon.nbl>      then tools/gen.py, tools/preflight.py
The beta's subWeaponParam.ynr (823E3330, 823E32F0): twelve rows of 16 bytes for the hit (+0 the most, times the character's own ATP, +4 the least in percent, +6 accuracy added to their own, +8 element, +9 its percent, +A reaction,
+B status, +C its level, +E flags: 1 never misses, 2 its status always takes, 4 no defence) and twelve of 8 for the shape (+0 half the angle, +4 the height, +6 the reach, +7 the time between two hits on one creature, in
thirtieths of a second). AOTI's holds other numbers for the six Busters (rows of 14 bytes: the most and the least in percent) and none for the six Attackers. The gauge's gains: PlyLevelParamData.ynr +1C a hit taken, +20 a hit dealt."""
import collections, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); SHEETS = os.path.join(HERE, '..', 'sheets')
import pc_items as P      # noqa: E402

BITS = [0, 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80, 0x100, 0x200, 0x400, 0x1000000, 0x2000000, 0x4000000, 0x2000, 0x1000, 0x80000, 0x4000, 0x100000, 0x8000, 0x200000, 0x10000, 0x400000, 0x20000]      # 8203B280


def table(path, name): return next(bytes(f.d) for f in P.read_nbl(path) if f.name == name)
def steps(path):
    d = table(path, 'PlyLevelParamData.ynr'); u = lambda o: struct.unpack_from('>I', d, o)[0]; r = u(8); return [[list(struct.unpack_from('>hh', d, u(r + at) + 4 * i)) for i in range(6)] for at in (0x20, 0x1C)]


def partners(folder):
    """the computer partners and mag forms whose kit (Item_aNN: person NN, Item_pNN: person 41 + NN) has a SUV unit, with the shield they wear it in"""
    known = {r['item'] for r in json.load(open(os.path.join(SHEETS, 'item_details.json'), encoding='utf-8'))['rows']}; suv = {r['code'] for r in json.load(open(os.path.join(SHEETS, 'line_units.json'), encoding='utf-8'))['rows'] if r['gives'].get('suv')}; out = []
    for f in P.read_nbl(os.path.join(folder, 'ga_apc_itempack.nbl')):
        who = f.name.split('.')[0][5:]; b = bytes(f.d)[0x10:]; items = [b[8 + 0x24 * i + 4:][:4].hex() for i in range(b[0])]; unit, shield = [x for x in items if x in suv], [x for x in items if x[:2] == '02']
        if not unit: continue
        assert shield and shield[-1] in known and unit[0] in known, (f.name, items); out.append(collections.OrderedDict([('npc', int(who[1:3]) + (41 if who[0] == 'p' else 0)), ('kit', f.name.split('.')[0]), ('shield', shield[-1]), ('unit', unit[0])]))
    return out


def main():
    folder = sys.argv[1]; d, a = table(P.original(P.PARAM), 'subWeaponParam.ynr'), table(os.path.join(folder, 'ga_ItemParam.nbl'), 'subWeaponParam.ynr')
    units = {r['gives']['suv']: r for r in json.load(open(os.path.join(SHEETS, 'line_units.json'), encoding='utf-8'))['rows'] if r['gives'].get('suv')}; ail = {int(r['bit'], 16): r['id'] for r in json.load(open(os.path.join(SHEETS, 'ailments.json'), encoding='utf-8'))['rows']}; rows = []
    for n in range(1, 13):
        o, s = 0x1C + (n - 1) * 16, 0xDC + (n - 1) * 8; most, least, accuracy = struct.unpack_from('>fhh', d, o); angle, height, reach, every = struct.unpack_from('>ihbb', d, s); bit = BITS[d[o + 11]]
        rows.append(collections.OrderedDict([('number', n), ('code', units[n]['code']), ('name', units[n]['name']), ('most', round(most, 4)), ('least', least), ('accuracy', accuracy), ('element', d[o + 8]), ('element_percent', d[o + 9]), ('reaction', d[o + 10]), ('status', ail[bit]), ('bit', '%X' % bit),
                    ('level', d[o + 12]), ('flags', d[o + 14]), ('angle', angle), ('height', height), ('reach', reach), ('every', every), ('aoti', list(struct.unpack_from('>hh', a, 0x1C + (n - 1) * 14)) if n < 7 else [])]))
    (dealt, taken), (was, was_taken) = steps(os.path.join(folder, 'ga_PlyCommon.nbl')), steps(os.path.join(os.path.dirname(P.original(P.PARAM)), 'ga_PlyCommon.nbl') if os.path.exists(os.path.join(os.path.dirname(P.original(P.PARAM)), 'ga_PlyCommon.nbl')) else os.path.join(P.DATA, 'ga_PlyCommon.nbl')); assert taken == was_taken
    sheet = collections.OrderedDict([('sheet', 'suv'), ('about', __doc__.split('usage:')[0].split(': ', 1)[1].strip() + ' Written by tools/suv.py; what the fields are stands there. A CAST from level 20 calls it once their gauge holds 10000 (823D6B18). dealt, taken: from this percent of the target\'s full health on, a hit gives this much; '
             'AOTI\'s, a hit dealt in the beta in beta_dealt. aoti: AOTI\'s most and least percent of a Buster. partners: computer partners and mag forms that wear one, from AOTI\'s kits. damage_rules suv_count.'), ('dealt', dealt), ('taken', taken), ('beta_dealt', was), ('partners', partners(folder)), ('columns', list(rows[0])), ('rows', rows)])
    with open(os.path.join(SHEETS, 'suv.json'), 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps({k: v for k, v in sheet.items() if k != 'rows'}, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r) for r in rows) + '\n ]\n}\n')
    print(len(rows), 'rows; dealt', dealt, 'taken', taken)


if __name__ == '__main__': main()
