"""What a player's technic does to a creature, played by two players (added 2026-12-26, server/Data/TechnicHits.cs). run.sh starts it. usage: technicbot.py <account> <host> <rows file> on | off
A rod with Foie, Barta, Jellen, Diga; the hits carry the words the game sends. From the damage alone: each technic's percent and each creature's MST (three without an element, MST rates 1, 1.5, 2) come out as the sheets say, no hit misses;
Jellen does no harm yet teaches; a late hit is still its own technic; a word that names nothing ends in a normal hit; a sword's blow after a cast is a blow. off: built with technics_count 0: one damage for every technic, misses."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = ['Foie', 'Barta', 'Jellen', 'Diga']").replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (SWORD, 0x01010000, 1, 'Sword')]").replace('ROD, WAND = 0x7000, 0x7001', 'ROD, WAND, SWORD = 0x7000, 0x7001, 0x7002')
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); wear = lambda i, on=1: (item_action(A, slot(A, i), 1 if on else 2, i), A.drain(.25)); ON = MODE == 'on'
RULES_ = {r['id']: r['value'] for r in sheet('damage_rules')}; SHEET = json.load(open(TOP_ + '/sheets/technic_hits.json', encoding='utf-8')); KIND = {r['id']: r['kind'] for r in sheet('enemies')}; RATE = {r['kind']: r['rate'] for r in SHEET['rows']}; LOW = {w['code']: w for w in SHEET['weapons']}
PC = {r['name']: r['tiers'][0]['attack'] for r in sheet('photon_arts')}; WHO = ('delnadian', 'bil-de-vear', 'fullyen-curtz'); LEVEL = 110; mst = lambda f: int(SHEET['levels'][LEVEL - 1] * RATE[KIND[f]])
# a creature's own element (spawn_fields own_element, 2026-12-29) against the technic's: 10 percent at its first level, and the creature's
OWNEL = next(r['on'] for r in sheet('spawn_fields') if r['id'] == 'own_element'); ELF = {r['row']: r for r in sheet('enemy_forms') if r['from'] <= LEVEL <= r['to']}; NUM = {'none': 0, 'fire': 1, 'ice': 2, 'lightning': 3, 'ground': 4, 'light': 5, 'dark': 6}; OF = {'Foie': 1, 'Barta': 2, 'Diga': 4}
def factor(name, f):
    r = ELF[next(e['row'] for e in sheet('enemies') if e['id'] == f)]; n = NUM[r['element']] if OWNEL else 0; return 1 if not n or (n - 1) // 2 != (OF[name] - 1) // 2 else 1 + (-1 if n == OF[name] else 1) * (10 + r['element_percent']) / 100
def hits(foe, word, button=None, n=70, most=None):
    """{damage: times} of hits that are not critical, the critical ones, those that did nothing"""
    seen, crit, none = {}, [], 0
    for k in range(n):
        if button is not None and k % 20 == 0: cast(button)
        d, st, w, left = blow(A, FOE[foe], A.id, word)
        if not d: none += 1
        elif st & 0x400000: crit.append(d)
        else: seen[d] = seen.get(d, 0) + 1
    C.drain(.02); return seen, crit, none
wear(ROD); link(ROD, NAMES); link(WAND, ['Barta', 'Foie']); stance(False); GOT = {}; nothing = 0
for b, name in enumerate(NAMES):
    if name == 'Jellen': continue
    stance(b > 1)
    for f in WHO: GOT[name, f] = hits(f, ROD | b << 29, b); nothing += GOT[name, f][2]
stance(False); top = {k: max(v[0]) for k, v in GOT.items()}; low = {k: min(v[0]) for k, v in GOT.items()}; print('  ', {' '.join(k): (low[k], top[k]) for k in GOT})
if ON:
    ok('630 hits of Foie, Barta and Diga: none misses', nothing == 0, nothing); w = LOW['01180000']; bad = []
    for name in ('Foie', 'Barta', 'Diga'):
        p = [(top[name, f] * 5 + mst(f)) / factor(name, f) for f in WHO]
        if max(p) - min(p) > 12: bad.append((name, p))
    ok('creatures take their MST off, their element is counted: %s' % dict(zip(WHO, map(mst, WHO))), not bad, bad)
    tp = {(n, f): (top[n, f] * 5 + mst(f)) * 100 / PC[n] / factor(n, f) for n, f in GOT}; ok('the same TP behind all three once their percents (%s) are taken out: %.0f to %.0f' % ([PC[n] for n in ('Foie', 'Barta', 'Diga')], min(tp.values()), max(tp.values())), max(tp.values()) - min(tp.values()) < 6, tp)
    roll = [(top[k] - low[k]) * 500 / PC[k[0]] / factor(*k) for k in GOT]; ok('it rolls over the weapon\'s own %d to %d' % (w['low'], w['high']), all(w['high'] - w['low'] - 5 <= r <= w['high'] - w['low'] + 4 for r in roll), roll)
    crit = [c for k in GOT for c in GOT[k][1]]; ok('critical hits, half as much again at most: %d' % len(crit), crit and all(c <= top[k] * 1.5 + 2 for k in GOT for c in GOT[k][1]))
else: ok('one damage for all three technics on a creature, and some miss', all(len({top[n, f] for n in ('Foie', 'Barta', 'Diga')}) == 1 for f in WHO) and nothing > 0, (top, nothing))
time.sleep(3.6); a = exps(); stance(True); j = hits('rappy', ROD | 2 << 29, 2, 20); stance(False); time.sleep(3.8); e = exps(); harm = sum(j[0].values()) + len(j[1])
ok('Jellen: %d of 20 hits do harm, it learns %d' % (harm, e['Jellen'] - a['Jellen']), (harm == 0) == ON and (0 < e['Jellen'] - a['Jellen'] <= 20 * RULES_['art_exp_per_hit'] if ON else harm * RULES_['art_exp_per_hit'] <= e['Jellen'] - a['Jellen'] <= 20 * RULES_['art_exp_per_hit']), (j, a, e))
F = 'bil-de-vear'; foie = lambda s: s and low['Foie', F] - 6 <= min(s) and max(s) <= top['Foie', F] + 6; barta = lambda s: s and low['Barta', F] - 6 <= min(s) and max(s) <= top['Barta', F] + 6
def after(prep, word, n=12): prep(); s, c, none = hits(F, word, None, n); return s, none
r = after(lambda: (cast(0), cast(1)), ROD); ok('Foie\'s hits after Barta was cast: Foie\'s damage', foie(r[0]), r)
r = after(lambda: (cast(0), wear(SWORD)), ROD); ok('the rod changed for a sword: Foie\'s damage with the rod', foie(r[0]) if ON else r[0], r)
wear(ROD); r = after(lambda: (cast(0), [A.drain(.5) for _ in range(15)]), ROD); ok('7.5 seconds after the cast: Foie\'s damage', foie(r[0]), r)
r = after(lambda: cast(1), 0xFFFFFFFF, 6 if ON else 40); ok('a word that names no weapon: Barta, the last cast, no zero', (barta(r[0]) and not r[1]) if ON else r[0], r)
r = after(lambda: cast(1), ROD | 5 << 29, 6); ok('a button no weapon has: Barta, the last cast, no zero', (barta(r[0]) and not r[1]) if ON else r[0], r)
r = after(lambda: [A.drain(.5) for _ in range(15)], ROD | 5 << 29, 12); ok('the same with nothing cast for 7.5 seconds: a normal hit of before', bool(r[0]), r)
wear(SWORD); q0 = after(lambda: [A.drain(.5) for _ in range(15)], SWORD, 25)[0]; q1 = after(lambda: (wear(ROD), cast(0), wear(SWORD)), SWORD, 25)[0]; ok('a sword\'s blow right after a cast is a sword\'s blow', q0 and set(q0) == set(q1), (q0, q1))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
