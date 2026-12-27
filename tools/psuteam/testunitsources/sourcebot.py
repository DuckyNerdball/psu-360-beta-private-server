"""Where the units nobody could get come from, played (added 2026-12-26). run.sh starts it. usage: sourcebot.py <account> <host> <rows file> high | low | off | shops | noshops
high: level 150, every chance 400 times as big: each creature and the box after the mission give their units and no other; one is picked up. low: level 1, only what drops from there. off: built with the sheet's on at 0. shops: what the colony's unit counter sells, bought and there at the next login."""
import os, sys
MODE = sys.argv.pop(); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testunused/unusedbot.py'; s_ = open(HERE_, encoding='utf-8').read(); sys.argv.append('off')
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index("if MODE in ('fight'")].replace('MODE = sys.argv.pop(); ', 'sys.argv.pop(); ', 1), 'unusedbot', 'exec'))
GIVES = json.load(open(HERE + '/../sheets/unit_sources.json', encoding='utf-8')); OUR_UNITS = {r['item'] for r in GIVES['drops'] + GIVES['shops']}
if MODE in ('shops', 'noshops'):
    def trip(P, x, y, z): walk(P, x, y, z); P.until('021B'); P.arrive(); P.drain(.1)
    def shop(P, kind, param, count=0): q = packet(1, 0x0A, 0x3C); q[0x34], q[0x36], q[0x37] = kind, count, count; q[0x38:0x3C] = struct.pack('<I', param); P.send(q); return P.until('010A')[0]
    A = make(1, [(0x7000, 0x03010000, 1, 'Monomate')], meseta=900000); M0 = A.account()['Meseta'];
    trip(A, 192, 34.7, -520); trip(A, *next(e for e in sheet('exits') if e['id'] == 'colony-weapons-door')['at']); c = SHOPS['fan-colony-weapons-646']
    t = packet(0x1A, 1, 0x40); t[0x30:0x34] = struct.pack('<I', c['shop']); A.send(t); A.until('1A02'); p = shop(A, 1, c['shop']); at = lambda k: 0x3C + k * 0x4C
    L = [(p[at(k) + 0x30:at(k) + 0x34].hex(), p[at(k):at(k) + 0x2E].decode('utf-16-le').split('\0')[0], U(p, at(k) + 0x34)) for k in range(p[0x36])]; ours = [x for x in L if x[0] in OUR_UNITS]; want = [(r['item'], r['name'], WORTH[r['item']]['price']) for r in GIVES['shops'] if r['counter'] == c['id']]
    if MODE == 'noshops': ok('switched off: %d units on the counter, none of ours' % len(L), len(L) > 30 and not ours, ours)
    else:
        ok('the colony\'s unit counter: %d units, ours at AOTI\'s price' % len(L), sorted(ours) == sorted(want) and len(L) > 40, (ours, want)); k = next(i for i, x in enumerate(L) if x[1] == 'Silence / Resist'); shop(A, 2, k, 1); A.until('0115'); ok('bought', A.meseta == M0 - L[k][2], (A.meseta, M0)); time.sleep(3.6)
        ok('   in the bag', len(have(A, L[k][0])) == 1); p, items = again(A); ok('   and at the next login', len(have(A, L[k][0])) == 1)
else:
    A = make(1, [(0x7000, 0x01010a03, 1, 'Apocalypse')], level=150); ALL = [A]; to_counter(A, M['counter']); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
    if A.until('0C02')[0][0x2C]: fail('the mission could not start')
    warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); time.sleep(.5); A.id = A.lid(); A.drain(.3); item_action(A, slot(A, 0x7000), 1, 0x7000); A.drain(.2); drops, down = [], 0; BOX0 = 0x400 + (30 if len(FOE) > 9 else 10)
    for foe, number in list(FOE.items()) + [('box 4.21', BOX0), ('box 0.0', BOX0 + 1), ('box 4.39', BOX0 + 2)]:
        left = 1; k = 0
        while left and k < 900: d, st, word, left = blow(A, number, A.id, 0x7000); k += 1
        down += left == 0
        for p in A.drain(.35):
            if cmd(p) == '0A02': drops.append((foe, p[0x78:0x7C].hex(), p[0x2E:0x5C].decode('utf-16-le').split('\0')[0], bytes(p[0x74:0x94])))
    ours = [d for d in drops if d[1] in OUR_UNITS]; got = {(d[0], d[1]) for d in ours}; level = M['ranks'][0]['enemyLevel']
    want = {(r['from'] if not r['from'].startswith('box:') else 'box 4.21', r['item']) for r in GIVES['drops'] if level >= r['level'] and (r['from'] in FOE or r['from'] == 'box:Rainbow Beast/4.21')}
    if MODE == 'high':
        ok('all %d down and broken' % (len(FOE) + 3), down == len(FOE) + 3, down); ok('level %d: each gives its own units and no other: %d of them' % (level, len(want)), got == want and len(want) >= 11, (sorted(want - got), sorted(got - want))); print('    ', [d[0] + ': ' + d[2] for d in ours])
        w = next(d for d in ours if d[0] == 'box 4.21'); pick = packet(1, 6, 92); pick[0x35] = 6; pick[0x3C:0x5C] = w[3]; A.send(pick); A.until('0106'); time.sleep(3.6); ok('picked up: %s is in the bag' % w[2], len(have(A, w[1])) == 1)
    else: ok(('level %d' % level if MODE == 'low' else 'switched off') + ': %d down and broken, only what the level gives' % down, down == len(FOE) + 3 and got == (want if MODE == 'low' else set()), [d[:3] for d in ours])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
