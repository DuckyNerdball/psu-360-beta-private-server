"""sheets/shield_stats.json: what a line shield gives besides DFP, EVP and MST, and the sets of a weapon and a shield (added 2026-12-26). Dev tool, never shipped.
usage: python -X utf8 tools/shield_stats.py [<DATA folder of the game>]
A shield's row (itemShieldParam, 0x18 bytes, 823E2E40): +4 ATP, +6 TP, +8 DFP, +A MST, +C ATA, +E EVP, +10 STA, +13 its number for sets. A weapon's row (itemWeaponParam, 0x40 bytes): +16 high half: when its bonus counts (0 always,
2 with the shield whose number is at +17; 1 and 3 to 6, with the other hand's weapon and with units, no weapon has: 823A7E00), +1C the bonus: ATP, DFP, ATA, EVP, STA, LUCK, TP, MST (823A9360). AOTI keeps the bonuses in
itemCombinationParam: the same six sets with the same numbers (its Rayharod names row 5, Mukpat's; row 6, its own, is named by nothing: taken as a slip)."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_items as P      # noqa: E402

SHEET = os.path.join(P.SHEETS, 'shield_stats.json')
GIVES, BONUS = [('atp', 4), ('tp', 6), ('ata', 0xC), ('sta', 0x10)], ['atp', 'dfp', 'ata', 'evp', 'sta', 'luck', 'tp', 'mst']


def shields(files):
    out = {}
    for f in files:
        if f.name.startswith('itemShieldParam_'):
            n, at = f.u32(f.root()), f.u32(f.root() + 4)
            out.update({'0201%02x%02x' % (i, int(f.name[16:18]) - 1): bytes(f.d[at + i * 0x18:at + i * 0x18 + 0x18]) for i in range(n)})
    return out


def weapons(files):
    for f in files:
        if not f.name.startswith('itemWeaponParam_'): continue
        r, d = f.root(), bytes(f.d)
        for v in range(4):
            t = f.u32(r + 8 + v * 4)
            for n in range(0xE if t else 0):
                i = struct.unpack_from('b', d, r + 0x18 + n + v * 0xE)[0]
                if i >= 0: yield '01%02x%02x%02x' % (int(f.name[16:18]), n, v), d[t + i * 0x40:t + i * 0x40 + 0x40]


def main(data):
    now, beta = P.read_nbl(os.path.join(data, P.PARAM)), shields(P.read_nbl(P.original(P.PARAM)))
    names = {r['item']: r['name'] for r in json.load(open(os.path.join(P.SHEETS, 'item_catalog.json'), encoding='utf-8'))['rows']}
    names.update({r['item'].lower(): r['name'] for r in P.read_json(os.path.join(P.DEV, 'Imported Items.json'), [])})
    nums = lambda row: {k: struct.unpack_from('>h', row, at)[0] for k, at in GIVES}; S = shields(now); rows, sets = [], []
    for c, r in S.items():
        g, b = nums(r), nums(beta[c]) if c in beta else {}
        if any(g.values()) or any(b.values()): rows.append({'code': c, 'name': names.get(c, ''), 'gives': g, 'beta': {k: v for k, v in b.items() if v != g[k]}})
    for c, r in weapons(now):
        b = {k: v for k, v in zip(BONUS, struct.unpack_from('>8h', r, 0x1C)) if v}
        if not b: continue
        when = r[0x16] >> 4; mate = [s for s, x in S.items() if x[0x13] == r[0x17]] if when == 2 else []
        if when not in (0, 2) or when == 2 and len(mate) != 1: raise SystemExit('%s: a set of a kind no weapon had (%d, %s)' % (c, when, mate))
        sets.append({'weapon': c, 'name': names.get(c, ''), 'shield': mate[0] if mate else '', 'shield_name': names.get(mate[0], '') if mate else 'always', 'gives': b})
    head = {'sheet': 'shield_stats', 'about': ' '.join(__doc__.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(__doc__.split('of the game>]\n')[1].split()) + ' Played by server/Data/Shields.cs; damage_rules shields_count. beta: what the beta\'s own row says where AOTI\'s, which the game has now, differs.',
            'columns': ['code', 'name', 'gives', 'beta'], 'set_columns': ['weapon', 'name', 'shield', 'shield_name', 'gives']}
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ],\n "sets": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in sets) + '\n ]\n}\n')
    print(len(S), 'shields,', len(rows), 'give something here,', sum(bool(r['beta']) for r in rows), "other than the beta's;", len(sets), 'sets:', [(s['name'], s['shield_name'], s['gives']) for s in sets])


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else P.DATA)
