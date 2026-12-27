"""Line shield units played by two players in a mission (added 2026-12-26). run.sh starts it. usage: unitsbot.py <account> <host> <rows file> on | off | two | show
on: blows, shots and technics with and without, the one who is hit, PP taken and given back, health given back, what the games are told, putting on and taking off, shields without the place, the next login.
off: built with units_count 0, nothing of it. two: with 2, one unit whose beta numbers are others. show: real damage of a level 20, 70 and 150 with and without."""
import os, sys
MODE = sys.argv.pop(); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testunused/unusedbot.py'; s_ = open(HERE_, encoding='utf-8').read(); sys.argv.append('off')
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index("if MODE in ('fight'")].replace('MODE = sys.argv.pop(); ', 'sys.argv.pop(); ', 1), 'unusedbot', 'exec'))
SHEET = json.load(open(HERE + '/../sheets/line_units.json', encoding='utf-8')); UNIT = {r['name']: r for r in SHEET['rows']}; PPT = SHEET['pp_table']; HEAL = next(r['levels'] for r in sheet('ailments') if r['id'] == 'recovery')
BYTE = dict(tech_area=1, tech_speed=2, tech_pp=9, blow_reach=3, shot_range=5, shot_speed=6, skill_pp=10, bullet_pp=11, glow=8); FULLSET, NOBODY, HARD, OTHERS = '02011c01', '02011c02', '02010600', '02011900'      # all four places; no extra; no body, rank 3; not a Hunter's
GEAR = {'saber': '01090000', 'gun': '01140000', 'staff': '01190100', 'full': FULLSET, 'noextra': NOBODY, 'hard': HARD, 'others': OTHERS}
def give(names, first=0x7000):
    out = [(first + i, int(c, 16), 1, k) for i, (k, c) in enumerate(GEAR.items())] + [(first + 0x20 + i, int(UNIT[n]['code'], 16), 1, n) for i, n in enumerate(names)]
    return out + [(first + 0x60, 0x03010200, 20, 'Trimate'), (first + 0x61, 0x03032000, 60, 'Killing Chocolat')]
WANT = ['Orpa / Force', 'Te / TECH PP Save', 'Te / TECH Charge', 'Har / Quick', 'Lumira / Spread', 'Orpa / Power Charge', 'Vijerina / Power', 'Vijerina / Hit', 'Cati / Skill PP Save', 'Giga/Bullet PP Save', 'Orpa / Concentrate', 'Orpad / Guard', 'Tero / Wall', 'Vijeri / Rainbow',
        'Me / HP Restore', 'Lumira / HP Restore', 'Hize / PP Generate', 'Hizeri / Stamina', 'Hegel Buster', 'Electro Heart', 'Tero / All Save']


def start(n, level=70, lead=None): P = make(n, give(WANT, 0x7000 + n * 0x100), ['Foie', 'Rising Strike', 'Burning Hit'] if n == 1 or lead else [], level=level); P.ids = {nm: i for i, _, _, nm in give(WANT, 0x7000 + n * 0x100)}; return P


def mission(L):
    invite_all(L[0], L[1:]); [to_counter(P, M['counter']) for P in L]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); L[0].send(q)
    if L[0].until('0C02')[0][0x2C]: fail('the mission could not start')
    [P.until('1015') for P in L[1:]]; warp(L[0], QUEST, 0xFFFF, 0xFFFF, 0xFFFF); L[0].loaded(mission=True)
    for P in L[1:]: P.until('0236'); P.loaded(mission=True, member=True)
    time.sleep(.5)
    for P in L: P.id = P.lid(); P.drain(.3)


PLACES = {}
def place(P, what):
    if P not in PLACES: time.sleep(3.6); PLACES[P] = {x['Id']: k for k, x in enumerate(P.account()['Items'])}
    return PLACES[P][P.ids[what]]


