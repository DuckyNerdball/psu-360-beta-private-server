"""The practice mission of sourcebot.py (added 2026-12-26): Card Check under a name that begins with Rainbow Beast, ten creatures that give units, at a level, and three boxes: the one after that mission (list 4, number 21), an ordinary one, and another mission's. usage: rows.py <rows file> <level>"""
import json, sys
FOES = ('sinowa-hidoki', 'jarba', 'polavohra', 'tengohg', 'kagajibari', 'rogues-female', 'gaozoran', 'olgohmon', 'distova', 'pannon')
r = json.load(open('E:/psu-work/lumia/scenes/work/card_rows.json', encoding='utf-8')); K, N = 'Card Check', 'Rainbow Beast Test'
L = {k.replace(K, N): v for k, v in r['lists'].items() if k.rsplit(' - ', 1)[0] == K}; L['Missions'] = [m for m in r['lists']['Missions'] if m['_id'] == K]; L['Missions'][0]['_id'] = N
for q in L['Missions'][0]['ranks']: q.update(requiredLevel=0, enemyLevel=int(sys.argv[2]), damagePercent=10, hpPercent=100, partyMin=1, partyMax=6)
v = L[N + ' - Enemies']; first = sorted((x for x in v if x['block'] == 1), key=lambda x: x['_id'])[0]; first['enemies'] = [{'enemy': e, 'count': 1} for e in FOES]; first['waves'] = [{'enemies': first['enemies']}]; L[N + ' - Enemies'] = [first] + [x for x in v if x['block'] != 1]
box = lambda i, t, n: {'_id': 'b1-box-%d' % (i + 1), 'block': 1, 'place': 'rainbow-beast-test-1', 'x': 600.0 + 20 * i, 'y': -88.0, 'z': 90.0, 'facing': 0.0, 'locked': False, 'model': 10, 'modelName': 'container', 'hits': 1, 'dropTable': t, 'dropType': n, 'showFlag': 32, 'id': 768 + i}
json.dump({'lists': L, 'boxes': {N: [box(0, 4, 21), box(1, 0, 0), box(2, 4, 39)]}}, open(sys.argv[1], 'w', encoding='utf-8'))
