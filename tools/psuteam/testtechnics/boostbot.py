"""Technics that strengthen, shield and teach, played by two players in a mission (added 2026-12-27, server/Data/TechnicBoosts.cs). run.sh with BOT=boostbot. usage: boostbot.py <account> <host> <rows file> on | off
A with two rods: Shifta, Deband, Zodial, Retier; Megistar, Dizas, Rentis, Resta. Each cast on C and on A: the status both games hear, what it is worth in real damage, how many hits a shield swallows, that Megistar drains, who learns; that 120
seconds end a boost of the first level. off: built with technic_boosts and support_learns 0: nothing of it, only Resta heals."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'; ON = MODE == 'on'
FIRST, SECOND = ['Shifta', 'Deband', 'Zodial', 'Retier'], ['Megistar', 'Dizas', 'Rentis', 'Resta']
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = %r" % (FIRST + SECOND + ['Foie', 'Reverser'])).replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (ROD2, 0x01180000, 1, 'Rod 2')]").replace('ROD, WAND = 0x7000, 0x7001', 'ROD, WAND, ROD2 = 0x7000, 0x7001, 0x7002')
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.25)); TABLE = {r['id']: r['levels'] for r in sheet('ailments')}; ROW = {r['name']: r for r in json.load(open(TOP_ + '/sheets/technic_boosts.json', encoding='utf-8'))['rows']}
wear(ROD2); link(ROD2, SECOND); link(WAND, ['Foie', 'Reverser']); wear(ROD); link(ROD, FIRST); SABER = 0x7900; item_action(C, slot(C, SABER), 1, SABER); C.drain(.2); A.drain(.2)
def on_friend(P, weapon, button):
    """A casts it and their game reports it on P: (healed, status, P's word, health)"""
    stance(button > 1); cast(button); r = blow(A, P.id, A.id, weapon | button << 29); C.drain(.05); return r
def strike(P, on, by, number, n=40):
    """the damage of a hit neither missed nor critical, seen most"""
    seen = {}
    for _ in range(n):
        d, st, word, left = blow(P, on, by, number)
        if d and not st & 0x400000: seen[d] = seen.get(d, 0) + 1
        if seen and max(seen.values()) >= 5: break
    return max(seen, key=seen.get) if seen else 0
def cure(): wear(WAND); stance(False); cast(1); blow(A, C.id, A.id, WAND | 1 << 29); cast(1); blow(A, A.id, A.id, WAND | 1 << 29)
near = lambda a, b, by=2.5: abs(a - b) <= by; DEL, BIL = FOE['delnadian'], FOE['bil-de-vear']; exps0 = None
def exp(n): return next(a['Exp'] for a in A.account()['Arts'] if a['Name'] == n)
hit0, hurt0 = strike(C, DEL, C.id, SABER), []
def taken(foe=BIL, number=0, n=60):
    """what a creature's blow does to C: the average over many, as its own power varies"""
    L = [blow(C, C.id, foe, number) for _ in range(n)]; L = [x[0] for x in L if x[0] and not x[1] & 0x400000]; return sum(L) / len(L) if L else 0      # without the critical ones
def heal_up():
    wear(ROD2); stance(True)
    for _ in range(8): cast(3); d, st, w, left = blow(A, C.id, A.id, ROD2 | 3 << 29)
    return left
miss = lambda n=250: sum(blow(C, DEL, C.id, SABER)[0] == 0 for _ in range(n)); miss0 = miss()
hurt0 = taken(); heal_up(); wear(ROD); time.sleep(3.6); exps0 = {n: exp(n) for n in FIRST + SECOND}
word = {n: int(ROW[n]['word'], 16) for n in ROW}
d, st, w, left = on_friend(C, ROD, 0); ok('Shifta on C: word %X, status %X' % (w, st), (w & word['Shifta'] and st & 0x1000000) if ON else not w & word['Shifta'], (d, left)); t0 = time.time()
hit1 = strike(C, DEL, C.id, SABER); ok('   C hits for %d, before %d' % (hit1, hit0), hit1 > hit0 * 1.15 if ON else hit1 == hit0)
d, st, w, left = on_friend(A, ROD, 0); ok('   and on the caster too: word %X' % w, bool(w & word['Shifta']) == ON)
d, st, w, left = on_friend(C, ROD, 1); hurt1 = taken(); ok('Deband: word %X, a blow on C does %.0f, before %.0f' % (w, hurt1, hurt0), (w & word['Deband'] and hurt1 < hurt0 * .93) if ON else abs(hurt1 - hurt0) < hurt0 * .2)      # the practice mission's creatures do a tenth
d, st, w, left = on_friend(C, ROD, 2); miss1 = miss(); ok('Zodial: word %X, C misses %d of 250, before %d' % (w, miss1, miss0), (w & word['Zodial'] and miss1 < miss0 * .75) if ON else not w & word['Zodial'])
wear(WAND); foie = lambda: sorted(x for x, st in ((r[0], r[1]) for r in (blow(A, DEL, A.id, WAND) for _ in range(30))) if not st & 0x400000); stance(False); cast(0); f0 = foie(); wear(ROD); d, st, w, left = on_friend(A, ROD, 3); wear(WAND); stance(False); cast(0); f1 = foie()
ok('Retier on A: word %X, Foie does %d, before %d' % (w, f1[len(f1) // 2], f0[len(f0) // 2]), (w & word['Retier'] and f1[len(f1) // 2] > f0[len(f0) // 2] * 1.18) if ON else abs(f1[len(f1) // 2] - f0[len(f0) // 2]) < 12)
cured = [blow(A, C.id, A.id, WAND | 1 << 29) for _ in (cast(1),)][0]; ok('Reverser leaves what strengthens: word %X' % cured[2], bool(cured[2] & 0x80000) == ON)
heal_up(); left = 0
wear(ROD2); d, st, w, full = on_friend(C, ROD2, 1); a = [blow(C, C.id, DEL, 0) for _ in range(8)]; hurts = [x[0] for x in a]; none = hurts.index(next(x for x in hurts if x))
ok('Dizas: status %X, then blows on C do %s' % (st, hurts), (st & 0x800000 and none >= 1) if ON else not st & 0x800000)
heal_up(); wear(ROD2); FOIE = 0x80010000; on_friend(C, ROD2, 2); b = [blow(C, C.id, DEL, FOIE)[0] for _ in range(4)]; heal_up(); wear(ROD2); on_friend(C, ROD2, 2); c = blow(C, C.id, DEL, 1)[0] or blow(C, C.id, DEL, 1)[0] or blow(C, C.id, DEL, 1)[0]; e = blow(C, C.id, DEL, FOIE)[0]
ok('Rentis: a creature\'s Foie does %s; a blow goes through (%d) and leaves it: %d' % (b, c, e), (b[0] == 0 and all(b[1:]) and c > 0 and e == 0) if ON else all(b))
heal_up(); wear(ROD2); d, st, w, h0 = on_friend(C, ROD2, 0); time.sleep(6); C.drain(.3); h1 = blow(A, C.id, A.id, ROD2 | 0 << 29)[3]; ok('Megistar: word %X; it drains: %d, six seconds later %d' % (w, h0, h1), ((w & 0x782000) == 0x782000 and h1 < h0) if ON else (not w and h1 == h0))
time.sleep(3.6); gain = {n: exp(n) - exps0[n] for n in exps0}; ok('learned: %s' % gain, all(gain[n] > 0 for n in gain) if ON else not any(gain.values()))
heal_up(); time.sleep(3.6); x = exp('Resta'); [blow(A, A.id, A.id, ROD2 | 3 << 29) for _ in (cast(3), 1, 2)]; time.sleep(3.8); ok('Resta on someone who isn\'t hurt teaches nothing', exp('Resta') == x, (x, exp('Resta')))
if ON:
    wear(ROD); on_friend(C, ROD, 0); t0 = time.time()
    while time.time() < t0 + 117.5: C.drain(.5); A.drain(.5)
    w1 = blow(A, C.id, A.id, WAND)[2]; time.sleep(3.5); C.drain(.3); w2 = blow(A, C.id, A.id, WAND)[2]; ok('after 118 seconds it still runs (%X), after 122 it is over (%X)' % (w1, w2), w1 & 0x80000 and not w2 & 0x80000)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
