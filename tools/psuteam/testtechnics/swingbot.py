"""How many creatures a mag's swing strikes (added 2026-12-27, server/Data/SwingAreas.cs, server/Servers/LobbySwings.cs). run.sh with BOT=swingbot. usage: swingbot.py <account> <host> <rows file> on | off
The player's own hits (0E00 with both places, as the game sends them) say where each creature stands; then the mag swings (0102) and the answers (0E07) say whom she struck. KIND: none, form 8: Hanzo with Spinning Break; gun, form 10: Railgun with
Frozen Hit; rod, form 12: Foie and Rafoie. off: with damage_rules partner_swing_area 0: one creature a swing, wherever she looks."""
import math, os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; SORT = os.environ.get('KIND', ''); q_ = open(TOP_ + '/tools/psuteam/testtechnics/partnerartbot.py', encoding='utf-8').read()
q_ = q_.replace("{'gun': (10,", "{'rod': (12, 46, '500,500,2500,0,45'), 'gun': (10,"); exec(compile(q_[:q_.index('KIT = [')], 'partnerartbot', 'exec'))
IDS = sorted(set(FOE.values())); ME = A.lid if hasattr(A, 'lid') else 0; print('   creatures', {k: hex(v) for k, v in FOE.items()}, 'kind', SORT or 'blade')
HEAD, SIZE = 0x38, 0x50
def report(attacker, target, word, frm, to, face=0):
    """A hit as the game reports it: +1C where it came from, +2C whom it struck, each {1, 1, facing, x, y, z}"""
    q = bytearray(HEAD + SIZE); struct.pack_into('<I', q, 0, len(q)); q[4], q[5], q[6] = 0x0E, 0, 2; struct.pack_into('<I', q, 0x2C, 1); struct.pack_into('<4I', q, HEAD + 0xC, attacker, target, word, 0)
    for at, w in ((0x1C, frm), (0x2C, to)): struct.pack_into('<BBH3f', q, HEAD + at, 1, 1, face, *w)
    A.send(q)
def stand(places):
    """places: {creature: (dx, dz) from the mag}: each is struck there by the player's bare hand"""
    for f, (dx, dz) in places.items(): report(0, f, 0xFFFFFFFF, (X, Y, Z), (X + dx, Y, Z + dz))
    take(A, .15); take(C, .01)
def swing(kind=2, step=0x11, face=0):
    q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', NPC_ + 1); q[0x34] = kind; q[0x36:0x38] = struct.pack('<H', face); q[0x38] = step; q[0x3C:0x48] = struct.pack('<3f', X, Y, Z); A.send(q)
    return [W4(p, 0x30 + i * RS + 0x18) for p in take(A, .4) if cmd(p) == '0E07' for i in range(W4(p, 0x2C)) if W4(p, 0x30 + i * RS + 0x14) == HER]
a, b, c, d, e, f = (IDS * 6)[:6]
def case(what, places, want, count=None, wait=0, **k):
    """want: the creatures that may be struck, count: how many of them; off: one of any"""
    stand(places); time.sleep(wait); got = swing(**k); ok('%s: %d struck' % (what, len(got)), (len(got) == (len(want) if count is None else count) and set(got) <= set(want) and len(set(got)) == len(got)) if ON else len(got) == 1, (list(map(hex, got)), list(map(hex, want))))
AHEAD = {a: (0, 20), b: (12, 18), c: (-12, 18), d: (0, -20), e: (0, 34)}
if SORT == '':
    case('Hanzo, plain: 3 of those in front', AHEAD, [a, b, c]); case('turned round, the one behind', AHEAD, [d], face=0x8000)
    case('part 1 of Spinning Break: 25 degrees to each side, 2', AHEAD, [a, b, c, e], 2, kind=3, step=0x21); case('part 3: 60 degrees, 3', AHEAD, [a, b, c, e], 3, kind=3, step=0x41)
    case('seen three seconds ago: only the one she looks at', AHEAD, [a], wait=3); case('far apart: one', {a: (0, 20), b: (90, 0), c: (-90, 0), d: (0, -90), e: (0, 90)}, [a])
    # a creature that shoots: it stands where its hit came from, not where the player it struck stands
    time.sleep(2.3); report(b, 0, 4, (X + 120, Y, Z), (X, Y, Z + 15)); take(A, .1); case('a creature that struck the player from 120 away is not beside him', {a: (0, 20)}, [a])
