"""Rows a host made by hand (Compass gives them an ObjectId) for an R-Mag, in a shop's list and in a mission's drops, while sheets/mag_types.json's switch moves (added 2026-12-26). hostrow.sh starts it,
once on each server: the rows are still one each and as they were, the shop sells the mag and a creature drops it, by the number that counts. usage: hostrowbot.py <account> <host> <rows file> 0 | 1      0: as wands and machineguns"""
import os, sys
MODE_ = sys.argv[-1]; os.environ['MAG_TYPES'] = MODE_; HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/aotibot.py', encoding='utf-8').read(); __file__ = HERE_ + '/aotibot.py'
exec(compile(s_[:s_.index("if MODE == 'mags':")], 'aotibot', 'exec'))
import mission_drops as DR
class Oid(bytes): pass
def bson(doc):      # as mission_drops.bson, with an ObjectId for _id
    out = b''
    for k, v in doc.items(): out += b'\x07' + k.encode() + b'\0' + bytes(v) if isinstance(v, Oid) else b'\x04' + k.encode() + b'\0' + bson({str(i): x for i, x in enumerate(v)}) if isinstance(v, list) else b'\x03' + k.encode() + b'\0' + bson(v) if isinstance(v, dict) else plain({k: v})[4:-1]
    return struct.pack('<i', len(out) + 5) + out + b'\0'
plain = DR.bson; DR.bson = bson; mg = DR.Mongo('127.0.0.1', 49709); DB = os.environ['PSU_TEST_DB']; ELSRAL = '01170b00'; COUNTER = 'fan-parum-grm-500'
SHOPLIST = next(c for c in mg.collections(DB + '-Shops') if any(d['_id'] == COUNTER + '-01190200' for d in mg.find(DB + '-Shops', c))); PLAY = next(m for m in MISSIONS if m['counter'] == 0 and m['rank'] == 'S2'); lists = [DR.drop_list(PLAY['group'], PLAY['rank'])]; places = [(DB + '-Shops', SHOPLIST)] + [(DB + '-Drops', c) for c in lists]; NOTE = os.environ['PSU_TEST_NOTE']
if not os.path.exists(NOTE):
    count = {}
    mg.insert(DB + '-Shops', SHOPLIST, [{'_id': Oid(bytes(range(0x5F, 0x6B))), 'name': 'Elsral', 'price': 1234, 'order': 0, 'item': ELSRAL}])
    foes = sorted({d['enemy'] for d in mg.find(DB + '-Drops', lists[0]) if d.get('kind') == 'enemy'}); mg.insert(DB + '-Drops', lists[0], [{'_id': Oid(bytes(range(0x60 + i, 0x6C + i))), 'name': 'Elsral', 'percent': 100.0, 'amount': 1, 'kind': 'enemy', 'enemy': f, 'roll': 77, 'item': ELSRAL, 'tier': 'Rare'} for i, f in enumerate(foes)])
    json.dump([len(mg.find(d, c)) for d, c in places], open(NOTE, 'w'))
want = json.load(open(NOTE)); now = [len(mg.find(d, c)) for d, c in places]; mine = [[r for r in mg.find(d, c) if r['name'] == 'Elsral' and (r['item'].lower() in (ELSRAL, '011b0b00'))] for d, c in places]
ok('types %s: %d lists with a host\'s own row, %s documents, as at the start' % (MODE_, len(places), sum(now)), now == want, (now, want)); ok('   no second row of the mag, their ids and numbers untouched', len(mine[0]) == 1 and mine[1] and all('$oid' in x['_id'] and x['item'] == ELSRAL for r in mine for x in r), [len(r) for r in mine])
time.sleep(1); A = make(1, [(0x7000, int('01050003', 16), 1, 'Ank Bico')], level=100, meseta=900000); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]
A.drain(.3); A.meseta = A.account()['Meseta']; [trip(A, *at) for at in ((192, 34.7, -520), (4.4, 116.9, -891.5), (-2.8, 226.4, -1289.9), (-482, 280, -1052), (-487, 5.5, 2), (-572, 0, -245))]
r = buy(A, COUNTER, [N(ELSRAL)]); ok('   the shop sells it for the host\'s price', r[N(ELSRAL)] == ('Elsral', 1234, 'bought') and len(have(A, N(ELSRAL))) == 1, r); again(A); A.drain(.3)
invite_all(A, [C]); [to_counter(P, 0) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', PLAY['quest']); A.send(q)
no = A.until('0C02')[0][0x2C]
if no: fail('the mission could not start: %d' % no)
C.until('1015'); warp(A, PLAY['quest'], 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
for P in ALL: P.id = P.lid(); P.drain(.3)
item_action(A, slot(A, 0x7000), 1, 0x7000); A.drain(.2); left = 1; k = 0; drops = []
while left and k < 600: d, st, word, left = blow(A, ENEMIES[0], A.id, 0x7000); k += 1
for p in A.drain(.6):
    if cmd(p) == '0A02': drops.append((p[0x78:0x7C].hex(), p[0x2E:0x5C].decode('utf-16-le').split('\0')[0]))
ok('   a creature of ' + PLAY['group'] + ' drops it, by the number that counts', (N(ELSRAL), 'Elsral') in drops, drops)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
