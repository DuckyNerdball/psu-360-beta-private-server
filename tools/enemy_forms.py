"""sheets/enemy_forms.json: every form of every enemy level table row, the element skins it has and the element it carries (added 2026-12-23).

usage: python -I tools/enemy_forms.py <psu_demo.pe> <beta DATA folder> <params folder> [types.json of our own types]
       python -I tools/enemy_forms.py elements <folder> check | write     only the elements of AOTI's own types (sheets/own_types.json), read from their files there: the game's DATA (su_en_own_*.nbl) or AOTI's (added 2026-12-29)

Read only on the game's files. One row = one form of one EnemyLVTable row (su_EnemyLVTableZN.nbl, picked by the enemy's level in 823D2DA8):
- skins: the elements the form's type has a texture package for (type table 8273DBC8 by kind; its package entries {package, element 0-6, ...};
  823D1040 turns the element into the bit an enemy file's entry holds at +2, 82338860 loads the packages whose bit is asked for).
- element: what the form carries when its entry asks for neutral (bit 1): its Param file's byte +0x5C (823320A0). An entry with another element
  makes it carry that one instead (823D10A8: the same bytes as sheets/elements.json).
- element_percent: the level row's word at +0x14 (5 at every level) x the Param file's rate at +0x24, as 823AD920 and 823AD088 do.
- rows from 256 on are "this kind at any level" (row = 256 + kind, the game_patch rows enemy-kind-direct-*): one form each, 1-200, with that kind's
  skins. A kind of our own (types.json: kind, name, elements 0-6) gets its skins from there; without the file those rows stay as they are. Its element is sheets/own_types.json's, which `elements` reads from the creature's
  own Param file like every other's: until 2026-12-29 it came from types.json, where 32 of the 36 had none and Ubakrada the wrong one.
server/Data/SpawnFields.cs reads the sheet (Zones.EnemyForms)."""
import collections, importlib.util, json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE, TYPES, KINDS = 0x82000000, 0x8273DBC8, 94
SKINS = ['none', 'fire', 'ice', 'lightning', 'ground', 'light', 'dark']         # an element's number in the type table, bit = 1 << number
BYTES = {0: 'none', 1: 'fire', 9: 'ice', 2: 'lightning', 10: 'ground', 4: 'light', 12: 'dark'}


def param_of(body, pos):
    """Where a Param file's numbers begin (eleven rates, one after the other), or None: in AOTI's packs it is Param<name>.ynr, in the game's own packs of them p.ynr"""
    if len(body) < 0x70: return None
    root = struct.unpack('>I', body[8:12])[0]
    for r in (root, root - pos):
        if not 0 <= r < len(body) - 4: continue
        a = struct.unpack('>I', body[r:r + 4])[0] - pos
        if 0 <= a < len(body) - 0x60 and all(0 <= v < 50 for v in struct.unpack('>11f', body[a:a + 44])): return a


def elements(folder, write):
    """The 36 kinds AOTI brought: each one's element out of its own file, into own_types.json and enemy_forms.json"""
    spec = importlib.util.spec_from_file_location('nbl', os.path.join(HERE, 'nbl.py')); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
    plain = lambda s: s.lower().replace('_', '').replace('-', ''); found = {}
    for f in sorted(os.listdir(folder)):
        if not f.startswith('su_en_') or not f.endswith('.nbl') or f.startswith('su_en_psp_'): continue
        try: a = N.part(open(os.path.join(folder, f), 'rb').read())
        except Exception: continue
        for x in a['files']:
            m = re.match(r'Param(.+)\.ynr$', x['name']); own = re.match(r'su_en_own_(.+)\.nbl$', f)
            if not (m or own and x['name'] == 'p.ynr'): continue
            b = a['body'][x['pos']:x['pos'] + x['size']]; at = param_of(b, x['pos'])
            if at is not None: found[plain(own.group(1) if own else m.group(1))] = BYTES[b[at + 0x5C]]
    path = lambda n: os.path.join(ROOT, 'sheets', n + '.json'); load = lambda n: json.load(open(path(n), encoding='utf-8'), object_pairs_hook=collections.OrderedDict)
    types = load('own_types'); lost = [r['enemy'] for r in types['rows'] if plain(r['enemy']) not in found]
    if lost: raise SystemExit('no Param file of theirs in %s: %s' % (folder, ', '.join(lost)))
    want = {r['kind']: found[plain(r['enemy'])] for r in types['rows']}; other = [r['enemy'] for r in types['rows'] if r.get('element') != want[r['kind']]]; t = open(path('enemy_forms'), encoding='utf-8', newline='').read()
    forms = {r['kind']: r for r in json.loads(t)['rows']}; wrong = ['%s %s -> %s' % (forms[k]['name'], forms[k]['element'], v) for k, v in want.items() if forms[k]['element'] != v]
    print('%d creatures of AOTI\'s; own_types.json differs for %d, enemy_forms.json for %d%s' % (len(want), len(other), len(wrong), ': ' + ', '.join(wrong) if wrong else ''))
    if not write: sys.exit(bool(other or wrong))
    for r in types['rows']: r['element'] = want[r['kind']]
    if 'element' not in types['columns']: types['columns'].append('element')
    open(path('own_types'), 'w', encoding='utf-8', newline='\n').write(json.dumps(types, indent=2, ensure_ascii=False) + '\n')
    def line(m):
        r = json.loads(m.group(2)); return m.group(0) if r['kind'] not in want else m.group(1) + m.group(2).replace('"element": "%s"' % r['element'], '"element": "%s"' % want[r['kind']])
    open(path('enemy_forms'), 'w', encoding='utf-8', newline='').write(re.sub(r'(?m)^( *)(\{"id": .*?\})(?=,?\r?$)', line, t))


