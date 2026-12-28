"""The practice mission of unusedbot.py: Card Check with ten creatures of level 80 that drop unused weapons, four times their health (added 2026-12-26). usage: rows.py <rows file to write> [level]"""
import json, os, sys
LEVEL = int(sys.argv[2]) if len(sys.argv) > 2 else 80
r = json.load(open('E:/psu-work/lumia/scenes/work/card_rows.json', encoding='utf-8')); K = 'Card Check'; r['lists'] = {k: v for k, v in r['lists'].items() if k == 'Missions' or k.rsplit(' - ', 1)[0] == K}
r['lists']['Missions'] = [m for m in r['lists']['Missions'] if m['_id'] == K]
for q in r['lists']['Missions'][0]['ranks']: q.update(requiredLevel=0, enemyLevel=LEVEL, damagePercent=10, hpPercent=int(os.environ.get('FOE_HP', 400)), partyMin=1, partyMax=6)
v = r['lists'][K + ' - Enemies']; first = sorted((x for x in v if x['block'] == 1), key=lambda x: x['_id'])[0]
first['enemies'] = [{'enemy': e, 'count': 1} for e in (os.environ['FOES'].split() if 'FOES' in os.environ else (('svaltus', 'shagreece', 'gaozoran', 'delsaban', 'sendillan', 'drua-gohra', 'vahra', 'polty', 'koltova', 'pannon') if os.environ.get('BATCH', '1') == '1' else ('polavohra', 'galvapas', 'golmoro', 'bal-soza', 'gaozoran', 'jarba', 'drua-gohra', 'bul-buna', 'shagreece', 'bil-de-vear')))]; first['waves'] = [{'enemies': first['enemies']}]
if 'BOX_AT' in os.environ:      # one box in block 1, this far from the creatures: "dx dz" (added 2026-12-27)
    dx, dz = map(float, os.environ['BOX_AT'].split()); like = next(x for l in r['boxes'].values() for x in l if not x.get('waitsFlag')); r['boxes'] = {K: [dict(like, _id='test-box', block=1, place='card-check-1', showFlag=0xFFFF, id=0x300, x=first['x'] + dx, y=first['y'], z=first['z'] + dz)]}
if 'BLOCK_2' in os.environ: v.append(dict(first, _id='b2-fight-1', block=2))      # the same creatures in block 2 as well (added 2026-12-27)
r['lists'][K + ' - Enemies'] = [first] + [x for x in v if x['block'] != 1]; json.dump(r, open(sys.argv[1], 'w', encoding='utf-8'))