def wear(P, what, on=True):
    """Puts it on or takes it off; the bytes the player's own game is told"""
    i = P.ids[what]; item_action(P, place(P, what), 1 if on else 2, i, 0, 0 if what in ('saber', 'gun', 'staff') else 1); p, _ = P.until('0105')
    while not (U(p, 0x38) == i and p[0x35] == (1 if on else 2)): p, _ = P.until('0105')
    P.drain(.05); P.off = p[0x37]; return bytes(p[0x3C:0x48])


def ground(P, what):
    """The detail block of a unit laid on the ground, as the other player's game gets it"""
    row = bytes.fromhex(UNIT[what]['row']); want = row[:4] + row[5:3:-1] + row[7:5:-1] + row[8:]
    C.drain(.1); q = packet(1, 5, 92); q[0x2C:0x30] = struct.pack('<I', P.gid); q[0x34], q[0x35] = place(P, what), 5; q[0x38:0x40] = struct.pack('<II', P.ids[what], 1); P.send(q); end = time.time() + 1.5
    while time.time() < end:
        try: p = C.rd(max(.01, end - time.time()))
        except (socket.timeout, TimeoutError): break
        if bytes.fromhex(UNIT[what]['code'])[:3] in bytes(p): return want in bytes(p), cmd(p)
    return None


def others_see(P, what):
    """The last answer about this item in the other player's game: (units that come off, code, bytes)"""
    got = None; end = time.time() + .5
    while time.time() < end:
        try: p = P.rd(max(.01, end - time.time()))
        except (socket.timeout, TimeoutError): break
        if cmd(p) == '0105' and U(p, 0x38) == what and p[0x35] == 1: got = (p[0x37], bytes(p[0x3C:0x40]).hex(), bytes(p[0x40:0x4C]))
    return got


def worn(P):
    """Armour as the saved account has it, once two readings a second apart agree (a busy disk is late)"""
    time.sleep(3.6); now = lambda: {x['Name'] for x in P.account()['Items'] if x['Equipped'] and x['Type'] in (2, 8)}; last = now()
    for _ in range(8):
        time.sleep(1); new = now()
        if new == last: break
        last = new
    return last
def told(slots, *names):
    b = [slots, 10, 0, 10, 0, 10, 0, 0, 0, 0, 0, 0]
    for n in names:
        for k, at in BYTE.items(): b[at] = UNIT[n]['gives'].get(k, b[at]) if k in UNIT[n]['gives'] else b[at]
    return bytes(b)


def plain(P, foe, weapon, n=60):
    """The damage of a blow that is neither missed nor critical"""
    seen = {}
    for _ in range(n):
        d, st, word, left = blow(P, FOE[foe], P.id, weapon)
        if d and not st & 0x400000: seen[d] = seen.get(d, 0) + 1
        if len(seen) and max(seen.values()) >= 6: break
    [o.drain(.01) for o in ALL if o is not P]; return max(seen, key=seen.get) if seen else 0


def struck(P, foe, number, n=60): v = [x for x in (blow(P, P.id, FOE[foe], number) for _ in range(n)) if x[0] and not x[1] & 0x400000]; use(P, 'Trimate'); return max(x[0] for x in v) if v else 0
def use(P, what): item_action(P, place(P, what), 8, P.ids[what], 0x3C); P.drain(.05); q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', P.id, P.id, P.ids[what]); P.send(q); p, _ = P.until('0E07'); return U(p, 0x6C)
def nobodys(P, who, secs): return [x for x in note(P, who, secs) if x[1] == 'nobody']
def spend(P, what, kind, step):
    """One attack as the game starts it: the PP it took"""
    P.drain(.05); q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', P.gid); q[0x34] = kind; q[0x38:0x3C] = struct.pack('<I', step); left = None; before = P.pp.get(what); P.send(q); end = time.time() + 1.2
    while time.time() < end and left is None:
        try: p = P.rd(max(.01, end - time.time()))
        except (socket.timeout, TimeoutError): break
        if cmd(p) == '0105' and p[0x35] == 0xA and U(p, 0x38) == P.ids[what]: left = U(p, 0x3C)
    P.pp[what] = left; return None if left is None or before is None else before - left


