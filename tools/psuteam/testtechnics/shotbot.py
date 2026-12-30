"""The guns' shots by Sega's sum with AOTI's rows, played by two players in a mission (added 2026-12-27, server/Data/BulletRows.cs). run.sh with BOT=shotbot (it sets the creatures' level and health). usage: shotbot.py <account> <host> <rows file> on | off
A handgun with no bullet, Burning, Rising and Dark Hit on a light and a dark creature; a bow on one with little and one with much defence; how often a plain shot misses; what Boma Duranga costs. off: built with bullets_count 0."""
import os, sys
MODE = sys.argv[-1]; ON = MODE == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
HAND, BOW, BOMA = 0x7101, 0x7102, 0x7103; GUNS = [(HAND, 0x01140000, 1, 'Handgun'), (BOW, 0x01100000, 1, 'Bow'), (BOMA, 0x01110902, 1, 'Gur Bazga')]; NM = ['Burning Hit', 'Rising Hit', 'Dark Hit', 'Ensei-sou', 'Boma Duranga']
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", 'NAMES = %r' % NM).replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), %s]" % ', '.join(map(repr, GUNS)))
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.25))
def shoot(foe, gun, n=60):
    """(the damage of a hit that is not critical, how many missed, how many were fired)"""
    seen = set(); miss = 0
    for k in range(n):
        d, st, w, left = blow(A, FOE[foe], A.id, gun); miss += bool(st & 0x10)
        if d and not st & 0x400000 and not w & 0x7FF000: seen.add(d)
        if k % 20 == 0: C.drain(.01)
    return max(seen) if seen else 0, miss, n
SCALE = next(r['value'] for r in sheet('damage_rules') if r['id'] == 'damage_scale'); wear(HAND); got = {}
for f in ('rappy', 'delsaban'): got[f, 'plain'] = shoot(f, HAND, 200)
for name in NM[:3]:
    link(HAND, [name])
    for f in ('rappy', 'delsaban'): got[f, name] = shoot(f, HAND)
print('  ', got); rows = {r['name']: r['tiers'][0] for r in sheet('photon_arts') if r['name'] in NM}; new = {r['name']: r['tiers'][0] for r in sheet('aoti_bullets') if r['name'] in NM}; atk = {n: (new if ON else rows)[n]['attack'] / 100 for n in NM}; part = {n: bytes.fromhex(new[n]['head'])[7] for n in NM}      # the element's percent, 12 for a handgun's
PCT = 5 if next(r['on'] for r in sheet('spawn_fields') if r['id'] == 'own_element') else 0      # every creature's own element counts Sega's 5 percent more (2026-12-29)
for f, good, ill in (('rappy', 'Dark Hit', 'Rising Hit'), ('delsaban', 'Rising Hit', 'Dark Hit')):
    guard = next(r['dfp'] for r in sheet('enemy_levels') if r['level'] == 70) * next(r['dfp_rate'] for r in sheet('enemies') if r['id'] == f) * SCALE; plain = got[f, 'plain'][0]; times = {n: (got[f, n][0] + guard) / (plain + guard) for n in NM[:3]}
    fits = lambda n, side: any(abs((atk[n] + l / 100) * (1 + side * (part[n] + l + PCT) / 100) - times[n]) < .012 for l in range(4))      # a bullet learns while it is fired: 1 percent more of both a level
    ok('%s: plain %d, Burning Hit %d; %s, its opposite, %d, %s, its own element, %d; before defence %s' % (f, plain, got[f, 'Burning Hit'][0], good, got[f, good][0], ill, got[f, ill][0], {n: round(t, 3) for n, t in times.items()}), fits('Burning Hit', 0) and fits(good, 1 if ON else 0) and fits(ill, -1 if ON else 0), got)
miss = {f: got[f, 'plain'][1] for f in ('rappy', 'delsaban')}; print('   plain shots missed of 200:', miss); open(os.path.join(DATA, '..', 'shots-%s.txt' % MODE), 'w').write(repr((got, miss)))
wear(BOW); link(BOW, ['Ensei-sou']); soft, hard = shoot('delnadian', BOW)[0], shoot('fullyen-curtz', BOW)[0]; ok('Ensei-sou on a creature with little defence %d, on one with much %d' % (soft, hard), soft and (abs(soft - hard) <= 3) == ON, (soft, hard))
wear(BOMA); link(BOMA, ['Boma Duranga']); stance(True); pp = cast(0); ok('Boma Duranga takes %d PP' % pp, pp == (30 if ON else 45), pp)
bag, _ = again(A); r = new if ON else rows; plain = bytes.fromhex('6400640002000100030100000001' if ON else '64002F0002000100030100000001'); ok('the bag carries these rows: the bow\'s flag, the handgun\'s plain accuracy', (bytes.fromhex(r['Ensei-sou']['head']) in bytes(bag)) and plain in bytes(bag), len(bag))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
