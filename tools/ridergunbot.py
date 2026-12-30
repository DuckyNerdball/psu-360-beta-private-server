"""Shooting from the airboard, on a practice server with two in a party (added 2026-12-28; server/Servers/LobbyRiderGun.cs, sheets/rider_gun.json). A Hunter with a handgun shoots from a board, a Ranger with twin handguns may not; the gun's own pace, its PP and how far a
hit may be are kept to; the other player gets the shot as the game's own message; five creatures' blows take the board's HP and nobody else's, and at 0 it goes back to its place. Dev tool, never shipped; the mission is tools/vehicle_test_mission.py's with
tools/vehicle_test_creatures.py's creatures, in a throwaway database. usage: python -X utf8 tools/ridergunbot.py <account json> <host> <mongo port> <database> [off: the server was built with on 0] [hands]
hands (added 2026-12-29, after the first ride in the real game): what is in the hands and the bag through a ride, in the order the real game's log has it: action 2 for what goes away, 0F02, the ride, off by the button, thrown off, the mission given up; then action 1 for what was put away.
Then the machinegun: its held button (0104, mark 20h), pace, PP; and an R-Mag, which is none. The class Hunter of the throwaway database must start with a Greasegun (01170200) and a Duke (011b0000) as well."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SRC_, HOST_, PORT_, DB_ = sys.argv[1:5]; NOGUN = 'off' in sys.argv[5:]; HANDS = 'hands' in sys.argv[5:]
sys.argv = [sys.argv[0], SRC_, HOST_, PORT_, DB_, 'Vehicle Test']; code = open(os.path.join(HERE, 'vehiclebot.py'), encoding='utf-8').read(); code = code[:code.index("A, B = Player(a, 'A')")]
x = "exec(bot)\n"; assert x in code; code = code.replace(x, "y = \"    block[:0x40] = name\"; assert y in bot; bot = bot.replace(y, \"    block[0x42] = int(name == 'PARTYB')\\n\" + y); exec(bot)\n"); exec(code)
V = {k: r['value'] for k, r in json.load(open(os.path.join(HERE, '..', 'sheets', 'rider_gun.json'), encoding='utf-8'))['values'].items()}
SHEET = json.load(open(os.path.join(HERE, '..', 'sheets', 'rider_gun.json'), encoding='utf-8')); V['shot_frames'] = next(g for g in SHEET['weapons'] if g['name'] == 'Handgun')['frames']
A, B = Player(a, 'A'), Player(b, 'B'); GID = {'A': a_gid, 'B': b_gid}; LA, LB = 0, 1; A.start(); B.start(); A.loaded(); B.loaded(); A.new(), B.new()
def all_new(s, wait=.5): time.sleep(wait); l, s.got = s.got, []; return l
def shoot(s, lid, yaw=0x4000, pitch=0): q = packet(1, 0xF, 0x40); struct.pack_into('<II', q, 0x2C, GID[s.name], lid); q[0x34] = 1; struct.pack_into('<II', q, 0x38, yaw, pitch); s.g.sendall(q)
def hit(s, who, target, at, word=0xFFFFFFFF, n=1):
    q = packet(0xE, 0, 0x38 + 0x50 * n); struct.pack_into('<I', q, 0x2C, n)
    for i in range(n): struct.pack_into('<III', q, 0x38 + 0x50 * i + 0xC, who, target, word); struct.pack_into('<I3f', q, 0x38 + 0x50 * i + 0x2C, 0, *at)
    s.g.sendall(q)
def results(l): return [struct.unpack_from('<5I', p, 0x30 + i * 0x68 + 4)[0:1] + struct.unpack_from('<II', p, 0x30 + i * 0x68 + 0x14) for p in l if cmd(p) == '0E07' for i in range(u32(p, 0x2C))]      # damage, from, target
shots = lambda l: [p for p in l if cmd(p) == '010F']; pps = lambda l: [u32(p, len(p) - 0x10) for p in l if cmd(p) == '0105']; health = lambda l: [(u32(p, 0x2C), u32(p, 0x38)) for p in l if cmd(p) == '1211']
X, Y, Z = spots[0]['x'], spots[0]['y'], spots[0]['z']; FOE = [0x401, 0x402]; NEAR = (X + 60, Y + 5, Z)
if HANDS:
    ID = {'A': 'PARTYA', 'B': 'PARTYB'}
    def bag(hands=None, same=None, seconds=12):
        """every item of A's as the database has it (saved in the background): id, name, how many, worn; once the hands hold these, or it is the same as that, or after so long"""
        end = time.time() + seconds; time.sleep(.6)
        while True:
            l = next(sorted((i['id'], i['name'], i.get('amount', i.get('count', 1)), i.get('equipped', 0)) for i in c['items']) for d in mg.find(DB, 'PSU') for c in d['characters'] if c['name'] == ID['A'])
            if time.time() > end or hands is not None and worn(l) == hands or same is not None and l == same: break
            time.sleep(.3)
        time.sleep(1.5); again = next(sorted((i['id'], i['name'], i.get('amount', i.get('count', 1)), i.get('equipped', 0)) for i in c['items']) for d in mg.find(DB, 'PSU') for c in d['characters'] if c['name'] == ID['A']); return again      # and it stays so
    worn = lambda l: sorted(x[1] for x in l if x[3] and x[1] != 'Goggles'); at = lambda n: next(x[0] for x in first if x[1] == n)
    def item(s, action, name): q = packet(1, 5, 0x44); struct.pack_into('<II', q, 0x2C, GID[s.name], 0); q[0x35] = action; struct.pack_into('<I', q, 0x38, at(name)); s.g.sendall(q)
    def stance(s, lid, flags): q = packet(1, 4, 0x38); struct.pack_into('<III', q, 0x2C, GID[s.name], lid, flags); s.g.sendall(q)
    def mount(s, lid, v, *away): [item(s, 2, n) for n in away]; s.ride(lid, v); s.drive(v, X + 5, Y, Z)
    flags = lambda l: [u32(p, 0x34) for p in l if cmd(p) == '0104']; first = bag(['Handgun', 'Saber']); ok('A wears a saber and a handgun, and has a machinegun and an R-Mag in the bag', worn(first) == ['Handgun', 'Saber'] and {'Greasegun', 'Duke'} <= {x[1] for x in first}, first)
    mount(A, LA, 0xEF0, 'Saber'); l = bag(['Handgun']); ok('on the board: the handgun worn, the saber away', worn(l) == ['Handgun'], l); time.sleep(1.5); all_new(A), all_new(B); shoot(A, LA); n = all_new(B); ok('and it shoots', len(shots(n)) == 1 and len(pps(n)) >= 1, [cmd(p) for p in n])
    A.ride(LA, 0xEF0, 1); item(A, 1, 'Saber'); l = bag(same=first); ok('off by the button, the saber out again: everything as it was', l == first, l)
    mount(A, LA, 0xEF2, 'Saber'); time.sleep(.5); [hit(A, FOE[0], 0xEF2, NEAR) for _ in range(100 // V['blow_hp'])]; time.sleep(.5); A.say(4, 0x34, (0x2C, 'I', LA), (0x30, 'I', 0xEF2)); time.sleep(.3); item(A, 1, 'Saber'); l = bag(same=first); ok('thrown off a broken board: everything as it was', l == first, l)
    item(A, 1, 'Handgun'); l = bag(same=first); ok('the gun asked for although it is worn: still once', l == first, l)
    all_new(B); stance(A, LA, 0x22); ok('on foot a held button is passed on as ever', flags(all_new(B)) == [0x22]); stance(A, LA, 2)
    # the machinegun
    item(A, 1, 'Greasegun'); l = bag(['Greasegun', 'Saber']); ok('the machinegun takes the handgun\'s place', worn(l) == ['Greasegun', 'Saber'], l); second = l; mount(A, LA, 0xEF3, 'Saber'); time.sleep(V['shot_lives_ms'] / 1000 + .2); all_new(A), all_new(B)
    stance(A, LA, 0x22); shoot(A, LA); hit(A, LA, FOE[0], NEAR); hit(A, LA, FOE[0], NEAR); n = all_new(A), all_new(B); ok('held on the board: B hears it, with the first of its rounds', flags(n[1]) == [0x22] and len(shots(n[1])) == 1, [cmd(p) for p in n[1]]); ok('one hit a round', len(results(n[0])) == 1, results(n[0])); cost = pps(n[0])
    for i in range(12): shoot(A, LA); time.sleep(8 / 30 + .005)
    n = all_new(A), all_new(B); ok('12 rounds at its own pace, 8 thirtieths: all go out', len(shots(n[1])) == 12, len(shots(n[1]))); p_ = [x for x in pps(n[0])]; ok('each takes its PP (%s)' % p_[:4], len(p_) >= 12 and p_[0] > p_[-1], p_)
    for i in range(30): shoot(A, LA); time.sleep(.05)
    n = len(shots(all_new(B))); ok('30 asked for in 1.5 s: %d go out' % n, 4 <= n <= 8, n)
    for i in range(60): shoot(A, LA); time.sleep(8 / 30 + .005)
    all_new(B); stance(A, LA, 2); stance(A, LA, 0x22); n = flags(all_new(B)); left = min(pps(all_new(A)) or [99]); ok('PP used up (%d left): the held button is not passed on' % left, left < 3 and n[-1:] in ([2], [0x22]) and n[:1] == [2], n)
    stance(A, LA, 2); A.ride(LA, 0xEF3, 1); item(A, 1, 'Saber'); l = bag(same=second); ok('off: as it was', l == second, l)
    # an R-Mag
    item(A, 1, 'Duke'); l = bag(['Duke', 'Saber']); ok('an R-Mag is worn in the same hand', 'Duke' in worn(l) and 'Greasegun' not in worn(l), l); A.ride(LA, 0xEF4); time.sleep(.5); all_new(B); shoot(A, LA); stance(A, LA, 0x22); n = all_new(B); ok('it is no machinegun: no shot, no held button', not shots(n) and flags(n) == [2], ([cmd(p) for p in n], flags(n))); A.ride(LA, 0xEF4, 1); item(A, 1, 'Handgun'); l = bag(same=first); ok('the handgun again: as at the start', l == first, l)
    # the mission given up while riding
    mount(A, LA, 0xEF5, 'Saber'); time.sleep(.5); q = packet(0xC, 0xE, 44); A.g.sendall(q); time.sleep(3); item(A, 1, 'Saber'); l = bag(same=first); ok('the mission given up on the board, then the palette in the city: everything as it was', l == first, l)
    print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
A.ride(LA, 0xEF0); B.ride(LB, 0xEF1); A.new(), B.new(); A.drive(0xEF0, X + 5, Y, Z); B.drive(0xEF1, X + 5, Y, Z + 40); time.sleep(V['shot_lives_ms'] / 1000 + .2); all_new(A), all_new(B)
hit(A, LA, FOE[0], NEAR); r = results(all_new(A)); ok('a hit without a shot counts for nothing', not r, r)
shoot(A, LA, 0x1234, 0x56); n = all_new(A), all_new(B)
if NOGUN: ok('with the switch off no shot goes out', not shots(n[1])); hit(A, LA, FOE[0], NEAR); ok('and no hit counts', not results(all_new(A))); print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
s_ = shots(n[1]); ok('A shoots: B gets it as A\'s, with where it is aimed', len(s_) == 1 and struct.unpack_from('<IIB', s_[0], 0x2C) == (a_gid, LA, 1) and struct.unpack_from('<II', s_[0], 0x38) == (0x1234, 0x56), [p.hex() for p in s_]); ok('and A does not get it back', not shots(n[0]))
full = pps(n[0]); ok('it costs PP, and both are told what is left', full[:1] == pps(n[1])[:1] != [] and full == sorted(full), (full, pps(n[1])))      # the server's PP recovery may tick in between: then a second, higher number
hit(A, LA, FOE[0], NEAR); r = results(all_new(A)); ok('its hit counts, once', len(r) == 1 and r[0][1:] == (LA, FOE[0]), r); hit(A, LA, FOE[0], NEAR); ok('a second one by the same bullet does not', not results(all_new(A)))
shoot(A, LA); time.sleep(.3); hit(A, LA, FOE[0], (X + 5 + V['far'] + 20, Y, Z)); ok('nor one from farther than %d units' % V['far'], not results(all_new(A)))
all_new(B); time.sleep(1); t = time.time()
for i in range(30): shoot(A, LA); time.sleep(.05)
took = time.time() - t; n = len(shots(all_new(B))); most = took / (V['shot_frames'] / 30) + 2; ok('30 shots asked for in %.1f s: %d go out, the gun\'s own pace' % (took, n), 3 <= n <= most, n)
time.sleep(V['shot_lives_ms'] / 1000); all_new(A)
even = 0
for i in range(8): shoot(A, LA); time.sleep(V['shot_frames'] / 30 + .01)
n = len(shots(all_new(B))); ok('and 8 in the game\'s own pace all go out', n == 8, n)
left = min(pps(all_new(A)) or [0]); refused = 0; n = 0
while n < 400 and left > 0:
    shoot(A, LA); time.sleep(V['shot_frames'] / 30 + .005); l = pps(all_new(A, 0)); n += 1; left = min(l) if l else left
    if n > 3 and l and len(set(last)) == 1 and l == last: break
    last = l or [None]
all_new(B)
for i in range(10): shoot(A, LA); time.sleep(V['shot_frames'] / 30 + .005)
n2 = len(shots(all_new(B))); ok('PP used up after %d more (%s left): of 10 shots only what comes back by itself pays for %d' % (n, left, n2), n2 <= 2 and left < 5, (n2, left))
shoot(B, LB); ok('twin handguns do not shoot from a board', not shots(all_new(A)))
# blows
before = results(all_new(A, .2)); hit(A, FOE[0], 0xEF0, NEAR); hit(B, FOE[0], 0xEF0, NEAR); n = all_new(A), all_new(B); ok('a creature\'s blow takes %d of the board\'s 100, both hear it; told by both games it counts once' % V['blow_hp'], health(n[0]) == health(n[1]) == [(0xEF0, 100 - V['blow_hp'])], (health(n[0]), health(n[1]))); ok('and nothing of anybody else\'s', not results(n[0]) and not results(n[1]), results(n[0]))
hit(A, 0x499, 0xEF0, NEAR); hit(A, LB, 0xEF0, NEAR); ok('no creature of that number, or a player: nothing', not health(all_new(A)))
hit(A, LA, LB, NEAR); all_new(A)
for i in range(100 // V['blow_hp'] - 1): hit(A, FOE[i % 2], 0xEF0, NEAR); time.sleep(.1)
h = health(all_new(A)); ok('ten blows break it', h[-1:] == [(0xEF0, 0)], h); hit(A, FOE[0], 0xEF0, NEAR); ok('no eleventh', not health(all_new(A)))
A.say(4, 0x34, (0x2C, 'I', LA), (0x30, 'I', 0xEF0)); n = all_new(B); ok('A\'s game says thrown off: the seat is free', '120C' in [cmd(p) for p in n], [cmd(p) for p in n]); A.ride(LA, 0xEF0); n = A.new(); ok('nobody gets on a broken one', hexes(n)[-1:] == [struct.pack('<IIBBBBHH', LA, 0xEF0, 0, 0, 1, 0, 0, 0).hex()], hexes(n))
n = all_new(B, spots[0]['returns'] + 3); l = [p for p in n if cmd(p) in ('1209', '1208')]; ok('after its time it is back in its place, whole', [cmd(p) for p in l] == ['1209', '1208'] and row(l[1][0x2C:]) == standing(0), [cmd(p) for p in n])
had = pps(all_new(A)); all_new(B); shoot(A, LA); n = all_new(B); up = had[-1:] + pps(n); ok('on foot the message goes on as ever', len(shots(n)) == 1 and up == sorted(up) and len(pps(n)) < 2, [cmd(p) for p in n])      # PP may come back meanwhile, none may be taken
hit(A, LA, FOE[1], NEAR); r = results(all_new(A)); ok('and so does a hit', len(r) == 1, r); ok('the lines hold', not A.gone and not B.gone)
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
