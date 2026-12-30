"""What lies on the floor keeps all it has (added 2026-12-27: a weapon put down lost its grind, element and the rest). MODE ground of run.sh. One player puts down a ground gun, a rod with technics, a shield and a saber with
elements of their own, a disc with a level, some of a stack and Meseta; goes away; a player who comes later sees them as they are, a full bag can't take one and it stays whole, the other takes everything, and gives it back
the same way. Every field of the save is compared, and the bytes the games get."""
import os,sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/aotibot.py', encoding='utf-8').read(); __file__ = HERE_ + '/aotibot.py'; exec(compile(s_[:s_.index("if MODE == 'mags':")], 'aotibot', 'exec'))
ART_ = {r['name']: int(r['code'], 16) for r in sheet('photon_arts')}; own = lambda **k: ''.join(',"%s":%s' % (a, json.dumps(v)) for a, v in k.items())
THINGS = [(0x01140000, 'Handgun', 1, dict(Grind=7, GrindLimit=12, CritAtp=15, CritElement=4, Element=2, ElementPercent=28, PpUsed=33)), (0x01180000, 'Rod', 1, dict(Grind=3, PpUsed=11, Technics=[ART_['Foie'], ART_['Resta'], 0, ART_['Giresta']])),
    (0x02010000, 'Carline', 1, dict(Element=5, ElementPercent=17)), (0x01090000, 'Saber', 1, dict(Element=3, ElementPercent=40)), (0x04010400, 'Tornado Break', 1, dict(ArtLevel=14)), (0x07010000, 'Photon', 12, {})]
line_ = item_line; item_line = lambda i, code, count, name, more='': re.sub(r',"Technics":\[\](?=.*"Technics")', '', line_(i, code, count, name, more)).replace(',"PpUsed":0', '' if '"PpUsed"' in more else ',"PpUsed":0', 1); g_ = make.__globals__; g_['item_line'] = item_line
A = make(1, [(0x7000 + i, c, n, name, own(**v)) for i, (c, name, n, v) in enumerate(THINGS)], ['Foie', 'Resta', 'Giresta'], level=70, meseta=5000)
FIELDS = ('Code', 'Count', 'Name', 'Grind', 'GrindLimit', 'CritAtp', 'CritElement', 'Element', 'ElementPercent', 'PpUsed', 'Disc', 'ArtLevel', 'Technics'); fields = lambda x: tuple(tuple(x[f]) if isinstance(x.get(f), list) else () if f == 'Technics' else x.get(f, 0) for f in FIELDS)
bag = lambda P: P.account()['Items']; kinds = {c for c, *_ in THINGS}; ours = lambda P: sorted(map(fields, (x for x in bag(P) if x['Code'] in kinds and x['Id'] >= 0x2000)))
def until(f, wait=15):
    end = time.time() + wait
    while time.time() < end and not f(): time.sleep(.3)
    return f()
DROP, FLOOR, PICK = (0x3E, 0x6C, 0x84), (0x2E, 0x5C, 0x74), 0x3C      # name, detail, the item's 0x20 bytes in 0105 action 10h and 0A02; the item in 0106
grind_, element_ = (lambda b: b[0x12] >> 4), (lambda b: (b[0x14], b[0x15])); code_ = lambda b: int.from_bytes(b[4:8], 'big'); G = {c: v for c, _, _, v in THINGS}
def shown(b, detail=None):      # what the game reads of it: grind, element and its percent (a critical's percent counts on top), full PP less what is used
    v = G[code_(b)]; el = v.get('Element', 0); own_ = not el or element_(b) == (el, v['ElementPercent'] + (v.get('CritElement', 0) if v.get('Grind') else 0)); used = int.from_bytes(b[0xC:0xE], 'little') - int.from_bytes(b[0xE:0x10], 'little')
    return grind_(b) == v.get('Grind', 0) and own_ and (code_(b) >> 24 != 1 or abs(used) == v.get('PpUsed', 0)) and (detail is None or not el or ((detail[0x10] & 15, detail[0x11]) if code_(b) >> 24 == 2 else (detail[0xF], detail[0x10])) == (el, v['ElementPercent']))      # a shield has it elsewhere (2026-12-29)
def put_down(P, item, n, k):
    q = packet(1, 5, 80); q[0x2C:0x30] = struct.pack('<I', P.gid); q[0x35] = 5; q[0x3C:0x40] = struct.pack('<I', n); q[0x40:0x4C] = struct.pack('<3f', 10 + k * 3, 0, 5)
    if item is None: q[0x37] = 0x12
    else: q[0x34] = slot(P, item['Id']); q[0x38:0x3C] = struct.pack('<I', item['Id'])
    P.send(q); return next((p for p in P.drain(1) if cmd(p) == '0105' and p[0x35] == 0x10), None)
def take(P, block): q = packet(1, 6, 92); q[0x35] = 6; q[0x3C:0x5C] = block; P.send(q); return next((p for p in P.drain(1) if cmd(p) == '0106'), None)
def give_all(P): return [(x['Code'], put_down(P, x, x['Count'], k)) for k, x in enumerate([x for x in bag(P) if x['Code'] in kinds and x['Id'] >= 0x2000])]
def colony(P):      # into the colony; what lies there comes while the place loads
    heard = []; rd = P.rd; P.rd = lambda *a, **k: (lambda p: (heard.append(p), p)[1])(rd(*a, **k)); P.say('/colony'); P.until('021B'); P.arrive(); heard += P.drain(1); P.rd = rd
    return {code_(bytes(p[0x74:0x94])): (bytes(p[0x74:0x94]), bytes(p[0x5C:0x74])) for p in heard if p is not None and cmd(p) == '0A02'}
