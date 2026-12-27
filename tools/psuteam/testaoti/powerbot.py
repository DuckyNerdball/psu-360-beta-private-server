"""The damage of a wand's and a left T-Mag's technics, side by side (added 2026-12-26). MODE power of run.sh, on a server with left_hand 1. Both have one Foie. Many hits of the wand give what the creature makes of a caster's
TP (the sum is a straight line in it: server/Data/TechnicHits.cs), and that has to say the T-Mag's lowest and highest damage from its own low and high end and its grinds. Then a Diga from the T-Mag and a Foie from the wand
under way at once: each does what it does alone. HITS (500)."""
import os,sys
os.environ.setdefault('MAG_TYPES', '1'); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); rod_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
exec(compile(rod_[:rod_.index("ROD, WAND = 0x7000")], 'rodbot', 'exec')); HITS = int(os.environ.get('HITS', 500)); MAG, WAND = 0x7000, 0x7001; NAMES = ['Foie', 'Diga', 'Resta']; DELPI, WANDC = N('01190700'), os.environ.get('WAND', '01190500')
LOW = {r['code']: (r['low'], r['high']) for r in json.load(open(HERE + '/../sheets/technic_hits.json', encoding='utf-8'))['weapons']}; WANDC = max((c for c in LOW if c[:4] == '0119' and c not in TYPED and LOW[c][1] - LOW[c][0] >= 20), key=lambda c: -abs(LOW[c][0] - 300)); ends = {WAND: LOW[WANDC], MAG: LOW['01190700']}; GRIND = {WAND: 2, MAG: 7}
A = make(1, [(MAG, int(DELPI, 16), 1, 'Delpi', ',"Grind":7'), (WAND, int(WANDC, 16), 1, 'Wand', ',"Grind":2')], NAMES, level=100); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]
b_ = rod_[rod_.index("invite_all(A, [C])"):rod_.index("def button(b, weapon")]; exec(compile(b_, 'rodbot', 'exec'))
grind = lambda code, g: sum(bytes.fromhex(DETAIL[code]['grind_atp'])[:g]); added = {WAND: grind(WANDC, 2), MAG: grind(DELPI, 7)}
order = [a['Name'] for a in A.account()['Arts']]; wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.3)); put_ = lambda i, n, b: (item_action(A, slot(A, i), 3, i, order.index(n), b), A.drain(.3))
wear(WAND); wear(MAG); put_(WAND, 'Foie', 0); put_(MAG, 'Foie', 0); target = foe
def hits(weapon, n, word_):
    got = []; stance(weapon == MAG)
    for k in range(n):
        if k % 8 == 0: cast(0)
        d, st, w_, left = blow(A, target, A.id, word_)
        if left == 0: fail('the creature fell')
        got.append(d)
    return got
def plain(v): m = sorted(v)[len(v) // 2]; return sorted(d for d in v if d and d < m * 1.35)      # without the critical ones
w = plain(hits(WAND, HITS, WAND)); t = plain(hits(MAG, HITS, MAG | 2 << 29)); lo, hi = ends[WAND]; print('   wand %s: TP %d-%d + %d by grinds, damage %d-%d in %d hits, %d different' % (WANDC, lo, hi, added[WAND], w[0], w[-1], len(w), len(set(w))))
a_ = (w[-1] - w[0]) / (hi - lo); tl, th = ends[MAG]; at = lambda tp: w[0] + a_ * (tp + added[MAG] - lo - added[WAND]); print('   Delpi in the left hand: TP %d-%d + %d, damage %d-%d in %d hits, %d different; by the wand\'s line %.1f-%.1f' % (tl, th, added[MAG], t[0], t[-1], len(t), len(set(t)), at(tl), at(th)))
near = max(4, (th - hi) * 2 / (hi - lo) * 1.0 * a_ + 3); ok('the T-Mag hits with its own TP, from its low to its high end', abs(t[0] - at(tl)) <= near and abs(t[-1] - at(th)) <= near, (t[0], at(tl), t[-1], at(th), near)); ok('   it rolls, not always its highest', len(set(t)) >= (th - tl) // 2 and t.count(t[-1]) < len(t) / 4, len(set(t)))
put_(MAG, 'Diga', 0); d_ = plain(hits(MAG, 150, MAG | 2 << 29)); f_ = w; bad = []
for k in range(40):
    first = [(WAND, False), (MAG, True)][::1 if k % 2 else -1]
    for i, dr in first: stance(dr); cast(0)
    for i in ((WAND, MAG), (MAG, WAND))[k // 2 % 2]:
        d = blow(A, target, A.id, WAND if i == WAND else MAG | 2 << 29)[0]; r_ = f_ if i == WAND else d_; r_[0] - 2 <= d <= r_[-1] * 1.02 + 2 or d >= r_[0] * 1.35 or bad.append((k, 'wand' if i == WAND else 'T-Mag', d))
ok('a Foie from the wand and a Diga from the T-Mag under way at once, 40 times in all orders: each does what it does alone (Foie %d-%d, Diga %d-%d)' % (f_[0], f_[-1], d_[0], d_[-1]), not bad and (d_[0] > f_[-1] or d_[-1] < f_[0]), bad[:5])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
