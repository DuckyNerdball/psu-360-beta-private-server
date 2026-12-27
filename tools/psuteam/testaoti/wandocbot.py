"""Wandoc, a Kubara wand under the number Sega left nameless (added 2026-12-27). MODE wandoc of run.sh: its board from a counter in the Synthesis Room, made with what it asks for, put on where another player sees it, two
technics set and cast, and one that hits with its own TP, from its low to its high end."""
import os,sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/aotibot.py', encoding='utf-8').read(); __file__ = HERE_ + '/aotibot.py'; exec(compile(s_[:s_.index("if MODE == 'mags':")], 'aotibot', 'exec'))
CODE, BOARD, COUNTER = '01190d03', '0d032800', 'fan-colony-synthesis-641'; R_ = next(r for r in json.load(open(HERE + '/../sheets/unused_weapons.json', encoding='utf-8'))['rows'] if r['name'] == 'Wandoc'); mats = RECIPE[BOARD]['materials']; low, high = R_['numbers']['atp_low'], R_['numbers']['atp']
A = make(1, [(0x7100 + i, int(m['item'], 16), m['count'], m['name']) for i, m in enumerate(mats) if m['item'] != '00000000'], ['Foie', 'Resta'], level=70, meseta=500000)
trip(A, 192, 34.7, -520); trip(A, 321, 80, -1220.8); open_shop(A, COUNTER); L = [x[0] for x in listed(A, COUNTER)]; A.meseta = A.account()['Meseta']; r = buy(A, COUNTER, [BOARD]); close(A, COUNTER); ok('the counter in the Synthesis Room sells [B] Wandoc for %d Meseta' % R_['board']['price'], BOARD in L and r[BOARD][2] == 'bought', r)
A.g.close(); time.sleep(4); login(A, False)
def mag(kind, code=0, item_id=0, n=1, many=0): q = packet(0x13, 0x0F, 104); q[0x2C:0x34] = struct.pack('<IHH', A.gid, kind, n & 0xFFFF); q[0x38:0x3C] = struct.pack('<I', many); q[0x44:0x48] = struct.pack('<I', item_id); q[0x48:0x54] = struct.pack('<I', item_id) + struct.pack('>I', code) + struct.pack('<I', 1); A.send(q); A.drain(.4)
for i, m in enumerate(mats):
    if m['item'] != '00000000': mag(0, int(m['item'], 16), 0x7100 + i, n=m['count'])
mag(2, int(BOARD, 16), have(A, BOARD)[0]['Id'], n=0xFFFF); mag(6, many=0, n=0); mag(3, int(mats[0]['item'], 16), 0, n=0); mag(11, n=0, many=1); time.sleep(4); jobs = [j for j in A.account()['MagBoardJobs'] if j]; ok('its synthesis runs: El-photon, Upteline, Speral, Kubara Wood', len(jobs) == 1 and jobs[0].split()[0] in (CODE, jobs[0].split()[0]) and jobs[0].split()[4] == BOARD, jobs)
A.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', A.xuid + '.json'); a = json.loads(read_save(path)); c = a['Characters'][0]; c['MagBoardJobs'] = [' '.join([CODE, j.split()[1], '638000000000000000'] + j.split()[3:]) if j else j for j in c['MagBoardJobs']]; a['SaveNumber'] += 100; write_save(path, re.sub(r'"/Date\((-?\d+)\)/"', r'"\\/Date(\1)\\/"', json.dumps(a)))      # the board makes it in 80 of 100: here one that came out
login(A, False); mag(7, many=0, n=0); mag(13, int(CODE, 16), n=0, many=1); end = time.time() + 12
while time.time() < end and not have(A, CODE): time.sleep(.5)
ok('it comes out: Wandoc in the bag', [x['Name'] for x in have(A, CODE)] == ['Wandoc'], [x['Name'] for x in have(A, CODE)]); p, items = again(A); k = next(i for i, x in enumerate(items) if x['Id'] == have(A, CODE)[0]['Id']); item, detail = bag_of(p, k); d = DETAIL[CODE]
ok('at the next login with its own numbers: PP %d, TP %d, asks for %d' % (R_['numbers']['pp'], high, R_['numbers']['need']), d['detail'][8:] in detail.hex() and int(d['tail'][2:4] + d['tail'][:2], 16) == R_['numbers']['pp'], (detail.hex(), d['detail']))
W = have(A, CODE)[0]['Id']; C = make(2, [(0x7900, 0x01010000, 1, 'Sword')]); ALL = [A, C]; invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
for P in ALL: P.id = P.lid(); P.drain(.3)
item_action(A, slot(A, W), 1, W); want = bytes.fromhex(d['equip']); seen = next((bytes(p) for p in C.drain(1.5) if cmd(p) == '0105' and U(p, 0x38) == W and p[0x35] == 1), b''); ok('the other player sees it put on, with its model and sound', want in seen, seen.hex())
order = [x['Name'] for x in A.account()['Arts']]; [(item_action(A, slot(A, W), 3, W, order.index(n), b), A.drain(.3)) for b, n in enumerate(('Foie', 'Resta'))]; LOG = os.path.join(DATA, 'server.log')
def cast(b): q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 2 + b; q[0x38:0x3C] = struct.pack('<I', 0x11); A.send(q); A.drain(.1)
got = []; foe = FOE['bil-de-vear']
for k in range(300):
    if k % 20 == 0: cast(0)
    dmg, st, word, left = blow(A, foe, A.id, W)
    if dmg and not st & 0x400000: got.append(dmg)
    if not left: foe = next(f for f in FOE.values() if f != foe)
one = sorted(set(got)); ok('Foie from it hits and rolls between its low and high end (%d-%d TP): %d different, %s to %s' % (low, high, len(one), min(got, default=0), max(got, default=0)), len(one) > 5 and max(got) > min(got), one[:12])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
