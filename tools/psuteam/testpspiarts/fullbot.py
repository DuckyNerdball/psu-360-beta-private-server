"""36 photon arts known, as many as the game has room for (added 2026-12-26). The game itself asks which one to give up and sends its place with the disk (82279918): the new art takes that place. Without a place, or
with one whose art is linked, nothing is learned, the disk stays and the player is told. An old save with 38 arts loses none and says so. Only with sheets/arts_limit.json on 36 (limitbot.py is the one for 255). run.sh starts it. usage: fullbot.py <account> <host> <rows file>"""
import os, sys
sys.argv.append('on'); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testailments/ailbot.py'; s_ = open(HERE_, encoding='utf-8').read()
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index('def make(n):')], 'ailbot', 'exec')); run(s_[s_.index('def note('):s_.index('def fresh(')], 'ailbot')
u_ = open(HERE + '/psuteam/testunused/unusedbot.py', encoding='utf-8').read(); run(u_[u_.index('ITEMS_AT, ITEM_SIZE'):u_.index("if MODE in ('fight'")], 'unusedbot')
ALL_ = [r for r in sheet('photon_arts') if r['category'] == 'skill' and r['name'] != 'Unnamed']; NAMES = ['Gravity Strike', 'Rising Strike'] + [r['name'] for r in ALL_ if r['name'] not in ('Gravity Strike', 'Rising Strike', 'Grand Crusher', 'Vivi Dezza', 'Dus Skadd')]
said = lambda ps: ' | '.join(p[0x44:].decode('utf-16-le', 'ignore').split('\0')[0] for p in ps if cmd(p) == '0304'); arts = lambda P: [a['Name'] for a in P.account()['Arts']]
B1, B2, B3 = 0x7300, 0x7301, 0x7302
GC, VD, DS, SA = 0x7100, 0x7101, 0x7102, 0x7200
disks = [(GC, 0x04010000, 1, 'Grand Crusher'), (VD, 0x040c0100, 1, 'Vivi Dezza'), (DS, 0x04030100, 1, 'Dus Skadd'), (SA, 0x01090000, 1, 'Saber')]
def use(P, i, place):
    """the disk used as the game does: action 7 with the place to give up (0x24: none); (the answer, what was said, the list the game got)"""
    P.drain(.2); item_action(P, slot(P, i), 7, i, place, 0); p, got = P.until('0105'); got += P.drain(1.2); time.sleep(3.6); l = [q for q in got if cmd(q) == '0A0B']; return p, said(got), l
A = make(1, disks, NAMES[:36]); order = arts(A); ok('36 arts known', len(order) == 36, len(order)); keep = lambda i: any(x['Id'] == i for x in A.account()['Items'])
item_action(A, slot(A, SA), 1, SA); A.drain(.4); item_action(A, slot(A, SA), 3, SA, order.index('Rising Strike'), 0); A.drain(.6); time.sleep(3.6); at = order.index('Rising Strike')
p, words, l = use(A, GC, 0x24); ok('no place named: nothing learned, the disk stays, the player is told', arts(A) == order and keep(GC) and '36' in words and 'kept' in words, words)
p, words, l = use(A, GC, at); ok('a linked art named: the same, and why', arts(A) == order and keep(GC) and 'linked' in words, words)
free = next(k for k in range(36) if k != at and k > 6); gone = order[free]
p, words, l = use(A, GC, free); want = order[:free] + ['Grand Crusher'] + order[free + 1:] + [gone]
ok('%s given up: Grand Crusher stands in its place, the disk is used up, the old one stays in the save' % gone, arts(A) == want and not keep(GC), (arts(A)[free], keep(GC))); ok('   the game is answered with that place and "a skill"', (p[0x36], p[0x37]) == (free, 4), (p[0x36], p[0x37]))
ok('   and gets the whole list, 36 long, with it there', l and l[-1][0x2C] == 36 and l[-1][0x30 + free * 0x38 + 4:0x30 + free * 0x38 + 8].hex() == '04010000', l and l[-1][0x2C])
bag, _ = again(A); ok('at the next login too: 36 in the bag, Grand Crusher in place %d' % free, bag[0x2D] == 36 and bag[0x2C + 0x24 + free * 8 + 4:0x2C + 0x24 + free * 8 + 8].hex() == '04010000', bag[0x2D])
# an old save with two too many
A.g.close(); B = make(2, [(B1, 0x01090000, 1, 'Saber'), (B2, 0x04030100, 1, 'Dus Skadd'), (B3, int(next(r['code'] for r in ALL_ if r['name'] == NAMES[37]), 16), 1, NAMES[37])], NAMES[:38]); A = B; full = arts(B); B.g.close(); time.sleep(3.5); login(B, False); B.send(packet(0x13, 0x28, 48)); words = said(B.drain(2.5)); hidden = full[36:]
ok('a save with 38: the player is told which two have no place', all(h in words for h in hidden), words); ok('   and none is lost', arts(B) == full, len(arts(B)))
p, words, l = use(B, B3, 9); now = arts(B); ok('   the disk of a hidden one puts it in the place chosen', now[9] == hidden[1] and hidden[1] not in now[10:] and hidden[0] in now and full[9] in now and len(now) == 38, now[9])
print('ALL PASS' if all(checks) else '%d BAD of %d' % (checks.count(False), len(checks)))
