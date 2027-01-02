"""Whom a rider's shot goes for (added 2026-12-30, the user: 'the projectiles go behind me while shooting and no enemys', 'we need to allow it to go bigger of a range from the player for left to right range'; dev tool, reads only).
The game's own list of who is near (82249A10), its picker or ours, the button and the shot, on the memory of a real ride (tools/rider_gun_live_test.py's); only what the physics has in the finder's ball of 150 is said here: the rider's own board, as it lay there, and creatures put round it.
usage: python -X utf8 tools/rider_gun_aim_test.py <folder> [game_patch.json of an older version, to set beside it]"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, 'rider_gun_live_test.py'), encoding='utf-8').read(); OLDFILE = sys.argv[2] if len(sys.argv) > 2 else None; exec(src[:src.index('target = lambda')])
SENSOR = B.u(PL + 0x264); ME = struct.unpack('>3f', B.rd(SENSOR + 0x28, 12)); YAW = B.u(SENSOR + 0x24); BOARD = (0x6B, 0, 0x8F8C, 0x800000, 1)      # its body as it was in the list: number, owner, group, and marks: 1 can be struck, not 8, to be locked on
OLDROWS = [(int(x['address'], 16), bytes.fromhex(x['value'].replace('0x', ''))) for x in json.load(open(OLDFILE, encoding='utf-8'))['rows'] if x['id'].startswith('rider-gun-')] if OLDFILE else None
deg = lambda v: ((v & 0xFFFF) + 0x8000 & 0xFFFF) * 360 / 65536 - 180; BOLD = 0x61004000
def ride(gun, old=False, creatures=(), board=True, heading=None, held=None):
    """a rider, the bodies round them ((degrees from ahead, how far, height over the ground, number)); the list made by the game's own code"""
    e = world(0xF, 2, gun, on=True); 
    if old:
        for a, d in OLDROWS: e.wr(a, d)
        for n, at, was in R.HOOKS:
            if not any(a == at for a, _ in OLDROWS): e.wr(at, PROGRAM[at - 0x82000000:at - 0x81FFFFFC])
    yaw = YAW if heading is None else heading; e.w(PL + 0x124, yaw); e.w(SENSOR + 0x24, yaw); e.w(PL + 0x71C, 0); e.wr(PL + 0x114, struct.pack('>3f', ME[0], ME[1] - 10, ME[2])); bodies = []
    if board: bodies.append((BOARD, (ME[0] + (.1 if board is True else board[0]), ME[1] - 14.5, ME[2] + (2.6 if board is True else board[1]))))
    for d, far, high, n in creatures: a = math.radians(yaw * 360 / 65536 + d); bodies.append(((0x100 + n, 0, 0x9000 + n, 0x20000, 0xD), (ME[0] + far * math.sin(a), ME[1] - 13.5 + high, ME[2] + far * math.cos(a))))
    bodies = [b for b in bodies if math.dist(b[1], ME) <= 156]; at = lambda E, k=3: bodies[(E.g[k] & 0xFFFFFFFF) - 1]      # the ball, and a creature's own size
    for a, f in {0x8218E918: lambda E: len(bodies) if E.g[6] == 5 else 0, 0x8218E920: lambda E: (E.g[6] & 0xFFFF) + 1, 0x8218DE40: lambda E: at(E)[0][2], 0x8218DD80: lambda E: E.w(E.g[3], E.g[4]) or 0, 0x8218DE68: lambda E: E.wr(E.g[3], struct.pack('>3f', *bodies[E.u(E.g[4]) - 1][1])) or E.g[3],
                 0x8218DD30: lambda E: at(E)[0][0], 0x8218DD58: lambda E: at(E)[0][1], 0x8218DE18: lambda E: at(E)[0][3], 0x8218DDC8: lambda E: at(E)[0][4]}.items(): dict.__setitem__(e.hook, a, f)
    if held is not None and not old: e.w(R.HELD, 0x100 + held); e.w(R.HELD + 4, 0x9000 + held)
    e.call(0x82249A10, SENSOR); return e, bodies