if MODE == 'show':
    for level in (20, 70, 150):
        A = start(1, level); ALL = [A]; mission(ALL); foe = min(FOE, key=lambda e: 0 if e == 'polty' else 1) if level == 20 else 'koltova'; out = []; PLACES.clear(); wear(A, 'full')
        for what, sets in (('saber', ('Orpa / Power Charge', 'Vijerina / Power')), ('gun', ('Orpa / Power Charge', 'Vijerina / Power')), ('staff', ('Te / TECH Charge', 'Orpa / Force'))):
            wear(A, what); a = plain(A, foe, A.ids[what]); row = [what, a]
            for n in sets: wear(A, n); row.append((n, plain(A, foe, A.ids[what]))); wear(A, n, False)
            out.append(row)
        print('level', level, 'on a', foe, 'of the mission:', out); A.g.close(); time.sleep(4)
    sys.exit()
A, C = start(1), start(2); ALL = [A, C]
if MODE == 'on': wear(C, 'full'); wear(C, 'Me / HP Restore'); time.sleep(20); PLACES.clear()      # put on where they stood before: the mission's own clock goes on with it
mission(ALL); A.pp = {}; index = [a['Name'] for a in A.account()['Arts']]
if MODE in ('off', 'two'):
    wear(A, 'saber'); wear(A, 'full'); a = plain(A, 'koltova', A.ids['saber']); b = wear(A, 'Orpa / Power Charge'); c = plain(A, 'koltova', A.ids['saber'])
    if MODE == 'off': g = ground(A, 'Tero / All Save'); ok('   and nothing said about its numbers, as before', g and not g[0], g); ok('switched off: the same damage, the same bytes as before', a == c and b == bytes(12), (a, c, b.hex()))
    else: d = wear(A, 'Tero / All Save'); e = plain(A, 'koltova', A.ids['saber']); ok('the beta\'s numbers: Orpa / Power Charge takes place 4 of the PP table, Tero / All Save 200 ATP', b[10] == b[11] == 4 and c - a in (29, 30, 31) and a - e in (39, 40, 41, a), (a, c, e, b.hex()))
