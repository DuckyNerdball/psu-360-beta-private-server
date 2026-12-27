"""The parts of skill arts in both programs against sheets/art_parts.json and photon_arts.json (added 2026-12-26), run in tools/ppc_emu.py on the files of a DATA folder: the word the player's game makes for each step of an
attack (821E2738), and what Sega's server takes for each part of every art at every level (823E01B0). And no art mixes Sega's numbers with the wiki's. usage: python -X utf8 tools/art_parts_test.py <DATA folder> [<program>]"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unused_weapons_test as T, pc_items as P      # noqa: E401, E402

E = T.E; load = lambda n: json.load(open(os.path.join(P.SHEETS, n + '.json'), encoding='utf-8')); OBJ, OUT, VT, NONE = 0x50700000, 0x50701000, 0x50702000, 0x50703000; bad = n = 0
E.w(OBJ + 0x30, 0x1234); words = []
for step in range(6): E.w(OUT, 0); E.call(0x821E2738, OBJ, OUT, step); words.append(E.u(OUT, 4))
print('steps 0 to 5 of an attack send', ' '.join('%08X' % w for w in words)); bad += words != [0x1234] * 3 + [0x20001234, 0x40001234, 0x60001234]
E.wr(NONE, bytes.fromhex('386000004E800020')); E.w(T.ITEMS, VT); [E.w(VT + o, NONE) for o in (0x28, 0x34)]
for f in range(1, 14): E.w(T.ITEMS + (f + 0x1E) * 4, next(v for k, v in T.item.items() if k.startswith('itemSkillParam_%02d' % f)))
parts = {r['code']: r['parts'] for r in load('art_parts')['rows']}
for a in load('photon_arts')['rows']:
    if a['category'] != 'skill': continue
    for level in range(1, 31):
        t, s = a['tiers'][(level - 1) // 10], (level - 1) % 10
        for part in (1, 2, 3):
            E.wr(OUT, bytes(0x20)); ok = E.call(0x823E01B0, T.ITEMS, OUT, a['family'], a['kind'], level - 1, 0, part) & 0xFF; got = struct.unpack('>hh', E.rd(OUT + 4, 4)); x = (t['attack'], t['attack_growth']) if part == 1 else None
            if part > 1: r = parts.get(a['code'], [[None, None]] * 3)[(level - 1) // 10][part - 2]; x = (r['attack'], r['growth']) if r else (0, 0)
            want = (x[0] + x[1] * s, t['accuracy'] + t['accuracy_growth'] * s); n += 1
            if not ok or got != want: bad += 1; print('BAD', a['name'], level, part, got, want) if bad < 9 else None
for a in load('photon_arts')['rows']:      # one scale an art: where part 1 has the wiki's numbers the later parts have too, and where it has Sega's they have Sega's
    if a['category'] != 'skill' or a['code'] not in parts: continue
    for i, t in enumerate(a['tiers']):
        for q, x in enumerate(parts[a['code']][i]):
            if x and (('wiki' in x) != ('wiki_attack' in t) or 'wiki' in x and not (x.get('from') and 0 < x['wiki'][0] <= x['wiki'][1])): bad += 1; print('BAD two scales:', a['name'], 'tier', i + 1, 'part', q + 2, x, t.get('wiki_attack'))
print('%d parts of arts at a level: %s' % (n, 'as Sega\'s server reads them' if not bad else '%d wrong' % bad)); sys.exit(bool(bad))
