"""The shields and units of the mags' forms and of the story partners, from AOTI's kits (added 2026-12-27; sheets/partner_armour.json, server/Data/PartnerArmour.cs).
usage: python -X utf8 tools/partner_armour.py <folder with AOTI's ga_apc_itempack.nbl>
Item_aNN.ynr is person NN, Item_pNN.ynr person 41 + NN (a mag form); each has rows of 24 bytes, the item at +4. All of the story partners' since creatures' hits on them count (damage_rules partners_fall)."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_items as P      # noqa: E402

SHEETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets'); load = lambda n: json.load(open(os.path.join(SHEETS, n), encoding='utf-8'))


def main():
    names = {r['item']: r['name'] for r in load('item_catalog.json')['rows']}; units = {r['code']: r for r in load('line_units.json')['rows']}; names.update({c: r['name'] for c, r in units.items() if c not in names}); known = {r['item'] for r in load('item_details.json')['rows']}
    people = {p['npc']: p['name'] for p in load('story_partners.json')['people']}; forms = {f['npc']: 'mag form %d' % f['form'] for f in load('mag_evolution.json')['party']['forms']}; rows, out = [], []
    for f in P.read_nbl(os.path.join(sys.argv[1], 'ga_apc_itempack.nbl')):
        who = f.name.split('.')[0][5:]; npc = int(who[1:3]) + (41 if who[0] == 'p' else 0); b = bytes(f.d)[0x10:]; items = [b[8 + 0x24 * i + 4:][:4].hex() for i in range(b[0])]; worn = [x for x in items if x[:2] in ('02', '08')]
        gone = [x for x in worn if x not in known or x[:2] == '02' and x[2:4] != '01']; worn = [x for x in worn if x not in gone]
        if gone: print(who, 'not in this build, or no shield:', gone)
        if npc not in people and npc not in forms or not worn: continue
        if npc in people and not any(x[:2] == '02' for x in worn): out.append(people[npc]); continue      # the server's partners wear a shield or nothing (PartnerArmour.Pick)
        rows.append(collections.OrderedDict([('npc', npc), ('who', people.get(npc) or forms[npc]), ('kit', f.name.split('.')[0]), ('items', worn), ('names', ', '.join(names[x] for x in worn))]))
    print('no shield in their kit:', ', '.join(out)); doc = collections.OrderedDict([('sheet', 'partner_armour'), ('about', 'The shields and units of the mags\' forms and of the story partners, out of AOTI\'s kits (added 2026-12-27). Written by tools/partner_armour.py. '
        'npc: the partner\'s number, 42 to 71 for the mags\' forms. The game\'s own partner brain picks the shield by level (823166C0): below 25 the lowest, 25 to 99 the second lowest, from 100 on the highest, by the third byte of the item; then every unit. damage_rules partner_armour.'), ('columns', ['npc', 'who', 'kit', 'items', 'names']), ('rows', rows)])
    with open(os.path.join(SHEETS, 'partner_armour.json'), 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps({k: v for k, v in doc.items() if k != 'rows'}, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    print(len(rows), 'rows')


if __name__ == '__main__': main()
