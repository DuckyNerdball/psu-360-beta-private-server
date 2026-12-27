"""What gives its user health, costs some or hits harder for it, played by two players in a mission (added 2026-12-27, server/Data/Drains.cs). run.sh with BOT=drainbot. usage: drainbot.py <account> <host> <rows file> on | off
A with a card (Kyumeisei-shiki), a crossbow (Yak Zagenga), a grenade launcher (Boma Duranga), Chainsawd and a rod (Megiverse, Regrant, Nosmegid, Foie): every hit's share is AOTI's, told to both games as Sega's server tells it;
the last two hit harder with less health; a cost can bring its user down. off: built with drains_count 0: none of it."""
import os, sys
MODE = sys.argv[-1]; ON = MODE == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
GUNS = {'Kyumeisei-shiki': (0x7101, 0x01160901, 'Shi-kikami'), 'Yak Zagenga': (0x7102, 0x01150602, 'Cubo Upinde'), 'Boma Duranga': (0x7103, 0x01110902, 'Gur Bazga')}; SAW = 0x7104; TECS = ['Megiverse', 'Regrant', 'Nosmegid', 'Foie']; NM = TECS + list(GUNS)
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", 'NAMES = %r' % NM).replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (%d, 0x01010D03, 1, 'Chainsawd'), %s]" % (SAW, ', '.join('(%d, %d, 1, %r)' % g for g in GUNS.values())))
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.25)); DR = json.load(open(TOP_ + '/sheets/drains.json', encoding='utf-8')); ROW = {r['name']: r for r in DR['rows']}
SHARE = {n: DR['shares'][r['does']][r['levels'][0] - 1] for n, r in ROW.items()}; foes = [n for f, n in FOE.items() if f in ('delnadian', 'bil-de-vear', 'fullyen-curtz')]; NOBODY = 0xFFFFFFFF
def told(ps, who): return [(U(p, 0x34), U(p, 0x64), U(p, 0x6C), U(p, 0x84), U(p, 0x88)) for p in ps if cmd(p) == '0E07' and U(p, 0x44) == NOBODY and U(p, 0x48) == who and U(p, 0x88) & 0x3000000]
NOW = [0]      # which creature is hit: another for each part, as getting well again by hits wears one down (2026-12-27)
def swing(word, foe=0):
    """one hit on a creature: (damage, status, its health left, what the attacker's game hears of the drain, what the other's does)"""
    A.drain(.005); C.drain(.005); d, st, w, left = blow(A, foes[(foe + NOW[0]) % len(foes)], A.id, word); ps = A.drain(.05); return d, st, left, told(ps, A.id), told(C.drain(.03), A.id)
def down_to(most):
    for k in range(6000):
        d, st, w, left = blow(A, A.id, foes[k % 3], 0)
        if left <= most: return left
        if k % 50 == 0: C.drain(.01)
    fail('A was not hurt enough')
def hits(word, n, foe=0): return [swing(word, foe) for _ in range(n)]
FULL = 0
for name, (i, code, _) in GUNS.items(): wear(i); link(i, [name])
wear(ROD); link(ROD, TECS); stance(False)
MANY = 5      # with AOTI's rows Boma Duranga costs a sixth of its user's health for every creature it hits (2026-12-27)
def test_share(name, word, gives):
    global FULL
    if gives: down_to(300)
    r = []
    for _ in range(90):
        if len(r) < MANY: x = swing(word); r += [x] if x[0] else []
    share = SHARE[name]
    if not ON: return ok('%s: nothing given or taken in %d hits' % (name, len(r)), r and not any(x[3] or x[4] for x in r), r[:3])
    good = [x for x in r if len(x[3]) == 1 and x[3][0][0] == int(x[0] * share / 100 + 1e-6)]; status, word2 = (0x80000, 0x1000000) if gives else (1, 0x2000000); hp = [x[3][0][2] for x in r if x[3]]
    ok('%s: %d hits, each %s %d%%: %s' % (name, len(r), 'gives back' if gives else 'costs', share, ['%d of %d' % (x[3][0][0], x[0]) for x in r[:4] if x[3]]), len(r) == MANY and len(good) == len(r), [x for x in r if x not in good][:3])
    ok('   told as one more answer nobody made (status %x, second word %x), health %d to %d; the other game hears the same' % (status, word2, hp[0], hp[-1]), all(x[3][0][1] == status and x[3][0][3:] == (0, word2) and x[3] == x[4] for x in good) and (hp == sorted(hp)) == gives, r[:2])
