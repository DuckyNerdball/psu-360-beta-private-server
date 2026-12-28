"""Creatures that are harder or softer in one place (added 2026-12-27; sheets/enemy_part_defence.json, server/Data/EnemyPartDefence.cs).
usage: python -X utf8 tools/enemy_part_defence.py <DATA folder of the patched game> <folder of the beta's Param files with found.json> <types.json of our own types>
Read only. A hit (C2S 0E00) names at +0x18 the part of the target it struck: the number of the collision shape (821705F8 asks the target, 823324C0 gives the shape's own number). Sega's server takes that row of the creature's Param file,
root +0xC -> +0xC, rows of 0x38 = 14 multipliers, and multiplies its DFP by +8 and its MST by +0x20 (823AD920). Every part of every creature has 1 there but the ones written here, and no MST but 1."""
import collections, importlib.util, json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SHEETS = os.path.join(HERE, '..', 'sheets'); DFP, MST, ROW = 8, 0x20, 0x38


def parts(d, pos):
    """[(DFP, MST)] of the parts of one Param file at its place in its archive; the list ends where the next one begins"""
    u = lambda o: struct.unpack_from('>I', d, o)[0]
    root = u(8); lists = [u(root + 4 * i) - pos for i in range(4)]; head = [u(lists[3] + 4 * i) - pos for i in range(4)]; at = head[3]
    end = min([x for x in lists + head + [len(d)] if x > at]); out = []
    for i in range((end - at) // ROW):
        x = struct.unpack_from('>14f', d, at + ROW * i)
        if not all(0 <= v <= 100 for v in x): break
        out.append((x[DFP // 4], x[MST // 4]))
    return out


def main():
    data, params, types = sys.argv[1:4]; spec = importlib.util.spec_from_file_location('nbl', os.path.join(HERE, 'nbl.py')); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
    found = json.load(open(os.path.join(params, 'found.json'))); names, rows, seen, none = {}, [], 0, []
    for r in json.load(open(os.path.join(SHEETS, 'enemy_forms.json'), encoding='utf-8'))['rows']: names.setdefault(r['kind'], r['name'])
    packs = {t['kind']: t['pack'] for t in json.load(open(types, encoding='utf-8')).values()}
    for kind in sorted(k for k in names if k < 136):
        if kind in packs: a = N.read(os.path.join(data, packs[kind])); e = [x for x in a['files'] if re.match(r'(Param.+|p)\.ynr$', x['name'])][0]; pos = e['pos']; d = a['body'][pos:pos + e['size']]
        elif names[kind] in found: d, pos = open(os.path.join(params, 'Param%s.ynr' % names[kind]), 'rb').read(), found[names[kind]]['pos']
        else: none.append(names[kind]); continue
        L = parts(d, pos); assert L, names[kind]; seen += 1
        for i, (dfp, mst) in enumerate(L):
            assert mst == 1, (names[kind], i, mst)
            if dfp != 1: rows.append(collections.OrderedDict([('kind', kind), ('name', names[kind]), ('part', i), ('parts', len(L)), ('dfp', dfp)]))
    doc = collections.OrderedDict([('sheet', 'enemy_part_defence'), ('about', 'Creatures that are harder or softer in one place (added 2026-12-27). Written by tools/enemy_part_defence.py. kind: the number the game knows the creature by; part: what a hit names at +18; parts: how many it has; dfp: '
        'what its DFP is multiplied by there (823AD920). All other parts of all %d creatures read have 1, and no part changes MST. damage_rules part_defence.' % seen), ('columns', ['kind', 'name', 'part', 'parts', 'dfp'])])
    with open(os.path.join(SHEETS, 'enemy_part_defence.json'), 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(doc, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r) for r in rows) + '\n ]\n}\n')
    print(seen, 'creatures read, without a file:', none); print(rows)


if __name__ == '__main__': main()
