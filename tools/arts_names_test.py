"""Every photon art's own names, before and after a change of the patch (added 2026-12-30, when the table of the effect parts' names moved from 8270D200 to 8297BA00): the art's name in the three languages out of the game's text
files, and the effect files the program asks for, by its own code (821D88B8 with the whole patch, tools/ppc_emu.py) for each part of each art's row in itemTechList; each must lie in the art's own entry of xf_ItemTechAll.afs.
usage: python -X utf8 tools/arts_names_test.py <DATA> <answers.json>      writes the answers, and says which file is not there
       python -X utf8 tools/arts_names_test.py <answers.json> <answers.json>      the same?"""
import json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def listed(d):
    """The names in a pack's list, without reading what it packs."""
    import nbl
    if d[:4] != b'NMLB': return set()
    n, key = struct.unpack_from('>I', d, 12)[0], struct.unpack_from('>I', d, 28)[0]; bf = nbl.Blew(key, False) if key else None; mid = lambda i: d[0x40 + 0x60 * i:0x70 + 0x60 * i]
    return {(bf.block(mid(i)) if bf else mid(i))[:0x20].split(b'\0')[0].decode('latin1') for i in range(n)}


def ask(data):
    import gen, nbl, patch_check, pc_items as P, ppc_emu, unused_weapons as U
    P.DATA = data; g = U.Game(data); E = ppc_emu.Emu(None); im = bytearray(patch_check.image().ljust(0x9A0000, b'\0'))
    import free_space
    for r in gen.patch_rows(): b = free_space.value(r); a = int(r['address'], 16) - 0x82000000; im[a:a + len(b)] = b
    for a in range(0, len(im), 0x1000): E.wr(0x82000000 + a, bytes(im[a:a + 0x1000]))
    asked = []; OBJ, PACK = 0x90000000, 0x90001000
    def loads(E): asked.append(E.rd(E.g[4], 0x40).split(b'\0')[0].decode('latin1')); return 0x12345678
    E.hook[0x821A5B90] = loads; E.hook[0x825EC490] = lambda E: 1; number = lambda n, part: (E.wr(OBJ, bytes(0x100)), E.w(OBJ + 0x14, PACK), asked.clear(), E.call(0x821D88B8, OBJ, n, part), asked[0] if asked else None)[-1]
    f = P.by_name(g.param, 'itemTechList'); r = f.root(); at = f.u32(r + 4); datas = U.C.afs_read(open(os.path.join(data, 'xf_ItemTechAll.afs'), 'rb').read())[0]; inside = {}
    def has(entry):
        if entry not in inside: inside[entry] = listed(datas[entry])
        return inside[entry]
    out = {'numbers': [number(k, 0) for k in range(0x120)], 'rows': {}, 'names': {}}
    others = [x for x in (f.u32(r), r, len(f.d)) if x > at]; end = min(others)      # root: {technics, skills}; a row (family + 2) x 10 + kind
    for i in range((end - at) // 4):
        entry, first = f.u16(at + i * 4), f.u16(at + i * 4 + 2)
        if entry >= len(datas): continue
        have = has(entry); names = [number(first + k, k % 4) for k in range(6)]; out['rows']['%d' % i] = [entry, first, names, [x in have for x in names]]
    codes = sorted({m for p in ('photon_arts', 'added_arts', 'pspi_arts', 'pspi_technics', 'pspi_bullets', 'aoti_bullets', 'bullets', 'item_details') for m in re.findall(r'"(0[456][0-9a-f]{4}00)"', open(os.path.join(P.SHEETS, p + '.json'), encoding='utf-8').read())})
    texts = {}      # each language's lines read once
    for l in U.LANGS:
        for f_ in g.texts[l]: texts[l, f_.name.replace('_%s.' % l, '_AE.')] = P.text_groups(bytes(f_.d))
    for c in codes:
        w = P.text_place(c)
        if w and ('AE', w[0]) in texts: out['names'][c] = [texts[l, w[0]][w[1]][w[2]] if w[1] < len(texts[l, w[0]]) and w[2] < len(texts[l, w[0]][w[1]]) else None for l in U.LANGS]
    return out


if __name__ == '__main__':
    if sys.argv[1].endswith('.json'):
        a, b = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3]); d = [(k, x) for k in a for x in (a[k] if isinstance(a[k], dict) else range(len(a[k]))) if (b[k].get(x) if isinstance(b[k], dict) else b[k][x]) != a[k][x]]
        print('the same: %d numbers, %d rows of arts, %d names' % tuple(len(a[k]) for k in ('numbers', 'rows', 'names')) if a == b else 'DIFFERENT: %s' % d[:10]); sys.exit(a != b)
    o = ask(sys.argv[1]); json.dump(o, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0); R = o['rows']
    print(sum(x is not None for x in o['numbers']), 'effect names;', len(R), 'rows, all of whose first part is there:', sum(v[3][0] for v in R.values()), '; not:', [(k, v[0], v[2][0]) for k, v in R.items() if not v[3][0]][:8]); print(len(o['names']), 'arts have a name;', o['names'].get('04000000'), o['numbers'][225:240])