def main():
    if sys.argv[1] == 'elements': return elements(sys.argv[2], sys.argv[3] == 'write')
    exe, data, params = sys.argv[1:4]
    D = open(exe, 'rb').read()
    u = lambda a: struct.unpack('>I', D[a - BASE:a - BASE + 4])[0]
    text = lambda a: D[a - BASE:D.find(b'\0', a - BASE)].decode('ascii')
    spec = importlib.util.spec_from_file_location('nbl', os.path.join(HERE, 'nbl.py'))
    N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
    a = N.part(open(os.path.join(data, 'su_EnemyLVTableZN.nbl'), 'rb').read())
    f = next(x for x in a['files'] if x['name'] == 'EnemyLVTable.ynr')
    lv, pos = a['body'][f['pos']:f['pos'] + f['size']], f['pos']
    root = struct.unpack('>I', lv[8:12])[0]
    rp, count = struct.unpack('>II', lv[root:root + 8]); rp -= pos
    found = json.load(open(os.path.join(params, 'found.json')))
    levels = open(os.path.join(params, 'EnemyLevelBaseParam.ynr'), 'rb').read()
    share = {struct.unpack('>h', levels[0x10 + l * 0x18 + 0x14:0x10 + l * 0x18 + 0x16])[0] for l in range(1, 201)}
    assert len(share) == 1, 'the element percent differs by level: give it a column of its own'
    share = share.pop()
    rows = []
    for r in range(count):
        for k in range(4):
            kind, lo, hi = struct.unpack('>IHH', lv[rp + 0x20 * r + 8 * k:rp + 0x20 * r + 8 * k + 8])
            if kind == 0xFFFFFFFF or kind >= KINDS or not u(TYPES + 4 * kind):
                continue
            p = u(TYPES + 4 * kind)
            packs = [struct.unpack('>i', struct.pack('>I', u(u(p) + 16 * i + 4)))[0] for i in range(u(p + 4))]
            skins = sorted({e for e in packs if e >= 0} | {0})
            name = text(u(u(p + 0x170) + 4 * u(p + 0x174)))                     # +0x16C: {package, list of names, which}
            assert name.startswith('Param') and name.endswith('.ynr'), name
            name = name[5:-4]
            d = open(os.path.join(params, 'Param' + name + '.ynr'), 'rb').read()
            at = struct.unpack('>I', d[8:12])[0]
            at = struct.unpack('>I', d[at:at + 4])[0] - found[name]['pos']
            rows.append(collections.OrderedDict([('id', 'row-%d-%d' % (r, k + 1)), ('row', r), ('kind', kind), ('name', name), ('from', lo), ('to', hi),
                ('skins', [SKINS[e] for e in skins]), ('element', BYTES[d[at + 0x5C]]), ('element_percent', int(share * struct.unpack('>f', d[at + 0x24:at + 0x28])[0]))]))
    form = lambda k, name, skins, el, pct: collections.OrderedDict([('id', 'kind-%d' % k), ('row', 256 + k), ('kind', k), ('name', name), ('from', 1), ('to', 200),
                                                                   ('skins', skins), ('element', el), ('element_percent', pct)])
    direct = {r['kind']: form(r['kind'], r['name'], r['skins'], r['element'], r['element_percent']) for r in reversed(rows)}
    if len(sys.argv) > 4:
        theirs = {r['kind']: r['element'] for r in json.load(open(os.path.join(ROOT, 'sheets', 'own_types.json'), encoding='utf-8'))['rows']}
        for t in json.load(open(sys.argv[4], encoding='utf-8')).values():
            if t['kind'] not in direct:
                direct[t['kind']] = form(t['kind'], t['name'], [SKINS[e] for e in sorted(set(t['elements']) | {0})], theirs[t['kind']], share)
    else:
        for r in json.load(open(os.path.join(ROOT, 'sheets', 'enemy_forms.json'), encoding='utf-8'))['rows']:
            if r['row'] >= 256:
                direct.setdefault(r['kind'], r)
    rows += [direct[k] for k in sorted(direct)]
    sheet = collections.OrderedDict([('sheet', 'enemy_forms'), ('about', "Every form of every enemy level table row (one row = one form, picked by the enemy's level), written by "
        "tools/enemy_forms.py from the game's own files, generated into Zones.EnemyForms. skins: the elements it has textures for, which is what an enemy group's element can ask for "
        "(server/Data/SpawnFields.cs sends neutral for any other). Rows from 256 on: 256 + a kind, that kind at any level. element: what it carries as a neutral one (its Param file, +0x5C). element_percent: the level row x its Param rate."),
        ('columns', ['id', 'row', 'kind', 'name', 'from', 'to', 'skins', 'element', 'element_percent']), ('rows', rows)])
    with open(os.path.join(ROOT, 'sheets', 'enemy_forms.json'), 'w', encoding='utf-8', newline='\n') as out:
        out.write(json.dumps({k: v for k, v in sheet.items() if k != 'rows'}, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n'
                  + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    print(len(rows), 'forms;', sum(len(r['skins']) - 1 for r in rows), 'coloured skins')


if __name__ == '__main__':
    main()