wear(GUNS['Kyumeisei-shiki'][0]); test_share('Kyumeisei-shiki', GUNS['Kyumeisei-shiki'][0], True)
CARD = GUNS['Kyumeisei-shiki'][0]
def well():
    """A at full health again, by the card: until a hit that lands gives nothing"""
    global FULL
    wear(CARD); was = NOW[0]
    for _ in range(600):
        x = swing(CARD)
        if x[3]: FULL = max(FULL, x[3][0][2])
        elif x[2] == 0: NOW[0] += 1      # a creature that is down gives nothing back: on to the next one (2026-12-27: it was taken for full health)
        elif x[0]: NOW[0] = was; return x
    fail('never at full health')
if ON: x = well(); ok('   and nothing more at full health (%d)' % FULL, FULL > 300, x)
wear(SAW); test_share('Chainsawd', SAW, True); wear(ROD); test_share('Megiverse', ROD, True)
if ON: well()
NOW[0] = 1; wear(ROD); test_share('Regrant', ROD | 1 << 29, False)
if ON: well()
wear(GUNS['Boma Duranga'][0]); test_share('Boma Duranga', GUNS['Boma Duranga'][0], False)
NOW[0] = 2
# harder with less health: the most a hit that is not critical does, times five, plus what the creature takes off it, against the health lost
for name, word in (('Yak Zagenga', GUNS['Yak Zagenga'][0]), ('Nosmegid', ROD | 2 << 29)):
    top = []
    if ON: well()
    for most in (None, 700, 100):
        left = down_to(most) if most else FULL; wear(GUNS[name][0] if name in GUNS else ROD); stance(name == 'Nosmegid'); r = [x for x in hits(word, 60) if x[0] and not x[1] & 0x400000]; top.append((left, max(x[0] for x in r)))
    stance(False)
    if not ON: ok('%s: the same at any health: %s' % (name, top), max(t for _, t in top) - min(t for _, t in top) <= 1, top); continue
    lost = [(FULL - h) / FULL for h, _ in top]; rise = [(t - top[0][1]) * 5 for _, t in top]; power = [rise[k] / ((SHARE[name] / 100) * (lost[k] - lost[0])) for k in (1, 2)]
    ok('%s: %s of %d health: %s; the power behind it %d and %d' % (name, [h for h, _ in top], FULL, [t for _, t in top], *power), top[0][1] < top[1][1] < top[2][1] and abs(power[0] / power[1] - 1) < .12 and power[1] > top[0][1] * 5, (lost, rise))
NOW[0] = 1
if ON:
    wear(ROD); last = None
    for _ in range(200):
        x = swing(ROD | 1 << 29)
        if x[3]: last = x[3][0]
        if last and last[2] == 0: break
    ok('Regrant at %d health or less: its cost brings its user down (status %x, health %d)' % (left, last[1], last[2]), last[2] == 0 and last[1] == 0x20001, last); x = hits(ROD | 1 << 29, 3); ok('   and someone down pays nothing more', not any(y[3] for y in x), x)
bag, _ = again(A)
ok('the bag carries the seventh bullets without the element 7 the game draws nothing for', bag and bytes.fromhex('030001000501000000010e01') in bytes(bag) and bytes.fromhex('030001000501070a01010e01') not in bytes(bag), bag and len(bag))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
