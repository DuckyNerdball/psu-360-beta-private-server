"""sheets/line_units.json: what each line shield unit does, from the game's own itemLineUnitParam.ynr (added 2026-12-26: units count "like Sega"). Dev tool, never shipped.
usage: python -X utf8 tools/line_units.py [<DATA folder of the game>]
The program reads a row so (823E2ED8, 823A94D0 adds it to the shield, 823A7910 makes the twelve bytes every game is told when armour is put on): +0 the look, +1 its rank (no more than the shield's), then
 head   +4 TP, +6 MST, +8 the area of technics in tenths, +9 the PP technics take, +A how fast they charge
 arm    +4 ATP, +6 ATA, +9 the reach of blows and +C the range of shots in tenths, +A the PP skills take, +D the PP bullets take, +E how fast shots charge
 body   +4 DFP, +6 EVP, +8 added to the shield's element, +9 to +B what never takes on the wearer (player_ailments.json units)
 extra  +4 STA, +6 LUCK, +8 a step of slow recovery (ailments.json recovery), +9 PP given back every 5 seconds, +A a SUV weapon, +B a glow
PP and speed are places in a table (8 numbers: PP 82017DF4 online, speed 82016EF8). beta: the beta's own row where AOTI's, which the game has now, is another."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_items as P      # noqa: E402

SLOTS, WIDTH = ['', 'head', 'arm', 'body', 'extra'], {1: 0xC, 2: 0x10, 3: 0xC, 4: 0xC}
FIELDS = {1: [('tp', 4), ('mst', 6), ('tech_area', 8), ('tech_pp', 9), ('tech_speed', 0xA)],
          2: [('atp', 4), ('ata', 6), ('blow_reach', 9), ('skill_pp', 0xA), ('shot_range', 0xC), ('bullet_pp', 0xD), ('shot_speed', 0xE)],
          3: [('dfp', 4), ('evp', 6), ('element', 8)], 4: [('sta', 4), ('luck', 6), ('hp_step', 8), ('pp_back', 9), ('suv', 0xA), ('glow', 0xB)]}
WORDS = {'tp', 'mst', 'atp', 'ata', 'dfp', 'evp', 'sta', 'luck'}
SHEET = os.path.join(P.SHEETS, 'line_units.json')


def table(path):
    f, out = P.by_name(P.read_nbl(path), 'itemLineUnitParam'), {}
    for g, w in WIDTH.items():
        n, at = P.groups_rows(f, g)
        out.update({'08%02x%02x00' % (g, i): bytes(f.d[at + i * w:at + i * w + w]) for i in range(n)})
    return out


def numbers(code, row): return {'rank': row[1], **{k: struct.unpack_from('>h', row, at)[0] if k in WORDS else row[at] for k, at in FIELDS[int(code[2:4], 16)]}}


def rows(data):
    now, beta = table(os.path.join(data, P.PARAM)), table(P.original(P.PARAM)); out = []
    names = {r['item']: r['name'] for r in json.load(open(os.path.join(P.SHEETS, 'item_catalog.json'), encoding='utf-8'))['rows']}
    names.update({r['item'].lower(): r['name'] for r in P.read_json(os.path.join(P.DEV, 'Imported Items.json'), [])})
    for c, r in now.items():
        if c not in names: continue
        gives = numbers(c, r); was = numbers(c, beta[c]) if c in beta and beta[c] != r else {}
        out.append({'code': c, 'name': names[c], 'slot': SLOTS[int(c[2:4], 16)], 'gives': gives, 'beta': {k: v for k, v in was.items() if v != gives[k]}, 'row': r.hex(), 'beta_row': beta[c].hex() if was else ''})
    return out


if __name__ == '__main__':
    out = rows(sys.argv[1] if len(sys.argv) > 1 else P.DATA)
    head = {'sheet': 'line_units', 'about': ' '.join(__doc__.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(__doc__.split('of the game>]\n')[1].split()) + ' Played by server/Data/Units.cs; damage_rules units_count.',
            'pp_table': [1, 2.5, 2, 1.5, 0.9, 0.8, 0.7, 0.5], 'columns': list(out[0])}
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in out) + '\n ]\n}\n')
    print(len(out), 'units,', sum(bool(r['beta']) for r in out), 'other than the beta\'s')
