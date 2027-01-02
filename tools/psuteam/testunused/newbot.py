"""A newcomer and the C rank whips (added 2026-12-30). newbot.sh starts it. A character of level 1 with little money walks into the Colony's weapon shop, finds Vi Dorre, Vi Budd and Vi Gudde on each of the
three counters for the sheet's price, buys what the money is enough for, is told no where it isn't, puts it on, and has it at the next login. What the server says about who may hold it stands in 0A0A.
usage: newbot.py <account> <host> <rows file>"""
import os, sys
sys.argv.append('city'); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/unusedbot.py'; s_ = open(HERE_, encoding='utf-8').read(); os.environ['BATCH'] = '6'
c_ = s_[s_.index("    SELL = {c:"):s_.index("    fists, pan = BY")]; s_ = s_[:s_.index("if MODE in ('fight', 'off', 'low'")]; __file__ = HERE_; exec(compile(s_, 'unusedbot', 'exec')); import textwrap; exec(compile(textwrap.dedent(c_), 'city', 'exec'))
A = make(1, [(0x7000, 0x0f010000, 1, 'Grinder C +1')], level=1, meseta=3000); M0 = A.account()['Meseta']; trip(A, 192, 34.7, -520); trip(A, -328, 80, -1217); WANT = ['Vi Dorre', 'Vi Budd', 'Vi Gudde']
for c in ('fan-colony-weapons-611', 'fan-colony-weapons-612', 'fan-colony-weapons-613'):
    talk(A, c); L = listed(A, c); got = {x[1]: (k, x[0], x[2]) for k, x in enumerate(L)}
    ok('%s: %d items, the three C whips among them for %s Meseta' % (c, len(L), ', '.join(str(BY[n]['price']) for n in WANT)), all(n in got and got[n][1:] == (BY[n]['code'], BY[n]['price']) for n in WANT), [got.get(n) for n in WANT])
    ok('   and every other of batch 6 this counter should have', {r['code'] for r in WEAPONS if c in r['shops']} <= {x[0] for x in L}, len(L)); close(A, c)
c = 'fan-colony-weapons-612'; talk(A, c); L = listed(A, c); place = {x[1]: k for k, x in enumerate(L)}
p = shop(A, 2, place['Vi Dorre'], 1); A.until('0115'); said = [bytes(A.until('0304')[0][0x44:]).decode('utf-16-le').split('\0')[0] for _ in range(2)]; ok('the shop says who can hold it: ' + ' / '.join(said), 'Wartecher' in said[0] and 'type clerk' in said[1]); ok('bought: Vi Dorre', not p[0x35] & 1 and p[0x40:0x44].hex() == BY['Vi Dorre']['code'] and A.meseta == M0 - BY['Vi Dorre']['price'], (A.meseta, M0))
p = shop(A, 2, place['Vi Gudde'], 1); A.drain(.5); ok('Vi Gudde costs more than what is left: refused, the money stays', bool(p[0x35] & 1) and A.meseta == M0 - BY['Vi Dorre']['price'], (p[0x35], A.meseta)); close(A, c)
time.sleep(3.8); it = have(A, BY['Vi Dorre']['code'])[0]; item_action(A, slot(A, it['Id']), 1, it['Id']); p, _ = A.until('0105'); ok('the server lets it be put on (the class check is the game\'s own)', p[0x35] == 1 and bytes.fromhex(DETAIL[BY['Vi Dorre']['code']]['equip']) in bytes(p)); time.sleep(3.6)
p, items = again(A); ok('at the next login: in the bag, with its name', len(have(A, BY['Vi Dorre']['code'])) == 1 and 'Vi Dorre'.encode('utf-16-le') in bytes(p))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
