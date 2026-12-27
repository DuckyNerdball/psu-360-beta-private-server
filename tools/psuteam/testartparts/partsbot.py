"""The parts of a skill art, played with the words the game sends (added 2026-12-26). run.sh starts it. usage: partsbot.py <account> <host> <rows file> on | off
A Saber with Rising Strike and a Hanzo with Gravity Break at level 15: part 1, 2, 3 each with its own damage, one hit one experience; a plain blow none; a part the art hasn't got counts as the first. off: built with art_parts_count 0."""
import os, sys
MODE = sys.argv.pop(); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testunits/unitsbot.py'; s_ = open(HERE_, encoding='utf-8').read(); sys.argv.append('off')
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1).replace("s_ = open(HERE_, encoding='utf-8').read()", "s_ = open(HERE_, encoding='utf-8').read().replace('\"Level\":1,\"Exp\":0}', '\"Level\":15,\"Exp\":0}')"); exec(compile(s_[:s_.index("if MODE == 'show'")].replace('MODE = sys.argv.pop(); ', 'sys.argv.pop(); ', 1), 'unitsbot', 'exec'))
PARTS = {r['name']: r['parts'] for r in json.load(open(HERE + '/../sheets/art_parts.json', encoding='utf-8'))['rows']}; ROWS = {r['name']: r for r in sheet('photon_arts')}; ON = MODE == 'on'
GEAR.clear(); GEAR.update({'Saber': '01090000', 'Hanzo': '01010600', 'Sword': '01010000', 'Knuckles': '01020000'}); LINK = {'Saber': 'Rising Strike', 'Hanzo': 'Gravity Break', 'Sword': 'Gravity Break', 'Knuckles': 'Bogga Ranpa'}      # the last a PSP art with three parts from level 11 (tools/pspi_arts.py)
bag = give([], 0x7100); A = make(1, bag, ['Rising Strike', 'Gravity Break', 'Bogga Ranpa'], level=70); A.ids = {b[3]: b[0] for b in bag}; A.pp = {}; ALL = [A]; mission(ALL); index = [a['Name'] for a in A.account()['Arts']]
RULES = {r['id']: r['value'] for r in sheet('damage_rules')}; LEVEL = min(15, next(r for r in sheet('art_caps') if r.get('job') == 0)['skill_cap'])
band = lambda b, step: b[0] + int((b[1] - b[0]) * step / 9 + .5)
def percent(art, level, part):
    t, s = (level - 1) // 10, (level - 1) % 10; r = ROWS[art]['tiers'][t]; first = band(r['wiki_attack'], s) if 'wiki_attack' in r else r['attack'] + r['attack_growth'] * s
    if part == 1: return first
    x = PARTS[art][t][part - 2]; return first if x is None else band(x['wiki'], s) if 'wiki' in x else x['attack'] + x['growth'] * s


def exp(name): return next(a['Exp'] for a in A.account()['Arts'] if a['Name'] == name)
for weapon, art in LINK.items():
    wear(A, weapon); item_action(A, place(A, weapon), 3, A.ids[weapon], index.index(art), 0); A.drain(.3); i = A.ids[weapon]; got = {p: plain(A, 'polty', i | p << 29) for p in range(4)}
    strong = 1.2 if weapon == 'Hanzo' else 1; want = {p: percent(art, LEVEL, p) * strong for p in (1, 2, 3)}
    # damage = (attack x percent - DFP) x .2: from the plain blow and part 1 the others follow
    base = (got[1] - got[0]) * 5 / (want[1] / 100 - 1) if want[1] != 100 else 0; follows = {p: got[0] + base * (want[p] / 100 - 1) * .2 for p in (2, 3)}
    ok('%s with %s level %d: plain %d, part 1 %d (%d%%), part 2 %d (%d%%), part 3 %d (%d%%)' % (weapon, art, LEVEL, got[0], got[1], want[1], got[2], want[2], got[3], want[3]), got[1] > got[0] and (all(abs(got[p] - follows[p]) <= 2.5 for p in (2, 3)) if ON else got[2] == got[3] == got[0]), follows)
for part, more in ((0, 0), (1, 1), (2, ON), (3, ON)):
    wear(A, 'Saber'); time.sleep(3.6); e0 = exp('Rising Strike'); hits = 0
    for _ in range(10): d, st, word, left = blow(A, FOE['koltova'], A.id, A.ids['Saber'] | part << 29); hits += d > 0
    A.drain(.2); time.sleep(3.8); e1 = exp('Rising Strike'); per = RULES['art_exp_per_hit']; ok('part %d: %d blows that hurt teach %d' % (part, hits, e1 - e0), e1 - e0 == (hits * per if more else 0), (e0, e1, per))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
