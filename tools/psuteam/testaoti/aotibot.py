"""The mags and what else tools/aoti_weapons.py brings (added 2026-12-26). run.sh starts it. usage: aotibot.py <account> <host> <rows file> mags | drops
mags: Pit, Pegi, Dori, Coni and Delpi bought at GRM's counter, the Mags counter in the Synthesis Room, the four R-Mag boards at the Parum Shop Row, a Duke and a Frauduke made of them; all twelve mags in a bag, each with its name and numbers. drops:
all twelve put on one after the other as a second player sees it; a Delnadian, Fulyen Curtz, a Bil De Vear, a Rappy and a Rogue go down in a mission, and what they leave is picked up."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/../testunused/unusedbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/../testunused/unusedbot.py'
exec(compile(s_[:s_.index("if MODE in ('fight', 'off', 'low'):")], 'unusedbot', 'exec'))
TYPED = json.load(open(HERE + '/../sheets/mag_types.json', encoding='utf-8')); TYPED = {m['old']: m['code'] for m in TYPED['mags']} if os.environ.get('MAG_TYPES', str(next(r['value'] for r in TYPED['rows'] if r['id'] == 'types'))) == '1' else {}
N = lambda c: TYPED.get(c, c)      # a mag by the number the server under test has for it (MAG_TYPES=1: AOTI's, sheets/mag_types.json)
AOTI = json.load(open(HERE + '/../sheets/aoti_weapons.json', encoding='utf-8'))
for r in AOTI['drops'] + AOTI['counter_items']: r['item'] = N(r['item'])
for m in json.load(open(HERE + '/../sheets/mag_types.json', encoding='utf-8'))['mags']: DETAIL[m['code']] = m
MINE = {r['item'] for r in AOTI['drops']}
MAGS = [('01190200', 'Pit'), ('01190300', 'Pegi'), ('01190400', 'Dori'), ('01190500', 'Coni'), ('01190700', 'Delpi'), ('01190603', 'Shato'), ('01170100', 'Duke'), ('01170700', 'Yactdike'), ('01170800', 'Ebrozike'), ('01170a00', 'Frauduke'), ('01170b00', 'Elsral'), ('01170603', 'Sonichi')]
MAGS = [(N(c), n) for c, n in MAGS]
def trip(P, x, y, z): walk(P, x, y, z); P.until('021B'); P.arrive(); P.drain(.1)
def shop(P, kind, param, count=0): q = packet(1, 0x0A, 0x3C); q[0x34], q[0x36], q[0x37] = kind, count, count if kind != 4 else 0; q[0x38:0x3C] = struct.pack('<I', param); P.send(q); return P.until('010A')[0]
def open_shop(P, c): t = packet(0x1A, 1, 0x40); t[0x30:0x34] = struct.pack('<I', SHOPS[c]['shop']); P.send(t); P.until('1A02')
def listed(P, c): p = shop(P, 1, SHOPS[c]['shop']); at = lambda k: 0x3C + k * 0x4C; return [(p[at(k) + 0x30:at(k) + 0x34].hex(), p[at(k):at(k) + 0x2E].decode('utf-16-le').split('\0')[0], U(p, at(k) + 0x34)) for k in range(p[0x36])]
def close(P, c): q = packet(1, 0x0A, 0x3C); q[0x34] = 5; q[0x38:0x3C] = struct.pack('<I', SHOPS[c]['shop']); P.send(q)
def buy(P, c, codes):
    open_shop(P, c); L = listed(P, c); out = {}
    for code in codes:
        k = next((k for k, x in enumerate(L) if x[0] == code), None)
        if k is None: out[code] = 'not on the list of %d' % len(L); continue
        m = P.meseta; p = shop(P, 2, k, 1); P.until('0115'); out[code] = (L[k][1], L[k][2], 'bought' if not p[0x35] & 1 and P.meseta == m - L[k][2] else 'refused')
    time.sleep(3.6); close(P, c); return out
if MODE == 'mags':
    made = [('0d0b4a00', N('01170100'), 'Duke'), ('0d0b5400', N('01170a00'), 'Frauduke')]; mats = {}
    for b, _, _ in made:
        for m in RECIPE[b]['materials']: mats[m['item']] = (mats.get(m['item'], (0,))[0] + m['count'], m['name'])
    bag = [(0x7000 + i, int(c, 16), 1, n) for i, (c, n) in enumerate(MAGS)] + [(0x7100 + i, int(c, 16), n, nm) for i, (c, (n, nm)) in enumerate(mats.items())]
    A = make(1, bag, level=100, meseta=9000000); p, items = again(A); held = {x['Id']: k for k, x in enumerate(items)}; bad = []
    for (i, code, _, name) in bag[:12]:
        e, d = bag_of(p, held[i]); want = DETAIL['%08x' % code]
        if e[8:0xC].hex() != '%08x' % code or name.encode('utf-16-le') not in bytes(d) + bytes(p) or bytes.fromhex(want['detail'])[4:12] not in bytes(d): bad.append(name)
    ok('a login: all twelve mags in the bag, each with its name, PP, ATP or TP and what it asks for', not bad, bad)
    A.drain(.3); A.meseta = A.account()['Meseta']
    [trip(A, *at) for at in ((192, 34.7, -520), (4.4, 116.9, -891.5), (-2.8, 226.4, -1289.9), (-482, 280, -1052), (-487, 5.5, 2), (-572, 0, -245))]
    r = buy(A, 'fan-parum-grm-500', [c for c, _ in MAGS[:5]]); ok('GRM\'s counter sells Pit, Pegi, Dori, Coni and Delpi', [r[c][0] for c, _ in MAGS[:5] if r[c][2] == 'bought'] == [n for _, n in MAGS[:5]], r); ok('   in the bag, two of each now', all(len(have(A, c)) == 2 for c, _ in MAGS[:5]))
    trip(A, 0, 0, 272); trip(A, -181.6, 1.0, -221); r = buy(A, 'fan-parum-shop-row-533', ['0d0b4a00', '0d0b5000', '0d0b5300', '0d0b5400']); ok('the Parum Shop Row sells the boards of Duke, Yactdike, Ebrozike and Frauduke', len(r) == 4 and all(x[2] == 'bought' for x in r.values()), r)
    A.say('/colony'); A.until('021B'); A.arrive(); trip(A, 192, 34.7, -520); trip(A, 321, 80, -1220.8); open_shop(A, 'mags-counter'); L = [x[0] for x in listed(A, 'mags-counter')]; close(A, 'mags-counter'); r = buy(A, 'mags-counter', ['0d0c1200', '07010300', N('01190200')])
    ok('the Mags counter in the Synthesis Room lists its %d things in order; a board, a photon and a Pit bought' % len(L), L == [x['item'] for x in AOTI['counter_items']] and all(x[2] == 'bought' for x in r.values()), r)
    A.say('/colony'); A.until('021B'); A.arrive(); A.g.close(); time.sleep(4); login(A, False)      # a login starts in the own room, with the mag
    def mag(kind, code=0, item_id=0, n=1, many=0): q = packet(0x13, 0x0F, 104); q[0x2C:0x34] = struct.pack('<IHH', A.gid, kind, n & 0xFFFF); q[0x38:0x3C] = struct.pack('<I', many); q[0x44:0x48] = struct.pack('<I', item_id); q[0x48:0x54] = struct.pack('<I', item_id) + struct.pack('>I', code) + struct.pack('<I', 1); A.send(q); A.drain(.4)
    for i, code, n, nm in bag[12:]: mag(0, code, i, n=n)
    got = []
    for k, (b, prod, name) in enumerate(made):
        item = have(A, b)[0]; mag(2, int(b, 16), item['Id'], n=0xFFFF); mag(6, many=k, n=0); mag(3, int(RECIPE[b]['materials'][0]['item'], 16), 0, n=0); mag(11, n=0, many=1); time.sleep(3.8); job = next((j for j in A.account()['MagBoardJobs'] if j and j.split()[0] == prod), None); got.append((name, job))
    ok('[B] Duke and [B] Frauduke: under way', all(j for _, j in got), got)
    A.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', A.xuid + '.json'); s = read_save(path); s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), s)
    for _, j in got:
        if j: f = j.split(); s = s.replace(j, ' '.join(f[:2] + ['638000000000000000'] + f[3:]))
    write_save(path, s); login(A, False); A.drain(.4)
    for k in range(2): mag(7, many=k, n=0); mag(13, int(made[k][1], 16), n=0, many=1)
    time.sleep(3.8); n = {name: len(have(A, c)) for _, c, name in made}; ok('   done: a second Duke; the Frauduke (80%) comes or fails, as its board says', n['Duke'] == 2 and n['Frauduke'] in (1, 2), n)
else:
    A = make(1, [(0x7000, int('01050003', 16), 1, 'Ank Bico')] + [(0x7001 + i, int(c, 16), 1, n) for i, (c, n) in enumerate(MAGS)]); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]
    invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
    if A.until('0C02')[0][0x2C]: fail('the mission could not start')
    C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
    for P in ALL: P.id = P.lid(); P.drain(.3)
    seen = []
    for i, (code, name) in enumerate(MAGS):
        C.drain(.02); item_action(A, slot(A, 0x7001 + i), 1, 0x7001 + i); want = bytes.fromhex(DETAIL[code]['equip']); got = None
        while got is None: p, _ = C.until('0105'); got = want in bytes(p) if U(p, 0x38) == 0x7001 + i and p[0x35] == 1 else None
        seen.append(got or (name, p.hex())); A.drain(.05)
    ok('all twelve mags put on one after the other: the second player gets each one\'s model, shots and sound', all(x is True for x in seen), [x for x in seen if x is not True])
    item_action(A, slot(A, 0x7000), 1, 0x7000); A.drain(.2); drops = []
    for foe, number in FOE.items():
        left = 1; k = 0
        while left and k < 600: d, st, word, left = blow(A, number, A.id, 0x7000); k += 1
        for p in A.drain(.35):
            if cmd(p) == '0A02': drops.append((foe, p[0x78:0x7C].hex(), p[0x2E:0x5C].decode('utf-16-le').split('\0')[0], bytes(p[0x74:0x94])))
    ours = [d for d in drops if d[1] in MINE]; want = {(d['from'], d['item']) for d in AOTI['drops'] if int(d['level']) <= 120}; ok('drops: each from its own creature only', ours and all((d[0], d[1]) in want for d in ours), [d[:3] for d in ours])
    must = {('delnadian', N('01190603')), ('delnadian', N('01170603')), ('fullyen-curtz', '01120b00'), ('bil-de-vear', '01020903'), ('rappy', '01070903'), ('rogues-male', '01180a03')}; got = {(d[0], d[1]) for d in ours}; ok('   Shato and Sonichi, Love Inferno, Melan Knuckle, Rappy Tippies, Dallgunrod among them', must <= got, must - got)
    three = [next(d for d in ours if d[1] == c) for c in ('01120b00', '01020903', '0d0a0b00')]
    for d in three: pick = packet(1, 6, 92); pick[0x35] = 6; pick[0x3C:0x5C] = d[3]; A.send(pick); A.until('0106')
    end = time.time() + 20
    while time.time() < end and not all(have(A, d[1]) for d in three): time.sleep(.5)      # the save, late on a busy disk
    ok('picked up: ' + ', '.join(d[2] for d in three), all(have(A, d[1]) for d in three)); p, items = again(A); ok('   and there at the next login', all(have(A, d[1]) for d in three))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
