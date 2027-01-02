"""Riding over things on the ground picks them up (added 2026-12-30; sheets/ride_pickup.json, server/Servers/LobbyRidePickup.cs): three fake players on a practice server of its own. C on foot puts things down, A and B ride past.
  4.9 and 5.1 metres, at full speed between two messages, over a jump, above the head, two riders at one thing, a full bag, a full stack, Meseta, what boxes leave, with its grind and element, what a rider puts down, off the board while it
  rolls, on foot, on the bike, and at the end every thing counted: nothing lost, nothing twice.
usage: python -X utf8 tools/ridepickupbot.py <account json holding a character> <PSUPrivateServer.exe> <empty folder for the server> <first port> [off: the exe was built with on 0]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SRC, EXE, HOME, PORT = sys.argv[1:5]; OFF = 'off' in sys.argv[5:]
import vehicle_test_mission as V      # noqa: E402
docs = V.docs(); AIR, BIKE = [m[0] for m in V.MISSIONS]; lists, boxes = {}, {}
for (end, coll), rows in docs.items(): (lists if end == '-Missions' else boxes).setdefault(coll, []).extend(json.loads(json.dumps(rows)))
for m in lists['Missions']: m['ownDrops'] = False      # its boxes leave what the server's own do
one = boxes[AIR][0]; boxes[AIR] = [dict(one, _id='b1-box-%d' % (i + 1), x=-900.0 + 60 * (i % 12), z=600.0 + 60 * (i // 12), dropTable=0, dropType=i % 2, id=0x300 + i) for i in range(24)]
FILE = HOME + '-missions.json'; os.makedirs(os.path.dirname(FILE), exist_ok=True); json.dump({'lists': lists, 'boxes': boxes}, open(FILE, 'w'))
sys.argv = [sys.argv[0], SRC, EXE, FILE, HOME, PORT]; s = open(os.path.join(HERE, 'weeklybot.py'), encoding='utf-8').read(); exec(compile(s[:s.index('# ---- the story')], 'weeklybot', 'exec'))
for z in [d for d in DOORS if d['counter'] == V.COUNTER][:1]: CITY = ZONES[z['place']]

class Rider(Player):
    def say(p, sub, size, *f):
        q = packet(0xF, sub, size); [struct.pack_into('<' + t, q, o, v) for o, t, v in f]; p.s.sendall(q)
    def ride(p, v, off=0): p.say(2, 0x38, (0x2C, 'I', p.lid), (0x30, 'I', v), (0x34, 'B', 0), (0x35, 'B', off)); p.on = v
    def drive(p, x, y, z, v=None): p.say(3, 0x54, (0x2C, 'I', v or p.on), (0x30, 'f', x), (0x34, 'f', y), (0x38, 'f', z), (0x3C, 'f', 5.0), (0x4A, 'H', 0x4000), (0x50, 'B', 2))
    def step(p, x, y, z): q = packet(5, 3, 0x70); q[0x2C:0x30] = struct.pack('<I', p.gid); q[0x44:0x50] = struct.pack('<fff', x, y, z); p.s.sendall(q)
    def put(p, x, y, z, item=None, count=1, meseta=0):
        """On the ground, as a player puts it: 0105 action 5. What it is called there."""
        p.quiet(.05); q = packet(1, 5, 76); q[0x34], q[0x35], q[0x37] = 0, 5, 0x12 if meseta else item['Code'] >> 24 & 0xFF; q[0x38:0x3C] = struct.pack('<I', 0xFFFFFFFF if meseta else item['Id']); q[0x3C:0x4C] = struct.pack('<Ifff', meseta or count, x, y, z); p.s.sendall(q)
        a = p.until('0105'); assert a[0x35] == 0x10, 'could not put it down'; return struct.unpack('<I', a[0x84:0x88])[0]
    def press(p, block): q = packet(1, 6, 0x5C); q[0x35], q[0x36] = 6, 1; q[0x3C:0x5C] = block; p.s.sendall(q)
    def news(p, wait=.35):
        """(things it was given: id, who, one refused) since the last look"""
        p.quiet(wait); l, p.seen = p.seen, []; got = [(struct.unpack('<I', x[0x3C:0x40])[0], struct.unpack('<I', x[0x30:0x34])[0], x[0x36]) for x in l if cmd(x) == '0106' and x[0x35] == 6]; p.last = l; return [g[:2] for g in got if g[2] != 3], [g[0] for g in got if g[2] == 3]

A, B, C = Rider('RIDERA', 'feedfacecafee101'), Rider('RIDERB', 'feedfacecafee102'), Rider('WALKERC', 'feedfacecafee103'); ALL = (A, B, C); BOARD = 0xEF0
if os.path.exists(HOME): shutil.rmtree(HOME)
os.makedirs(HOME + '/game'); open(os.path.join(HOME, 'server.ini'), 'w').write('sheets_dir =\nrare_mission_percent = 0\nmongo_uri =\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\n' % (HOME.replace('\\', '/'), PORT, PORT + 1, PORT + 2, PORT + 3))
S = Server()
for p in ALL: p.login(True); p.leave()
S.stop(); W = {}
MATE, STACK = 0x03010000, next(r['max'] for r in sheet('stack_limits')['rows'] if r['item'] == '03010000' and not r['new_stack'])
def goods(c):      # C has forty different things to put down, one of them ground and with an element; the riders nothing but what they wear
    base = next(i for i in c['Items'] if i['Code'] >> 24 == 1); c['Items'] = [i for i in c['Items'] if i['Code'] >> 24 != 3 and i['Equipped']] + [dict(base, Id=0x8000 + k, Equipped=0, OffPalette=1, Grind=3 if k == 0 else 0, Element=1 if k == 0 else 0, ElementPercent=22 if k == 0 else 0) for k in range(40)]
    c['Items'].append(dict(base, Id=0x9000, Code=MATE, Type=3, Name='Monomate', Count=STACK, Equipped=0, OffPalette=1)); c['Meseta'] = 5000
def bare(c): c['Items'] = [i for i in c['Items'] if i['Code'] >> 24 != 3]; c['Meseta'] = 0
for p in ALL: edit(p, goods if p is C else bare); edit(p, lambda c: c.update(Map=CITY['id'], LastFieldMap=CITY['id'], X=0, Y=0, Z=0, ClassPending=False))
WHOLE = lambda: sum(i['Count'] for p in ALL for i in person(read(p), p)['Items'] if (i['Code'] >> 24) in (1, 3)); MONEY = lambda: sum(person(read(p), p)['Meseta'] for p in ALL); whole, money = WHOLE(), MONEY()
NAME = next(i for i in person(read(C), C)['Items'] if i['Id'] == 0x8000)['Name']; GIVEN = sum(i['Count'] for p in ALL for i in person(read(p), p)['Items'] if i['Code'] >> 24 == 1 and i['Name'] == NAME)
S = Server(); [p.login() for p in ALL]

def go(name):
    for p in (B, C):
        if name == AIR: q = packet(0x10, 0x0A, 0x70); q[0x2C:0x30] = struct.pack('<I', p.gid); A.s.sendall(q); i = p.until('100A'); q = packet(0x10, 0x0C, 0x80); q[0x2C:0x3C] = i[0x2C:0x3C]; q[0x3C] = 1; q[0x40:0x80] = i[0x3C:0x7C]; p.s.sendall(q); A.until('1005'); A.quiet(); p.quiet()
    for p in ALL: p.counter(name)
    A.start(name)
    for p in (B, C): p.lid = struct.unpack('<H', p.until('0236')[8:10])[0]; p.s.sendall(packet(8, 8, 48)); p.until('1202')
    [p.quiet(.6) for p in ALL]; assert len({p.lid for p in ALL}) == 3, [p.lid for p in ALL]; [p.news() for p in ALL]

go(AIR); things = lambda n=iter(range(40)): dict(Id=0x8000 + next(n), Code=0x01000000)
A.ride(BOARD); B.ride(BOARD + 1); [p.news() for p in ALL]; Y = 0.0
def past(p, x0, x1, z, steps=1, y=Y):
    for k in range(steps + 1): p.drive(x0 + (x1 - x0) * k / steps, y, z)
def lane(p, z): p.drive(5000, Y, z); p.drive(-2000, Y, z)      # to the start of another line: two jumps, nothing on the way
first = things(); g = C.put(0, Y, 49, first); lane(A, 0); past(A, -200, 200, 0, 8); n = A.news(); m = C.news(); mine = [(g, A.lid)]
if OFF:
    ok('switched off: nothing is picked up by riding', n == ([], []) and m == ([], [])); block = None; [p.leave() for p in ALL]; S.stop(1); print('FAILED' if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
ok('past at 4.9 metres: theirs, and the others see it go', n == (mine, []) and m == (mine, []), (n, m)); time.sleep(4); have = [i for i in person(read(A), A)['Items'] if i['Grind'] == 3]; ok('with its grind and its element', len(have) == 1 and (have[0]['Element'], have[0]['ElementPercent']) == (1, 22), have)
g2 = C.put(0, Y, 51, things()); lane(A, 0); past(A, -200, 200, 0, 8); ok('past at 5.1 metres: it stays', A.news() == ([], [])); lane(A, 20); past(A, -200, 200, 20, 8); ok('nearer: theirs', A.news()[0] == [(g2, A.lid)])
g = C.put(0, Y, 49, things()); lane(A, 0); past(A, -250, 250, 0); ok('at full speed, 500 units from one message to the next, at 4.9 metres', A.news()[0] == [(g, A.lid)])
g = C.put(0, Y, 51, things()); lane(A, 0); past(A, -250, 250, 0); ok('at full speed at 5.1: it stays', A.news() == ([], [])); lane(A, 45); past(A, -30, 30, 45, 2); A.news()
g = C.put(0, Y, 0, things()); lane(A, 0); past(A, -350, 350, 0); ok('a jump of 700 is no ride: it stays', A.news() == ([], [])); A.drive(0, Y, 10); ok('standing beside it', A.news()[0] == [(g, A.lid)])
g = C.put(0, Y + 60, 0, things()); lane(A, 0); past(A, -200, 200, 0, 4); ok('six metres above the way: it stays', A.news() == ([], [])); past(A, 200, -200, 0, 4, Y + 30); ok('three metres above: theirs', A.news()[0] == [(g, A.lid)])
r = [C.put(x, Y, 0, things()) for x in (-100, 0, 100)]; lane(A, 0); past(A, -250, 250, 0); ok('three on one line: all three', sorted(A.news()[0]) == sorted((k, A.lid) for k in r))
# Meseta
C.put(0, Y, 0, meseta=700); lane(A, 0); past(A, -200, 200, 0, 4); n = A.news(); ok('Meseta: theirs, and the purse is told', len(n[0]) == 1 and '0115' in [cmd(x) for x in A.last]); time.sleep(4); ok('700 of it', person(read(A), A)['Meseta'] == 700)
# two riders at one thing
twice = []
for k in range(12):
    g = C.put(0, Y, 0, things()) if k < 8 else C.put(0, Y, 0, meseta=10); lane(A, 5); lane(B, -5); A.drive(-200, Y, 5); B.drive(-200, Y, -5); A.news(.05); B.news(.05); C.news(.05)
    if k % 2: A.drive(200, Y, 5); B.drive(200, Y, -5)
    else: B.drive(200, Y, -5); A.drive(200, Y, 5)
    a, b, c = A.news(.2), B.news(.2), C.news(.2); twice.append((a[0] == b[0] == c[0] and len(a[0]) == 1 and a[0][0][0] == g, a, b))
ok('two riders at one thing, twelve times: one of them has it, all three see the same', all(t[0] for t in twice), [t for t in twice if not t[0]][:2])
# what a rider puts down themself
mine = person(read(A), A)['Items']; time.sleep(4); own = next(i for i in person(read(A), A)['Items'] if i['Code'] >> 24 == 1 and not i['Equipped'] and i['Grind'] == 0); g = A.put(0, Y, 0, own); lane(A, 0); past(A, -200, 200, 0, 4); ok('what A put down stays down for A', A.news() == ([], [])); lane(B, 0); past(B, -200, 200, 0, 4); ok('and is there for B', B.news()[0] == [(g, B.lid)])
# a full stack
mates = dict(Id=0x9000, Code=MATE); g = C.put(0, Y, 0, mates, STACK - 1); lane(B, 0); past(B, -200, 200, 0, 4); ok('Monomates: a stack', B.news()[0] == [(g, B.lid)]); C.s.sendall(b''); A.news()
g3 = C.put(0, Y, 0, mates); lane(B, 0); past(B, -200, 200, 0, 4); ok('one more fits', B.news()[0] == [(g3, B.lid)]); time.sleep(4); left = [i for i in person(read(C), C)['Items'] if i['Code'] == MATE]; ok('C has none left', not left)
b = next(i for i in person(read(B), B)['Items'] if i['Code'] == MATE); ok('B holds the most there can be', b['Count'] == STACK); lane(A, 300); past(A, 300, 310, 300); A.news(); B.news()
# off the board, while it rolls on; on foot
g = C.put(0, Y, 0, things()); lane(A, 0); A.drive(-300, Y, 0); A.ride(BOARD, 1); A.news(); past(A, -300, 300, 0, 6); [A.step(x, Y, 0) for x in range(-200, 201, 40)]; ok('off the board, which still rolls, and on foot: it stays', A.news() == ([], [])); A.press(struct.pack('<I', g) + bytes(28)); ok('the button takes it as ever', A.news()[0] == [(g, A.lid)])
# boxes
A.ride(BOARD + 2); A.news(); lay = {}
C.quiet(); C.seen = []; [C.hit(0x400 + k) for k in range(24)]; C.quiet(.6); lay = {struct.unpack('<I', x[0x74:0x78])[0]: struct.unpack('<fff', x[0x94:0xA0]) for x in C.seen if cmd(x) == '0A02'}; NAMES_ = {struct.unpack('<I', x[0x74:0x78])[0]: x[0x78:0x7C].hex() + ' x%d' % (struct.unpack('<I', x[0x7C:0x80])[0] & 0x7FFFFFFF) for x in C.seen if cmd(x) == '0A02'}; C.seen = []; lane(A, 600); got, no = [], []
for row in range(2): lane(A, 600 + 60 * row); past(A, -960, -180, 600 + 60 * row, 3, next(iter(lay.values()))[1] if lay else Y); n = A.news(.3); got += n[0]; no += n[1]
over = [NAMES_[k][:8] for k in lay if k not in dict(got)]; time.sleep(4); full = {'%08x' % i['Code']: i['Count'] for i in person(read(A), A)['Items'] if '%08x' % i['Code'] in over}
ok('what %d boxes left: all of it, but %d of which A holds a full stack (%s), said once a kind' % (len(lay), len(over), full), len(lay) > 3 and len(got) + len(over) == len(lay) and set(over) == set(full) == {NAMES_[k][:8] for k in no} and len(no) == len(full), (over, full, no, len(got)))
time.sleep(4); [p.leave() for p in ALL]; S.stop()
now = WHOLE(); weapons = lambda c: sum(i['Count'] for i in c['Items'] if i['Code'] >> 24 == 1 and i['Name'] == NAME); given = sum(weapons(person(read(p), p)) for p in ALL); ok('counted: what C had to give is in the three bags, nothing lost, nothing twice', given == GIVEN, (GIVEN, given)); ok('and the Monomates', sum(i['Count'] for p in ALL for i in person(read(p), p)['Items'] if i['Code'] == MATE) >= STACK)
# a full bag
def fill(c): base = next(i for i in c['Items'] if i['Code'] >> 24 == 1); c['Items'] = c['Items'][:20]; c['Items'] += [dict(base, Id=0xA000 + k, Equipped=0, OffPalette=1, Grind=0) for k in range(60 - len(c['Items']))]
edit(A, fill); edit(C, lambda c: goods(c)); [edit(p, lambda c: c.update(Map=CITY['id'], LastFieldMap=CITY['id'], X=0, Y=0, Z=0)) for p in ALL]; before = WHOLE(); S = Server(); [p.login() for p in ALL]; go(AIR); A.ride(BOARD); A.news(); items = iter(range(40)); th = lambda: dict(Id=0x8000 + next(items), Code=0x01000000)
g = [C.put(x, Y, 0, th()) for x in (0, 30, 60)]; lane(A, 0); past(A, -200, 200, 0, 8); past(A, 200, -200, 0, 8); past(A, -200, 200, 0, 8); n = A.news(); ok("a full bag: it stays, and the game's own line comes once", n[0] == [] and len(n[1]) == 1 and n[1][0] in g, n)
gm = C.put(0, Y, 0, meseta=50); past(A, 200, -200, 0, 8); n = A.news(); ok('Meseta has room even so', n == ([(gm, A.lid)], []), n); ok('they lie there still', C.news() == ([(gm, A.lid)], []))
one = next(i for i in person(read(A), A)['Items'] if i['Id'] == 0xA000); own = A.put(900, Y, 900, one); past(A, -200, 200, 0, 8); n = A.news(); ok('a place is free: one comes into it, and for the others the line comes again, once', len(n[0]) == 1 and n[0][0][0] in g and len(n[1]) == 1, n)
A.ride(BOARD, 1); A.news(); A.leave(); lane(B, 0) if False else None; B.ride(BOARD + 1); B.news(); B.drive(-200, Y, 0); past(B, -200, 200, 0, 4); n = B.news(); ok('another rider takes the rest', len(n[0]) == 2 and not n[1], n); g = C.put(0, Y, 0, dict(Id=0x9000, Code=MATE)); past(B, 200, -200, 0, 4); past(B, -200, 200, 0, 4); past(B, 200, -200, 0, 4); n = B.news()
x = C.put(0, Y, 20, th()); past(B, -200, 200, 0, 4); m = B.news(); ok('a full stack: the Monomate stays, said once, other things come on', n == ([], [g]) and m == ([(x, B.lid)], []), (n, m))
C.press(struct.pack('<I', own) + bytes(28)); ok('what A put down far off, for C', C.news()[0][-1:] == [(own, C.lid)]); time.sleep(4); [p.leave() for p in (B, C)]; S.stop(); lying = 1; now = WHOLE(); ok('counted: nothing lost, nothing twice', now + lying == before, (before, now, lying))
# the bike
[edit(p, lambda c: c.update(Map=CITY['id'], LastFieldMap=CITY['id'], X=0, Y=0, Z=0)) for p in ALL]; S = Server(); [p.login() for p in ALL]; go(AIR) if False else None
for p in (B, C): q = packet(0x10, 0x0A, 0x70); q[0x2C:0x30] = struct.pack('<I', p.gid); A.s.sendall(q); i = p.until('100A'); q = packet(0x10, 0x0C, 0x80); q[0x2C:0x3C] = i[0x2C:0x3C]; q[0x3C] = 1; q[0x40:0x80] = i[0x3C:0x7C]; p.s.sendall(q); A.until('1005'); A.quiet(); p.quiet()
go(BIKE); B.ride(BOARD); B.news(); g = C.put(0, Y, 0, th()); lane(B, 0); past(B, -200, 200, 0, 8); ok('on the bike: it stays', B.news() == ([], [])); [p.leave() for p in ALL]; S.stop(1)
log = open(LOG, encoding='utf-8', errors='replace').read(); ok('no fault in the log', not [l for l in log.splitlines() if 'xception' in l or ' ERR' in l]); print('FAILED: %d' % bad if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