else:
    for _ in range(45): blow(C, C.id, FOE['delsaban'], 0)
    r = nobodys(C, C.id, 11); ok('put on before the mission, it goes on there', len(r) >= 2, [x[3:5] for x in r]); [o.drain(.02) for o in ALL]
    slots = int(DETAIL[FULLSET]['detail'][0x24:0x26], 16) >> 4; b = wear(A, 'full'); ok('a shield alone: the usual bytes', b == told(slots), b.hex()); bad = []; near = lambda new, old, more: abs(new - old - more * .2) <= 1.01
    for what, unit, stat, foe in (('saber', 'Vijerina / Power', 'atp', 'koltova'), ('gun', 'Vijerina / Power', 'atp', 'polty'), ('staff', 'Orpa / Force', 'tp', 'koltova')):
        wear(A, what); a = plain(A, foe, A.ids[what]); b = wear(A, unit); c = plain(A, foe, A.ids[what]); wear(A, unit, False); d = plain(A, foe, A.ids[what]); m = UNIT[unit]['gives'][stat]
        ok('%s with %s (+%d): %d, without %d, off again %d' % (what, unit, m, c, a, d), d == a and near(c, a, m) and b == told(slots, unit), b.hex())
    wear(A, 'saber'); a = plain(A, 'koltova', A.ids['saber']); wear(A, 'Orpa / Force'); ok('TP does nothing for a Saber', plain(A, 'koltova', A.ids['saber']) == a); b = wear(A, 'Vijerina / Power'); b = wear(A, 'Orpad / Guard'); b = wear(A, 'Hizeri / Stamina')
    ok('four units stay beside each other; the bytes are all four\'s', worn(A) == {'full', 'Orpa / Force', 'Vijerina / Power', 'Orpad / Guard', 'Hizeri / Stamina'} and b == told(slots, 'Orpa / Force', 'Vijerina / Power', 'Orpad / Guard', 'Hizeri / Stamina'), (worn(A), b.hex()))
    c = plain(A, 'koltova', A.ids['saber']); ok('   and count once', near(c, a, 280), (a, c)); wear(A, 'Orpa / Power Charge'); ok('another in its place takes only that one off', worn(A) == {'full', 'Orpa / Force', 'Orpa / Power Charge', 'Orpad / Guard', 'Hizeri / Stamina'} and near(plain(A, 'koltova', A.ids['saber']), a, 150))
    # the one who is hit: a creature's blow, by DFP
    wear(A, 'Orpad / Guard', False); x = struck(A, 'delsaban', 0); wear(A, 'Orpad / Guard'); y = struck(A, 'delsaban', 0); ok('hit by a Delsaban: %d, with Orpad / Guard (+100 DFP) %d' % (x, y), 0 < x - y <= 21 or y == 0 < x, (x, y))
    # shields
    C.drain(.1); b = wear(A, 'hard'); off = others_see(C, A.ids['hard']); ok('   the player\'s game and the other\'s are told which come off: all four', A.off & 0x1E == 0x1E and off and off[0] & 0x1E == 0x1E, (A.off, off)); ok('a shield without a place for the body, of rank 3: only Hizeri\'s, Orpa\'s and Orpad\'s units of rank 4 go, all of them', worn(A) == {'hard'} and b == told(int(DETAIL[HARD]['detail'][0x24:0x26], 16) >> 4), (worn(A), b.hex())); own = 20 if next(r['value'] for r in sheet('damage_rules') if r['id'] == 'shields_count') else 0; bare = plain(A, 'koltova', A.ids['saber']); ok('   and nothing of them stays, nor of the first shield\'s own %d ATP' % own, near(bare, a, -own) and (bare < a) == (own > 0), (bare, a))
    b = wear(A, 'Giga/Bullet PP Save'); ok('   a rank 2 unit goes in', b[11] == 5 and worn(A) == {'hard', 'Giga/Bullet PP Save'}, b.hex()); m = UNIT['Giga/Bullet PP Save']['gives']['atp']; d = plain(A, 'koltova', A.ids['saber']); ok('   and lowers ATP by %d' % -m, d < bare, (bare, d)); wear(A, 'hard', False); ok('shield off: its units too', worn(A) == set(), worn(A)); ok('   damage as without', plain(A, 'koltova', A.ids['saber']) == bare)
    wear(A, 'others'); wear(A, 'Vijerina / Power'); ok('a shield a Hunter can\'t wear: its unit gives nothing', plain(A, 'koltova', A.ids['saber']) == bare); C.drain(.1); wear(A, 'full'); off = others_see(C, A.ids['full']); ok('   nothing comes off where all have a place', A.off & 0x1E == 0 and off and off[0] & 0x1E == 0, (A.off, off)); ok('   back in a right one it does', near(plain(A, 'koltova', A.ids['saber']), a, 280)); wear(A, 'Vijerina / Power', False)
    # PP
    def link(what, art): item_action(A, place(A, what), 3, A.ids[what], index.index(art), 0); A.drain(.3)
    for what, art, kind, step, sets in (('staff', 'Foie', 2, 0x11, (('Te / TECH PP Save', 'tech_pp'), ('Te / TECH Charge', 'tech_pp'))), ('saber', 'Rising Strike', 3, 0x20, (('Cati / Skill PP Save', 'skill_pp'), ('Orpa / Power Charge', 'skill_pp'))), ('gun', 'Burning Hit', 2, 0x11, (('Giga/Bullet PP Save', 'bullet_pp'),))):
        wear(A, what); link(what, art)
        q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 2 if what == 'gun' else 0; A.send(q); A.drain(.2)      # the gun drawn
        def cost():
            got = {}
            for _ in range(3):
                v = spend(A, what, kind, step)
                if v and v > 0: got[v] = got.get(v, 0) + 1
            return max(got, key=got.get) if got else None
        a = cost()
        for n, k in sets: wear(A, n); c = cost(); f = PPT[UNIT[n]['gives'][k]]; wear(A, n, False); ok('%s with %s: %s PP, without %s (x %s)' % (art, n, c, a, f), a and c == int(a * f + 1e-7) or a and c == int(a * f), (a, c))
    def fill(secs):
        """What comes back in a tick of 5 seconds"""
        got = []; end = time.time() + secs; last = A.pp['saber']
        while time.time() < end:
            try: p = A.rd(max(.01, end - time.time()))
            except (socket.timeout, TimeoutError): break
            if cmd(p) == '0105' and p[0x35] == 0xA and U(p, 0x38) == A.ids['saber']: got.append(U(p, 0x3C) - last); last = A.pp['saber'] = U(p, 0x3C)
        return got
    wear(A, 'saber'); q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', A.gid); A.send(q); [spend(A, 'saber', 3, 0x20) for _ in range(6)]; g = fill(11); wear(A, 'Hize / PP Generate'); h = fill(11); m = UNIT['Hize / PP Generate']['gives']['pp_back']; ok('PP come back: %s, with Hize / PP Generate %s' % (g, h), g and h and max(h) == max(g) + m, (g, h)); wear(A, 'Hize / PP Generate', False)
    # health
    full = use(A, 'Trimate')
    for n in ('Me / HP Restore', 'Lumira / HP Restore'):
        step = UNIT[n]['gives']['hp_step']; secs, every, share = HEAL[step - 1][:3]; wear(A, n); use(A, 'Trimate'); hp = use(A, 'Killing Chocolat'); [o.drain(.02) for o in ALL]; r = nobodys(A, A.id, every * 3 + .6); s = nobodys(C, A.id, .4); want = max(1, int(full * share * .01))
        ok('%s: %d of %d every %d seconds, the other player sees it' % (n, want, full, every), len(r) == 3 and {x[4] for x in r} == {want} and r[-1][3] == hp + want * 3 and r[0][7] == 0x80000 and r[0][5] == 0x1400 and [x[3:5] for x in s] == [x[3:5] for x in r], ([x[3:5] for x in r], len(s)))
    use(A, 'Trimate'); ok('   at full health nothing is told', not nobodys(A, A.id, 5)); use(A, 'Killing Chocolat'); wear(A, n, False); ok('   taken off: nothing more', not nobodys(A, A.id, 9))
    b = wear(A, 'Hegel Buster'); ok('a SUV unit: its STA, but the game is not told it could be called', b == told(slots, 'Hegel Buster'), b.hex()); C.drain(.1); b = wear(A, 'Electro Heart'); off = others_see(C, A.ids['Electro Heart']); ok('Electro Heart: its glow is told, to the other player too', b[8] == 4 and off and off[2][8] == 4, (b.hex(), off))
    wear(A, n); left = 1
    for _ in range(600):
        d, st, word, left = blow(A, A.id, FOE['delsaban'], 0)
        if left == 0: break
    [o.drain(.02) for o in ALL]; ok('   nothing for the fallen', left == 0 and not nobodys(A, A.id, 9), left); use(A, 'Trimate')
    wear(A, 'Electro Heart'); wear(A, 'Vijerina / Power'); g = ground(A, 'Tero / All Save'); ok('a unit on the ground: its own numbers go with it, for the window that shows them', g and g[0], g); A.g.close(); time.sleep(3.5); login(A, False); ok('at the next login they are still on', worn(A) == {'full', 'Vijerina / Power', 'Electro Heart'}, worn(A)); b = wear(A, 'full'); ok('   and the games are told again', b == told(slots, 'Vijerina / Power', 'Electro Heart'), b.hex())
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
