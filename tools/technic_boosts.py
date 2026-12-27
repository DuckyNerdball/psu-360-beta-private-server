"""sheets/technic_boosts.json: what the technics that strengthen give (added 2026-12-27). Dev tool, never shipped.
usage: python -X utf8 tools/technic_boosts.py <DATA folder of the game> <folder with AOTI 360's ga_ItemParam.nbl>
A row of itemTechParam has its status at +18, a place in 8203B280, and its level at +19 (823E1340, 823ABB20); the head's kind 2 is a technic that strengthens. word: the status, as in ailments.json; 8000000 and 10000000 are shields that swallow blows and
shots, or technics (823A9E30, 823A9F48): as many as the level less one. levels: at technic level 1, 11 and 21. The beta's and AOTI's rows are the same, their PP too."""
import json, os, struct, sys
OWN = __doc__      # the source run below has a text of its own
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, 'player_ailments.py'), encoding='utf-8').read(); exec(compile(src[:src.index('IMPORTED = ')], 'player_ailments', 'exec'))

def pp(F, family, kind, aoti):
    d = one(F, 'itemTechParam_%02d' % family); r = u(d, 8); tiers, t = u(d, r), u(d, r + (0x10 if aoti else 0xC)); empty = next((k for k in range(u(one(SEGA, 'itemTechParam_%02d' % family), u(one(SEGA, 'itemTechParam_%02d' % family), 8) + 4)) if beta_empty(family, k)), 99); k = kind - (1 if aoti and kind > empty else 0)
    return [struct.unpack_from('>H', d, t + (k * tiers + j) * 0x20 + 0x16)[0] for j in range(3)]


rows = []
for a in load('photon_arts'):
    if a['category'] != 'technic' or int(a['tiers'][0]['head'][2:4], 16) & 15 != 2: continue
    b, n = technic(SEGA, a['family'], a['kind'], 0), technic(AOTI, a['family'], a['kind'], 1); assert b == n and pp(SEGA, a['family'], a['kind'], 0) == pp(AOTI, a['family'], a['kind'], 1), (a['name'], b, n)
    assert len({x[0] for x in b}) == 1; rows.append({'code': a['code'], 'name': a['name'], 'word': '%X' % BITS[b[0][0]], 'levels': [x[1] for x in b], 'pp': pp(SEGA, a['family'], a['kind'], 0)})
head = {'sheet': 'technic_boosts', 'about': ' '.join(OWN.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(OWN.split('ga_ItemParam.nbl>\n')[1].split()) + ' Played by server/Data/TechnicBoosts.cs; damage_rules technic_boosts.', 'columns': list(rows[0])}
with open(os.path.join(SHEETS, 'technic_boosts.json'), 'w', encoding='utf-8', newline='\n') as o: o.write(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in rows) + '\n ]\n}\n')
for r in rows: print(r)
