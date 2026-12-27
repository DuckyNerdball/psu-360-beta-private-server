"""The PSP games' photon arts around the server (added 2026-12-26): Clad 6's own counter lists exactly their disks at the sheet's price and sells one, which teaches the art; Infinity's creatures drop them, the
others never; a second player sees the art linked and the swing. run.sh starts it (BOT cladbot, DROPS=1000). usage: cladbot.py <account> <host> <rows file>"""
import os, sys
sys.argv.append('on'); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testailments/ailbot.py'; s_ = open(HERE_, encoding='utf-8').read()
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index('def make(n):')], 'ailbot', 'exec')); run(s_[s_.index('def note('):s_.index('def fresh(')], 'ailbot')
u_ = open(HERE + '/psuteam/testunused/unusedbot.py', encoding='utf-8').read(); run(u_[u_.index('ITEMS_AT, ITEM_SIZE'):u_.index("if MODE in ('fight'")], 'unusedbot')
b_ = open(HERE + '/braverbot.py', encoding='utf-8').read(); i_ = b_.index('def cube('); run(b_[i_:b_.index('\n\n\n', i_)], 'braverbot')
SHEET = json.load(open(HERE + '/../sheets/pspi_arts.json', encoding='utf-8')); ON = [r for r in SHEET['rows'] if r['on']]; SHOP = SHEET['counter']; ARTS = {r['code']: r for r in sheet('photon_arts')}; CODES = {r['code'] for r in ON}
WEAPON = {1: ('01010000', 'Sword'), 4: ('01040600', 'Double Saber'), 12: ('010c0602', 'Vish')}
bag = [(0x7000 + i, int(WEAPON[f][0], 16), 1, WEAPON[f][1]) for i, f in enumerate(sorted(WEAPON))]
A = make(1, bag, ['Grand Crusher', 'Cyclone Dance', 'Vivi Dezza'], meseta=100000); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')], meseta=100000); ALL = [A, C]
# ---- the counter
cube(C, 'Clad 6'); C.drain(.3); t = packet(0x1A, 1, 0x40); t[0x30:0x34] = struct.pack('<I', SHOP['shop']); C.send(t); C.until('1A02'); m0 = C.account()['Meseta']
def shop(P, kind, param, count=0): q = packet(1, 0x0A, 0x3C); q[0x34], q[0x36], q[0x37] = kind, count, count; q[0x38:0x3C] = struct.pack('<I', param); P.send(q); return P.until('010A')[0]
p = shop(C, 1, SHOP['shop']); L = [(p[0x3C + k * 0x4C + 0x30:0x3C + k * 0x4C + 0x34].hex(), p[0x3C + k * 0x4C:0x3C + k * 0x4C + 0x2E].decode('utf-16-le').split('\0')[0], U(p, 0x3C + k * 0x4C + 0x34)) for k in range(p[0x36])]
TECH = [r for r in json.load(open(HERE + '/../sheets/pspi_technics.json', encoding='utf-8'))['rows'] if r['on']]; BULL = [{**r, 'code': r['disk']} for r in json.load(open(HERE + '/../sheets/pspi_bullets.json', encoding='utf-8'))['rows'] if r['on']]; ok("Clad 6's counter lists exactly the %d disks" % len(ON + TECH + BULL), [(r['code'], r['name'], 25000) for r in ON + TECH + BULL] == L, L)
shop(C, 2, 0, 1); C.until('0115'); time.sleep(3.6); ok('one bought for 25000', len(have(C, L[0][0])) == 1 and C.account()['Meseta'] == m0 - 25000, C.account()['Meseta'])
i = have(C, L[0][0])[0]['Id']; item_action(C, slot(C, i), 8, i); C.until('0105'); time.sleep(3.6); ok('used: %s is known' % L[0][1], any(a['Code'] == int(L[0][0], 16) for a in C.account()['Arts']), C.account()['Arts'])
C.say('/colony'); C.until('021B'); C.arrive()
# ---- a mission for two
invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
for P in ALL: P.id = P.lid(); P.drain(.3)
index = [a['Name'] for a in A.account()['Arts']]
for (i, code, _, name), art in zip(bag, ('Grand Crusher', 'Cyclone Dance', 'Vivi Dezza')):
    item_action(A, slot(A, i), 1, i); C.until('0105'); A.drain(.1); C.drain(.1); item_action(A, slot(A, i), 3, i, index.index(art), 0); A.drain(.3); got = C.drain(.4); told = [bytes(p) for p in got if cmd(p) == '0105']
    ok('%s on a %s: the second player is told (the art by its place in the list, as with every art)' % (art, name), any(p[0x35] == 3 and U(p, 0x38) == i and p[0x36] == index.index(art) for p in told), [bytes(p)[0x2C:].hex() for p in got])
    s = packet(1, 2, 92); s[0x34] = 3; s[0x38:0x3C] = struct.pack('<I', 0x21); A.send(s); got = C.drain(.5); ok('   and sees the swing', any(cmd(p) == '0102' for p in got), [cmd(p) for p in got])
# ---- drops
drops = []
for foe, number in FOE.items():
    left = 1; k = 0
    while left and k < 400: d, st, word, left = blow(A, number, A.id, bag[0][0]); k += 1
    for p in A.drain(.5): drops += [(foe, p[0x78:0x7C].hex(), p[0x2E:0x5C].decode('utf-16-le').split('\0')[0])] if cmd(p) == '0A02' else []
ours = [d for d in drops if d[1] in CODES]; psp = {f for f in FOE if f in SHEET['drops']['from']}
ok("Infinity's creatures drop the disks (chance made a thousand times as big), one each", {d[0] for d in ours} == psp and len(ours) == len(psp), ours); tech = [d for d in drops if d[1] in {r['code'] for r in TECH}]; ok('   and one of their technics each', {d[0] for d in tech} == psp and len(tech) == len(psp), tech); bull = [d for d in drops if d[1] in {r['code'] for r in BULL}]; ok('   and one of their bullets each', {d[0] for d in bull} == psp and len(bull) == len(psp), bull); ok('nobody else does', all(d[0] in psp for d in ours + tech + bull) and len(FOE) > len(psp), drops)
print('ALL PASS' if all(checks) else '%d BAD of %d' % (checks.count(False), len(checks)))
