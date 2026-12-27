"""The practice mission of cladbot.py: testailments/ailrows.py's Card Check with six creatures, three of them Infinity's (added 2026-12-26). usage: cladrows.py <rows file>"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, '..', 'testailments', 'ailrows.py'), sys.argv[1], 'players'], check=True)
r = json.load(open(sys.argv[1], encoding='utf-8')); [q.update(hpPercent=100) for q in r['lists']['Missions'][0]['ranks']]
for k, v in r['lists'].items():
    if k.endswith(' - Enemies'):
        for x in v:
            if x['block'] == 1: x['enemies'] = [{'enemy': e, 'count': 1, 'level': 70} for e in ('evil-shark', 'astark', 'sand-rappy', 'vahra', 'polty', 'koltova')]
NEW = dict(zip(('vahra', 'bug', 'polty', 'koltova', 'delsaban', 'gohma-dilla'), ('evil-shark', 'astark', 'sand-rappy', 'vahra', 'polty', 'koltova')))
def swap(x):
    if isinstance(x, dict): return {k: NEW[v] if k == 'enemy' and v in NEW else swap(v) for k, v in x.items()}
    return [swap(v) for v in x] if isinstance(x, list) else x
for k, v in r['lists'].items():
    if k.endswith(' - Enemies'):
        for x in v:
            if x['block'] == 1: x.update({q: swap(w) for q, w in x.items() if q != 'enemies'})
json.dump(r, open(sys.argv[1], 'w', encoding='utf-8'))