def shoot(e):
    """X: the message's (degrees from ahead, degrees down), None: no shot"""
    pad = e.u(PL + 0x6D4); e.w(pad + 8, 1); e.w(pad + 0xC, 1); e.w(pad + 0x1C, 1, 1); e.net.clear(); e.call(0x82240238, PL); m = next((x for x in e.net if x[4:6].hex() == '010f' and x[0x34] == 1), None)
    return None if m is None else (deg(struct.unpack('>I', m[0x38:0x3C])[0] - e.u(PL + 0x124)), deg(struct.unpack('>I', m[0x3C:0x40])[0]))
def meant(shot, bodies):
    """the number of the creature the shot goes for, 'board', 'ahead', or None"""
    for (w, _, _, g, _), p in bodies:
        d = [p[0] - ME[0], p[1] - (ME[1] + 4), p[2] - ME[2]]; y = (math.degrees(math.atan2(d[0], d[2])) - HEAD * 360 / 65536 + 180) % 360 - 180; down = -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
        if abs((y - shot[0] + 180) % 360 - 180) < 2 and abs(down - shot[1]) < 2: return 'board' if g == 0x800000 else w - 0x100
    return 'ahead' if abs(shot[0]) < 1 and abs(shot[1]) < 1 else shot
PROGRAM = open(os.path.expanduser(R.U.PROGRAM), 'rb').read(); HEAD = YAW; VERSIONS = ([('before', True)] if OLDFILE else []) + [('now', False)]
def one(gun, old, creatures, **k): e, b = ride(gun, old, creatures, **k); s = shoot(e); return 'no shot' if s is None else meant(s, b)
REACH = {}
for gun in ('handgun', 'machinegun'): e = world(0xF, 2, gun, on=True); e.call(e.u(e.u(e.gun) + 0x5C), e.gun, BOLD, 0); REACH[gun] = struct.unpack('>f', e.rd(BOLD, 4))[0]
print('the guns reach', {k: round(x, 1) for k, x in REACH.items()}, 'and the list 150')
for name, old in VERSIONS:
    print('-- %s: nobody there, the board where it lay in ten pictures of a ride' % name); far = [one('handgun', old, (), board=(math.sin(math.radians(YAW * 360 / 65536 + a)) * 3, math.cos(math.radians(YAW * 360 / 65536 + a)) * 3)) for a in range(-162, 180, 36)]; print('  ', far)
    if not old: ok('nobody to aim at: every shot straight ahead and level', far == ['ahead'] * 10, far)
    for gun, under in ((g, u) for g in ('handgun', 'machinegun') for u in ((False, True) if old else (True,))):
        print('-- %s, %s: who is aimed at, one creature at a time (x), by degrees to the side and distance; the board under the rider%s' % (name, gun, '' if under else ' not seen, as in the other half of the pictures')); print('        ' + ''.join('%6d' % a for a in (0, 30, 60, 75, 90, 105, 120, 134, 150, 180)))
        for d in (12, 30, 60, 100, 140):
            row = []
            for a in (0, 30, 60, 75, 90, 105, 120, 134, 150, 180): r = [one(gun, old, [(s * a, d, 1, 1)], board=under) for s in ((1, -1) if a in (60, 75, 90, 134) else (1,))]; row.append('x' if all(x == 1 for x in r) else '.' if all(x == 'ahead' for x in r) else 'down' if 'board' in r else '?')
            print('  %4d  ' % d + ''.join('%6s' % x for x in row))
            if not old: ok('   %s, %d away: caught up to %d degrees, if the gun reaches' % (gun, d, V['angle']), row == ['x' if a <= V['angle'] and math.hypot(d, 12.5) <= REACH[gun] else '.' for a in (0, 30, 60, 75, 90, 105, 120, 134, 150, 180)], row)