want = ours(A); ok('the owner holds them, each with its own values', len(want) == len(THINGS) and want == sorted(fields(dict(Code=c, Count=n, Name=name, **v)) for c, name, n, v in THINGS), want)
C = make(2, [(0x7900, 0x01010000, 1, 'Sword')], level=70); C.g.close(); A.drain(.5); got = give_all(A); wrong = [(hex(c), p and p[DROP[2]:DROP[2] + 0x20].hex()) for c, p in got if p is None or not shown(p[DROP[2]:DROP[2] + 0x20], p[DROP[1]:DROP[1] + 24])]
ok('put down in the colony: the owner\'s game gets each as it is', len(got) == len(THINGS) and not wrong, wrong); ok('   and they are out of the bag', until(lambda: not ours(A)), ours(A)); put_down(A, None, 300, 9)
time.sleep(3); login(C, False); floor = colony(C); ok('someone who comes later sees them lie there as they are', kinds <= set(floor) and all(shown(*floor[c]) for c in kinds), [(hex(c), floor.get(c, (b'', 0))[0].hex()) for c in kinds if c not in floor or not shown(*floor[c])])
A.g.close(); time.sleep(4)      # the owner goes; what lies there stays
r = {c: take(C, floor[c][0]) for c in kinds if c in floor}; ok('the owner gone, the other takes them all: each comes with everything it had', until(lambda: ours(C) == want), [x for x in ours(C) if x not in want] + ['missing'] + [x for x in want if x not in ours(C)])
rod = r.get(0x01180000); ok('   the game gets the rod with its grind; this player knows none of its technics', rod is not None and rod[0x37] == 0 and shown(rod[PICK:PICK + 0x20]) and not any(rod[PICK + 0x18:PICK + 0x20]), rod and rod[PICK:PICK + 0x20].hex())
login(A, False); colony(A); back = give_all(C); blocks = [bytes(p[DROP[2]:DROP[2] + 0x20]) for _, p in back if p]
r = [take(A, b) for b in blocks]; ok('put down again and taken back by the owner: nothing of it is lost', len(blocks) == len(THINGS) and until(lambda: ours(A) == want), [x for x in ours(A) if x not in want] + ['missing'] + [x for x in want if x not in ours(A)])
rod = next((p for p in r if p and code_(bytes(p[PICK:PICK + 0x20])) == 0x01180000), None); links = rod and list(rod[PICK + 0x18:PICK + 0x20]); ok('   and the rod has its technics on its buttons again', rod is not None and links[0] and links[2] and not links[4] and links[6], links)
C.drain(.5); r = take(C, blocks[0]); ok('what was taken can\'t be taken twice', r is None and not until(lambda: ours(C), 3), ours(C))
gun = next(x for x in bag(A) if x['Code'] == 0x01140000 and x['Id'] >= 0x2000); p = put_down(A, gun, 1, 1); block = bytes(p[DROP[2]:DROP[2] + 0x20])
C.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', C.xuid + '.json'); a = json.loads(read_save(path)); ch = a['Characters'][0]; ch['Items'] += [dict(ch['Items'][0], Id=0x5000 + i, Code=0x01090000, Name='Saber', Type=1, Count=1, Equipped=0, Grind=0, Technics=[]) for i in range(60 - len(ch['Items']))]; a['SaveNumber'] += 100; write_save(path, re.sub(r'"/Date\((-?\d+)\)/"', r'"\\/Date(\1)\\/"', json.dumps(a)))
login(C, False); colony(C); r = take(C, block); ok('a full bag can\'t take it', len(bag(C)) == 60 and r is not None and r[0x37] != 0 and not [x for x in bag(C) if x['Code'] == 0x01140000 and x.get('Grind')], (len(bag(C)), r and r[0x34:0x38].hex()))
take(A, block); ok('   it still lies there, whole', until(lambda: any(fields(x) == fields(gun) for x in bag(A))), [fields(x) for x in bag(A) if x['Code'] == 0x01140000])
# into the mag's storage and out of it again, a login in between (with MongoDB it forgot a rod's technics)
A.g.close(); time.sleep(4); login(A, False); was = ours(A); single = [x for x in bag(A) if x['Code'] in kinds and x['Id'] >= 0x2000 and x['Count'] == 1]
def mag(kind, code=0, item_id=0, n=1, many=0): q = packet(0x13, 0x0F, 104); q[0x2C:0x34] = struct.pack('<IHH', A.gid, kind, n & 0xFFFF); q[0x38:0x3C] = struct.pack('<I', many); q[0x44:0x48] = struct.pack('<I', item_id); q[0x48:0x54] = struct.pack('<I', item_id) + struct.pack('>I', code) + struct.pack('<I', 1); A.send(q); A.drain(.4)
for x in single: mag(0, x['Code'], x['Id'])
gone_ = until(lambda: not [x for x in bag(A) if x['Code'] in {y['Code'] for y in single} and x['Id'] >= 0x2000]); A.g.close(); time.sleep(4); login(A, False); mag(0x16, n=0); colony(A); time.sleep(4); inside = A.account()['MagStored']      # read again from the mag's document where there is one
ok('in the mag\'s storage each has all it had', gone_ and sorted(map(fields, inside)) == sorted(map(fields, single)), [fields(x) for x in inside if fields(x) not in list(map(fields, single))] + ['missing'] + [fields(x) for x in single if fields(x) not in list(map(fields, inside))])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
