"""The practice mission of elementbot.py out of testunused/rows.py's (added 2026-12-29): its name and counter, creatures of every element, and what each leaves. usage: mission.py <rows file> <name> <counter> <sheets folder: a copy, whose
enemy_drops.json says what the creatures leave, as the server has it without a database>"""
import json, sys
F, NAME, COUNTER = sys.argv[1], sys.argv[2], int(sys.argv[3]); r = json.load(open(F, encoding='utf-8')); m = r['lists']['Missions'][0]; old = m['_id']
r['lists'] = {k.replace(old, NAME): v for k, v in r['lists'].items()}; m['_id'] = NAME; m['counter'] = COUNTER; r['boxes'] = {k.replace(old, NAME): v for k, v in r['boxes'].items()}
SKIN = {'grarl-basta': 'ice', 'booma': 'fire', 'delnadian': 'light', 'endrum-vobis': 'dark'}
f = r['lists'][NAME + ' - Enemies'][0]
for e in [e for w in [f] + (f.get('waves') or []) for e in w['enemies']]:
    if e['enemy'] in SKIN: e['element'] = SKIN[e['enemy']]
LEFT = [('01140900', 'Viper'), ('010e0200', 'Rifle'), ('01120800', 'Thunder Cannon'), ('02011b01', 'Baji-senba'), ('02011900', 'Storm Line'), ('02010100', 'Hardline'), ('01110103', 'Launcher'), ('01160a01', 'Card'), ('01170100', 'Duke'), ('01090000', 'Saber')]
foes = [e['enemy'] for e in r['lists'][NAME + ' - Enemies'][0]['enemies']]
if len(sys.argv) > 4:
    p = sys.argv[4] + '/enemy_drops.json'; d = json.load(open(p, encoding='utf-8')); d.pop('drop_rules', None)
    d['rows'] = [r_ for r_ in d['rows'] if r_['enemy'] not in foes] + [dict(id='test-%s-%d' % (f, k), enemy=f, roll=k + 1, item=c, name=n, percent=100, tier='Common', amount=1) for f in foes for k, (c, n) in enumerate(LEFT)]; json.dump(d, open(p, 'w', encoding='utf-8'))
json.dump(r, open(F, 'w', encoding='utf-8'))