if SORT == 'gun':
    tier = next(r for r in sheet('photon_arts') if r['name'] == 'Frozen Hit')['tiers'][2]; n = int(tier['head'][10:12], 16); print('   Frozen Hit 25 strikes', n)
    LINE = {a: (0, 30), b: (3, 60), c: (-4, 90), d: (0, -20), e: (60, 30)}; case('Railgun: those in the line', LINE, [a, b, c], min(n, 3)); gun = next((W4(p, 0x38) for p in CAME[0] if cmd(p) == '0105' and W4(p, 0x2C) == NPC_ + 1), 0)
    report(HER, a, gun, (X, Y, Z), (X, Y, Z + 30)); g = [x for p in take(A, .5) if cmd(p) == '0E07' for x in [W4(p, 0x48)]]; ok('a shot of hers that the game reports itself counts (weapon %X)' % gun, g == [a], g)
    stand(LINE); g = swing(); ok('and from then on the server makes none of its own: %d' % len(g), len(g) == (0 if ON else 1), g)
if SORT == 'rod':
    NEAR = {a: (0, 100), b: (15, 110), c: (-20, 95), d: (0, -20), e: (70, 100)}; case('Foie: the one she looks at', NEAR, [a]); case('Rafoie bursts at the one she looks at: 3', NEAR, [a, b, c], kind=3)
def minute(what, places, kind=2, step=0x11, n=14):
    """What such swings do together, a minute: partners swing 39 times a minute in a fight (1.55 seconds apart, half of 189 real swings of 2026-12-25)"""
    total = hits = 0
    for _ in range(n):
        stand(places); q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', NPC_ + 1); q[0x34] = kind; q[0x38] = step; q[0x3C:0x48] = struct.pack('<3f', X, Y, Z); A.send(q)
        g = [W4(p, 0x30 + i * RS + 4) for p in take(A, .4) if cmd(p) == '0E07' for i in range(W4(p, 0x2C)) if W4(p, 0x30 + i * RS + 0x14) == HER]; total += sum(g); hits += len(g)
    print('   a minute, %s: %.2f creatures a swing, %d damage a swing, %d a minute' % (what, hits / n, total / n, total / n * 39))
if SORT == '':
    minute('Hanzo', AHEAD); minute('Spinning Break 25, part 3', AHEAD, 3, 0x41); bag = next(p for p in CAME[0] if cmd(p) == '0A04')
    def take_up(code):
        i, d_ = next((i, W4(bag, 0xC0 + i * 0x24 + 4)) for i in range(bag[0x2C]) if bag[0xC0 + i * 0x24 + 8:][:4].hex() == code)
        q = packet(1, 5, 0x4C); q[0x2C:0x30] = struct.pack('<I', NPC_ + 1); q[0x34], q[0x35], q[0x37] = i, 1, 1; q[0x38:0x3C] = struct.pack('<I', d_); A.send(q); take(A, .6)
    take_up('01060500'); minute('Dual Durandal', AHEAD); take_up('01010600')
if SORT == 'rod': minute('Rafoie 25', NEAR, 3)
if SORT == 'gun' and not ON: minute('Railgun', LINE)
if SORT == '':
    # she falls to a creature's blows; 20 seconds later her owner's game asks for her to get up (0110 kind 4)
    def ask(kind=4): q = packet(1, 0x10, 0x3C); struct.pack_into('<II', q, 0x2C, NPC_ + 1, HER); q[0x34] = kind; take(A, .01); take(C, .01); A.send(q); return [[W4(p, 0x38) for p in L if cmd(p) == '0E09'] for L in (take(A, .4), take(C, .3))]
    r = ask(); ok('up and well, an ask is told so, to her owner only: %s' % r, (len(r[0]) == 1 and r[0][0] > 0 and r[1] == []) if ON else r == [[], []]); down = False
    for _ in range(4000):
        report(b, HER, 4, (X, Y, Z + 5), (X, Y, Z)); got = [W4(p, 0x30 + i * RS + 0x3C) for p in take(A, .03) if cmd(p) == '0E07' for i in range(W4(p, 0x2C)) if W4(p, 0x30 + i * RS + 0x18) == HER]
        if 0 in got: down = True; break
    ok('she is down', down); stand(AHEAD); ok('and strikes nobody', swing() == []); r = ask(); ok('she gets up, both games hear it: %s' % r, (len(r[0]) == 1 and r[0] == r[1] and r[0][0] > 0) if ON else r == [[], []]); stand(AHEAD); g = swing(); ok('and strikes again: %d' % len(g), bool(g) == ON)
if SORT == '' and 'BOX_AT' in os.environ:
    stand({a: (6, 18)}); keep = X, Z; dx, dz = map(float, os.environ['BOX_AT'].split()); X, Z = X + dx, Z + dz - 24; time.sleep(2.3); stand({a: (6, 18)}); g = swing()
    ok('beside a box: the creature first, the box with it: %s' % list(map(hex, g)), (g[:1] == [a] and len(g) == 2 and g[1] not in IDS) if ON else g == []); X, Z = keep      # off: she lies there still
print('PASS' if checks and all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
