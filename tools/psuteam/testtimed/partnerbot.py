"""Computer partners beside a player who times their blows (added 2026-12-29): they never hit a sure critical for it, and their attacks (0102 and 0E00 on the same connection) don't spoil the player's own timing. run.sh starts it.
usage: partnerbot.py <account> <host> <rows file> partners | story      partners: a mag with a blade; story: Laia, invited by her card. A server with the switch on 0: OFF=1"""
import os, sys
SORT = sys.argv.pop(); sys.argv.append('on'); OFF = bool(os.environ.get('OFF')); HERE_TIMED = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); TOP_ = HERE_TIMED + '/../../..'; T_ = TOP_ + '/tools/psuteam'; SABER = 0x7201
base = T_ + ('/testtechnics/partnerartbot.py' if SORT == 'partners' else '/testpartners/carebot.py'); t_ = open(base, encoding='utf-8').read(); __file__ = base; more = "(WAND, 0x01190100, 1, 'Staff'), (%d, 0x01090000, 1, 'Saber')" % SABER
with_saber = lambda s: s.replace("(WAND, 0x01190100, 1, 'Staff')", more, 1)      # rodbot's first player gets a saber as well
if SORT == 'partners':
    a_, b_ = 'exec(compile(m_[:m_.index("def swing(kind)")]', "exec(compile(s_[:s_.index('def button(')]"; assert a_ in t_; t_ = t_[:t_.index('KIT = [')].replace(a_, 'assert b_ in m_; m_ = m_.replace(b_, "s_ = with_saber(s_); " + b_, 1)\n' + a_, 1)
    exec(compile(t_, 'partnerartbot', 'exec')); GID = NPC_ + 1
else:
    a_ = "(WAND, 0x01190100, 1, 'Staff'), (0x7100"; assert a_ in t_; t_ = t_.replace(a_, more + ', (0x7100', 1); i = t_.index('LAIA, LA = call(25)'); exec(compile(t_[:i] + t_[i:].split('\n')[0], 'carebot', 'exec')); HER, GID = LAIA, 26
exec(compile(open(HERE_TIMED + '/blows.py', encoding='utf-8').read(), 'blows', 'exec')); quick(A); item_action(A, slot(A, SABER), 1, SABER); A.drain(.4); foe = list(FOE.values())[0]; hers = Tally(); read_ = A.rd
def rd(timeout=8):
    p = read_(timeout)
    if cmd(p) == '0E07': hers.add([(U(p, r + 4), U(p, r + 0x34), U(p, r + 0x3C)) for r in range(0x30, 0x30 + U(p, 0x2C) * 0x68, 0x68) if U(p, r + 0x14) == HER])
    return p
A.rd = rd; base_ = Tally()
if 'SEED_PORT' in os.environ:      # same.sh: her blows with the same dice at two servers, while the player times
    own = lambda step, n, bit: (act(A, step), report(A, foe, SABER, n, bit, wait=False))
    for k in range(30):
        record(A, 'blow %d' % k, lambda: own(0x11, 1, False)); hold_until(A, W.moment(9, 'm', 20, 'middle')); record(A, 'blow %d, timed' % k, lambda: own(0x12, 4, os.environ.get('BITS') != '0')); record(A, 'her blow %d' % k, lambda: act(A, 0x11, who=GID), HER)
    written(); ok('%d answers written down' % len(LIST_), len(LIST_) == 90 and all(g for _, g in LIST_)); print('PASS' if all(checks) else 'FAIL'); sys.exit()
for _ in range(20): act(A, 0x11); base_.add(report(A, foe, SABER, 78))
p_ = base_.crit / base_.n; mine = Tally(); swing_ = lambda: act(A, 0x11, who=GID); print('   the player\'s ordinary share %s' % base_)
for _ in range(45):
    act(A, 0x11); report(A, foe, SABER, 1); hold_until(A, 3); swing_(); hold_until(A, 14); swing_(); hold_until(A, W.moment(9, 'm', 20, 'middle')); act(A, 0x12); mine.add(report(A, foe, SABER, 4, True)); swing_(); time.sleep(.1)
A.drain(.4); ok('the player times beside her: %s critical' % mine, ordinary(mine, p_) if OFF else sure(mine)); ok('her own blows in that time, the ordinary share: %s' % hers, hers.n >= 60 and ordinary(hers, p_)); t = Tally()
for _ in range(20): act(A, 0x11); report(A, foe, SABER, 1); hold_until(A, W.moment(9, 'm', 20, 'middle')); act(A, 0x12); t.add(report(A, foe, SABER, 10, True, by=HER))
ok('blows of hers that the player\'s game reports, with the bit, in the player\'s own window: %s' % t, t.n and ordinary(t, p_)); print('PASS' if checks and all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks), flush=True)
