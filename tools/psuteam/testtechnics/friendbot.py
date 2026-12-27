"""What each game is told of the others' arts, played by three players, one arriving late, then seven in a city (added 2026-12-27, server/Servers/LobbyFriendArts.cs). run.sh with BOT=friendbot. usage: friendbot.py <account> <host> <rows file>
on | off. on: a row (0A01) before each equip, before the 0105 of a new link, and with one for a weapon already in the hand; again when the art goes up a level; none for a swing. OLD=1: the server takes the games for older ones: an art the beta
didn't have is told to nobody. off: built with friend_arts 0: rods and wands only."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'; ON = MODE == 'on'; OLD = os.environ.get('OLD') == '1'
exec(compile(s_[:s_.index("ROD, WAND = 0x7000")], 'rodbot', 'exec')); plain_rd = Player.rd; Player.seen = property(lambda P: P.__dict__.setdefault('seen_', []))
def rd(P, *a): p = plain_rd(P, *a); P.seen.append(bytes(p)); return p
rd.__defaults__ = plain_rd.__defaults__; Player.rd = rd; W4 = lambda p, a: struct.unpack_from('<I', p, a)[0]
SABER, GUN, SWORD, ROD = 0x7000, 0x7001, 0x7002, 0x7003; NAMES = ['Rising Strike', 'Burning Hit', 'Grand Crusher', 'Foie', 'Barta', 'Sabarta']; order = lambda P, n: [a['Name'] for a in P.account()['Arts']].index(n)
def told(P, of):
    """[(row's kind and place, or the 0105's action, the weapon)] about another player's hands, in the order they came; and forget them"""
    out = []
    for p in P.seen:
        if cmd(p) == '0A01' and W4(p, 0x10) == of: out.append(('row%d.%d' % (p[0x39], p[0x3C]), W4(p, 0x34)))
        elif cmd(p) == '0105' and W4(p, 0x2C) == of and p[0x35] in (1, 3): out.append(({1: 'equip', 3: 'link'}[p[0x35]], W4(p, 0x38)))
    P.seen.clear(); return [x for x in out if x[1] in (SABER, GUN, SWORD, ROD)]
def quiet(*L): [P.drain(.35) for P in L]
A = make(1, [(SABER, 0x01090000, 1, 'Saber'), (GUN, 0x01140000, 1, 'Handgun'), (SWORD, 0x01010000, 1, 'Sword'), (ROD, 0x01180000, 1, 'Rod')], NAMES, level=70); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); quiet(A, C); told(C, 0)
def act(action, item, art=None, button=0):
    if action == 3: item_action(A, slot(A, item), 3, item, order(A, art), button)
    else: item_action(A, slot(A, item), action, item)
    quiet(A, C); got = told(C, A.gid); A.seen.clear(); return got
