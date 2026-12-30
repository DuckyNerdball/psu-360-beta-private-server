"""sheets/technic_hits.json: what Sega's sum for a technic's hit needs besides photon_arts.json (added 2026-12-26). Dev tool, never shipped.
usage: python -X utf8 tools/technic_hits.py <DATA folder of the game> <folder of the beta's Param files with found.json>
weapons: the low end of a technic weapon's TP (itemWeaponParam row +6; its high end, +8, is the detail's): each hit rolls between them (823A8790). mst: a creature's defence against technics (823AD920): the level table's word at
+12 (EnemyLevelBaseParam.ynr) x the type's rate (its Param file's first list, +20). bosses: base + growth x level, the ninth number of their own files (823B3968). The percents are photon_arts.json's: AOTI's and the beta's are the same."""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbl, pc_items as P      # noqa: E401, E402

TECHNIC = 3      # the shot kind of a rod, a wand, a T-Mag: item_details tail +A
BOSSES = [('de-ragan', 400, 5, 'ParamParmDragon.ynr'), ('de-ragnus', 200, 5, 'ParamDualHeadDragon.xnr (the full game)'), ('zoal-goug', 100, 4, 'ParamNewdaizDragon.ynr'), ('onmagoug', 18, 2, 'ParamDaiGyaos.ynr record 1, as its other numbers'),
          ('mother-brain', 120, 4, 'ParamServerMotherBrain.ynr'), ('dimmagolus', 400, 2, 'ParamSandGargoil.ynr'), ('adahna-degahna', 400, 5, 'ParamServerAdahnaDegahna.ynr'), ('magas-maggahna', 400, 10, 'ParamServerMagasMaggahna.ynr'), ('dulk-fakis-1', 7, 1, 'ParamServerDulkFakis_1.ynr'), ('dulk-fakis-2', 7, 1, 'ParamServerDulkFakis_2.ynr')]
load = lambda n: json.load(open(os.path.join(P.SHEETS, n + '.json'), encoding='utf-8'))


def rate(d, pos, at=0x20): u = lambda o: struct.unpack_from('>I', d, o)[0]; return struct.unpack_from('>f', d, u(u(8)) - pos + at)[0]


def main(data, params):
    details = {r['item']: bytes.fromhex(r['tail']) for r in load('item_details')['rows']}; names = {r['item']: r['name'] for r in load('item_catalog')['rows']}; low = []
    for f in P.read_nbl(os.path.join(data, P.PARAM)):
        if not f.name.startswith('itemWeaponParam_'): continue
        r, d, fam = f.root(), bytes(f.d), int(f.name[16:18])
        for v in range(4):
            t = f.u32(r + 8 + v * 4)
            for n in range(0xE if t else 0):
                i = struct.unpack_from('b', d, r + 0x18 + n + v * 0xE)[0]; c = '01%02x%02x%02x' % (fam, n, v)
                if i >= 0 and details.get(c, bytes(20))[0xA] == TECHNIC: a, b = struct.unpack_from('>HH', d, t + i * 0x40 + 6); low.append({'code': c, 'name': names.get(c, ''), 'low': a, 'high': b})
    found, base = json.load(open(os.path.join(params, 'found.json'))), open(os.path.join(params, 'EnemyLevelBaseParam.ynr'), 'rb').read(); mst = []
    for r in load('enemy_attacks')['rows']:
        pack, _, name = r['source'].partition(' '); p = os.path.join(params, 'Param%s.ynr' % r['name'])
        if r['name'] in found and found[r['name']]['archive'] == pack and os.path.exists(p): d, pos = open(p, 'rb').read(), found[r['name']]['pos']
        else:
            a = nbl.read(os.path.join(data, pack)); e = [x for x in a['files'] if x['name'] == name] or [x for x in a['files'] if re.match(r'(Param.+|p)\.ynr$', x['name'])]
            d, pos = a['body'][e[0]['pos']:e[0]['pos'] + e[0]['size']], e[0]['pos']
        v = rate(d, pos); assert 0 < v < 20, r['name']; mst.append({'kind': r['kind'], 'name': r['name'], 'rate': round(v, 4)})
    head = {'sheet': 'technic_hits', 'about': ' '.join(__doc__.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(__doc__.split('found.json>\n')[1].split()) + ' Played by server/Data/TechnicHits.cs; damage_rules technics_count.',
            'levels': [struct.unpack_from('>h', base, 0x10 + l * 0x18 + 0x12)[0] for l in range(1, 201)], 'columns': ['kind', 'name', 'rate']}
    rows = lambda L: ' [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in L) + '\n ]'
    with open(os.path.join(P.SHEETS, 'technic_hits.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ''.join(' %s: %s,\n' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in head.items()) + ' "rows":' + rows(mst) + ',\n "bosses":' + rows([{'moves': m, 'base': b, 'growth': g, 'source': s} for m, b, g, s in BOSSES]) + ',\n "weapons":' + rows(low) + '\n}\n')
    have = {r['kind'] for r in mst}; print(len(mst), 'creature types,', len(low), 'weapons; enemies.json without a type here:', [r['id'] for r in load('enemies')['rows'] if r['kind'] not in have])


if __name__ == '__main__': main(*sys.argv[1:3])
