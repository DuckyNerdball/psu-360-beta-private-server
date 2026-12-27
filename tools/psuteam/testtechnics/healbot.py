"""Healing by Sega's sum, played by two players in a mission (added 2026-12-27, server/Data/TechnicHeals.cs). run.sh with BOT=healbot. usage: healbot.py <account> <host> <rows file> on | off
A with a rod, Resta, Giresta, Reverser and Retier, and the same rod ground ten times: heals roll between the weapon's ends, grow with its grinds and with Retier, end at full health; a fallen friend is raised by Giresta, not by Resta or
Reverser; both games hear it. off: built with heals_count 0: one amount, Retier and grinds count for nothing."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'; ON = MODE == 'on'; NM = ['Resta', 'Giresta', 'Reverser', 'Retier']
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = %r" % NM).replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (GROUND, 0x01180000, 1, 'Rod +10')]").replace('ROD, WAND = 0x7000, 0x7001', 'ROD, WAND, GROUND = 0x7000, 0x7001, 0x7003').replace("ALL = [A, C]\n", "ALL = [A, C]; grind(A)\n", 1)
def grind(P):
    P.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', P.xuid + '.json'); s = open(path, encoding='utf-8-sig').read(); s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), s); i = s.index('"Rod +10"'); a = s.rindex('{', 0, i); item = s[a:s.index('}', i) + 1]; new = re.sub(r'"Grind":\d+', '"Grind":10', item); new = new if '"Grind"' in item else item[:-1] + ',"Grind":10}'
    open(path, 'w', encoding='utf-8').write(s.replace(item, new)); time.sleep(.5); login(P, False); P.say('/colony'); P.until('021B'); P.arrive(); time.sleep(.5); P.drain(.5)
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.25)); foes = [FOE['bil-de-vear'], FOE['fullyen-curtz']]; LOWS = {w['code']: w for w in json.load(open(TOP_ + '/sheets/technic_hits.json', encoding='utf-8'))['weapons']}['01180000']
for w in (GROUND, ROD): wear(w); link(w, NM)
def down_to(most):
    """C hurt until no more than this is left"""
    left = 1 << 30
    for k in range(4000):
        d, st, word, left = blow(C, C.id, foes[k % 2], 0)
        if left <= most: return left
        if k % 50 == 0: A.drain(.01)
    fail('C was not hurt enough')
FULL = None
def heal(weapon, button, n=14, most=700):
    """the amounts of heals that health's end did not cut"""
    global FULL
    out = []; stance(button > 1)
    while len(out) < n:
        if out == [] or left > most: left = down_to(most)
        cast(button); d, st, w, now = blow(A, C.id, A.id, weapon | button << 29); C.drain(.01); FULL = max(FULL or 0, now)
        if d and now < 1523: out.append(d)
        left = now
    return sorted(out)
r = heal(ROD, 0, 16); g = heal(ROD, 1, 10); spread = (LOWS['high'] - LOWS['low']) * 1.01; ok('Resta heals %s' % r, (len(set(r)) > 3 and r[-1] - r[0] <= spread + 2) if ON else len(set(r)) == 1); ok('Giresta heals half as much again: %s' % g, 1.38 < (sum(g) / len(g)) / (sum(r) / len(r)) < 1.6)
wear(GROUND); q = heal(GROUND, 0, 16); ok('the same rod +10: %s' % q, sum(q) / len(q) > sum(r) / len(r) + 5 if ON else set(q) == set(r))
wear(ROD); stance(True); cast(3); d, st, w, left = blow(A, A.id, A.id, ROD | 3 << 29); b = heal(ROD, 0, 16); up = (sum(b) / len(b)) / (sum(r) / len(r)); ok('with Retier on the caster: %s, %.2f times' % (b, up), 1.17 < up < 1.25 if ON else set(b) == set(r))
def fall():
    for k in range(4000):
        d, st, word, left = blow(C, C.id, foes[k % 2], 0)
        if left == 0: return st
fall(); stance(False); cast(0); x = blow(A, C.id, A.id, ROD); ok('Resta on a fallen friend: %s' % (x,), x[0] == 0 and x[3] == 0 if ON else x[3] > 0)
if ON:
    stance(True); cast(2); x = blow(A, C.id, A.id, ROD | 2 << 29); ok('Reverser too does nothing for them: %s' % (x,), x[0] == 0 and x[3] == 0); C.drain(.3); stance(False); cast(1); x = blow(A, C.id, A.id, ROD | 1 << 29); p, _ = C.until('0E07'); ok('Giresta raises them: %d, status %X, %d left; their game hears the same' % (x[0], x[1], x[3]), x[0] > 0 and x[3] == x[0] and x[1] & 0x40000 and U(p, 0x64) == x[1] and U(p, 0x6C) == x[3], (x, hex(U(p, 0x64)), U(p, 0x6C)))
    y = blow(C, C.id, foes[0], 0); ok('   and a creature can hurt them again: %s' % (y,), y[3] > 0 and (y[0] == 0 or y[3] < x[3]))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