got = act(1, SABER); ok('a saber without an art is put on: no row', got == [('equip', SABER)], got)
got = act(3, SABER, 'Rising Strike'); ok('an art linked to it: %s' % got, got == ([('row4.0', SABER), ('link', SABER)] if ON else [('link', SABER)]))
got = act(1, GUN); got = act(3, GUN, 'Burning Hit'); ok('a bullet on the left-hand gun: %s' % got, got == ([('row5.2', GUN), ('link', GUN)] if ON else [('link', GUN)]))
got = act(1, GUN); ok('the gun put on again: its row first: %s' % got, got == ([('row5.2', GUN), ('equip', GUN)] if ON else [('equip', GUN)]))
got = act(3, SWORD, 'Grand Crusher'); ok('an art on a weapon in the bag: nobody needs a row', not [x for x in got if x[0].startswith('row')], got)
got = act(1, SWORD); ok('the sword with a PSP art put on%s: %s' % (', older games' if OLD else '', got), got == ([('row4.0', SWORD), ('equip', SWORD)] if ON and not OLD else [('equip', SWORD)]))
act(3, ROD, 'Foie', 0); act(3, ROD, 'Barta', 1); got = act(1, ROD); ok('a rod with technics: %s' % got, got == ([('row6.0', ROD), ('equip', ROD)] if ON else [('equip', ROD), ('row6.0', ROD)]))
act(3, ROD, 'Sabarta', 1); told(C, A.gid); item_action(A, slot(A, ROD), 1, ROD); quiet(A, C); L_ = [bytes(p[0x2C:0x34]).hex() for p in C.seen if cmd(p) == '0A01' and W4(p, 0x10) == A.gid]; C.seen.clear(); ok('a PSP technic on the rod%s: %s' % (', older games: only Foie is told' if OLD else '', L_), len(L_) == 1 and (int(L_[0][4:6], 16) == 0) == (OLD and ON) and int(L_[0][:2], 16) > 0, L_)
act(1, SABER); act(1, GUN); D = make(3, [(0x7A00, 0x01090000, 1, 'Saber')]); quiet(D); got = told(D, A.gid); late = [x for x in got if x[0] != 'equip']
ok('one who arrives late gets the rows and the links of the saber and the gun: %s' % got, set(late) == (set([('row4.0', SABER), ('link', SABER), ('row5.2', GUN), ('link', GUN)]) if ON else set()) and all(late.index(('row' + r, w)) < late.index(('link', w)) for r, w in (('4.0', SABER), ('5.2', GUN)) if ON), late)
# a mission: the three of them, the last one well after the others; swings and a level up
quiet(A, C, D); ALL = [A, C, D]; invite_all(A, [C, D]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
[P.until('1015') for P in (C, D)]; [P.seen.clear() for P in ALL]; warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); quiet(A, C); inC = told(C, A.gid); time.sleep(4); D.until('0236'); D.loaded(mission=True, member=True); quiet(A, C, D); inD = told(D, A.gid)
rows = lambda L: [x for x in L if x[0].startswith('row')]; want = {('row4.0', SABER), ('row5.2', GUN)} if ON else set()
ok('in a mission the second player and the late third have both rows: %s | %s' % (rows(inC), rows(inD)), set(rows(inC)) == want and set(rows(inD)) == want, (inC, inD))
for P in ALL: P.id = P.lid(); P.drain(.2)
[P.seen.clear() for P in ALL]; n = 0
for k in range(90):
    if k == 25: quiet(C); swings = sum(cmd(p) == '0102' for p in C.seen); early = rows(told(C, A.gid)); D.drain(.1)
    q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 3; q[0x38:0x3C] = struct.pack('<I', 0x21); A.send(q); d, st, w, left = blow(A, list(FOE.values())[k % len(FOE)], A.id, SABER | 1 << 29); n += d > 0
quiet(A, C, D); got = rows(told(C, A.gid)), rows(told(D, A.gid)); time.sleep(3.6); a = next(x for x in A.account()['Arts'] if x['Name'] == 'Rising Strike')
ok('25 swings (%d seen by the second) and no row' % swings, swings == 25 and not early, early); ok('%d hits, Rising Strike goes up to level %d: %s' % (n, a['Level'], got), a['Level'] > 1 and all(0 < len(g) <= 2 * (a['Level'] - 1) and set(g) == {('row4.0', SABER)} if ON else not g for g in got), a)
[P.g.close() for P in ALL]; time.sleep(4)
# seven in the city, all with an art: the last one's game has five places
if ON and not OLD:
    L = [make(4 + k, [(0x6000 + k * 16, 0x01090000, 1, 'Saber')], ['Rising Strike'], level=20) for k in range(6)]
    for k, P in enumerate(L): i = 0x6000 + k * 16; item_action(P, slot(P, i), 1, i); P.drain(.3); item_action(P, slot(P, i), 3, i, order(P, 'Rising Strike'), 0); P.drain(.3)
    [P.drain(.2) for P in L]; Z = make(1, [(0x6F00, 0x01090000, 1, 'Saber')], ['Rising Strike'], level=20); Z.drain(.6); have_ = [P for P in L if any(cmd(p) == '0A01' and W4(p, 0x10) == P.gid for p in Z.seen)]; links = [P for P in L if any(cmd(p) == '0105' and W4(p, 0x2C) == P.gid and p[0x35] == 3 for p in Z.seen)]
    ok('seven in a city: the last one\'s game gets five rows and five links, the sixth is shown as before', len(have_) == 5 and have_ == links, (len(have_), len(links)))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