ok('one 90 ahead goes before one 40 at the side', one('handgun', False, [(5, 90, 1, 1), (90, 40, 1, 2)]) == 1); ok('but one 20 at the side before 90 ahead', one('handgun', False, [(5, 90, 1, 1), (90, 20, 1, 2)]) == 2)
ok('the one held stays, though another is a little nearer', one('handgun', False, [(10, 60, 1, 1), (-10, 50, 1, 2)], held=1) == 1 and one('handgun', False, [(10, 60, 1, 1), (-10, 50, 1, 2)]) == 2); ok('but not for one much nearer', one('handgun', False, [(10, 90, 1, 1), (-10, 25, 1, 2)], held=1) == 2)
low = [(h, one('handgun', False, [(30, 40, h, 1)])) for h in (-60, -20, 0, 20, 60)]; ok('lower or higher than the board: caught (%s)' % ', '.join(str(h) for h, _ in low), all(x == 1 for _, x in low), low)
e, b = ride('handgun', False, [(80, 60, 1, 1)]); out = BOLD; e.call(R.code()[1]['marks'], SENSOR, out, 1, fargs=(80., 40.)); ok('the mark on the screen is on the very one the shot goes for', e.u(out + 4) == 0x101 and one('handgun', False, [(80, 60, 1, 1)]) == 1)
foot, _ = ride('handgun', False, [(80, 60, 1, 1), (50, 60, 1, 2)]); foot.w(PL + 0x394, 0xFFFFFFFF); foot.w(PL + 0x214, 1, 1); foot.call(0x82249A10, SENSOR); got = {foot.u(SENSOR + 0xF08 + 0x38 * i + 4) for i in range(foot.u(SENSOR + 0xF00))}; ok('on foot the list is Sega\'s: 50 degrees to the side is in it, 80 is not', 0x102 in got and 0x101 not in got, got)
# a machinegun's stream: where its rounds go, from the game's own turning of it (821E7368 to 821E73B4)
def stream(e):
    def halt(E): stop.append(1); raise StopIteration
    S = 0x61200000; e.w(S + 0x28, PL); e.wr(S + 0x40, bytes(12)); g = e.g; keep = list(g); g[1], g[3], g[11], g[31], g[30] = 0x7018D000, 0x7018D090, PL, S, S + 0x40; stop = []; dict.__setitem__(e.hook, 0x821E73B4, halt); e.wr(0x7018D070, bytes(12)); e.lr = 0xDEAD0000
    try: e.run(0x821E7368, 4000)
    except StopIteration: pass
    sp = 0x7018D000; e.g = keep; e.wr(BOLD, struct.pack('>3f', 0, 0, 1)); e.wr(BOLD + 0x80, bytes(e.rd(sp + 0x90, 0x40))); e.call(0x82607570, BOLD + 0x20, BOLD + 0x80, BOLD); return struct.unpack('>3f', e.rd(BOLD + 0x20, 12)) if stop else None
off = []
for a, d in ((0, 60), (60, 60), (90, 40), (-90, 40), (90, 90), (-120, 50), (120, 20)):
    e, b = ride('machinegun', False, [(a, d, 1, 1)]); shoot(e); v = stream(e); p = b[-1][1]; want = (p[0] - ME[0], p[1] - (ME[1] + 4), p[2] - ME[2]); n = math.hypot(*want); cos = sum(x * y for x, y in zip(v, want)) / n / math.hypot(*v); off.append((a, d, round(math.degrees(math.acos(max(-1, min(1, cos)))), 2)))
ok('the machinegun\'s rounds go at the target at the side, and down to it (degrees off: %s)' % ', '.join('%d/%d: %s' % x for x in off), all(x[2] < 1 for x in off), off)
# the handgun's bullet beside the board: made by the game on the player's own Viper
e, b = ride('handgun', False, [(90, 60, 1, 1)]); made = []; dict.__setitem__(e.hook, 0x8219CE10, lambda E: made.append(E.g[3] & 0xFFFFFFFF) or 0x61100000 + 0x400 * (len(made) - 1))
try: e.call(0x821E3650, e.gun, 2, 1, 0)
except (SystemExit, Exception): pass      # what it looks like is drawn with commands this emulator lacks; the numbers stand before
v = struct.unpack('>3f', e.rd(0x6110004C, 12)); fast = math.hypot(*v) * struct.unpack('>f', e.rd(0x82714400, 4))[0]; BOARD_SPEED = 115; print('     a handgun\'s bullet flies %.0f units a second, the board %d at most in the user\'s log' % (fast, BOARD_SPEED)); ok('the bullet is more than five times as fast as the board: it needs none of its speed', fast > 5 * BOARD_SPEED, fast)
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
