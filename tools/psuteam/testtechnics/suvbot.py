"""SUV weapons played by three players in a mission (added 2026-12-27, server/Servers/LobbySuv.cs). run.sh with BOT=suvbot (it sets the creatures' health). usage: suvbot.py <account> <host> <rows file> on | off
A and C are CASTs with a Hegel and a Grom Buster, G a Human with one. The gauge fills with hits dealt and taken, a call before it is full is refused, a call is seen by all, it strikes with the character's own ATP and gives its status;
every way it can end: the next step, nothing at all for a quarter of a minute, a scene, falling, a new block, two at once, a player who is gone. off: built with suv_count 0: refused, and no gauge."""
import os, sys
MODE_ = sys.argv[-1]; ON = MODE_ == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; U_ = TOP_ + '/tools/psuteam/testunits/unitsbot.py'; s_ = open(U_, encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(U_), 1)
exec(compile(s_[:s_.index('    P.drain(.05); P.off = p[0x37]')] + '    P.drain(.05); return bytes(p[0x3C:0x48])\n', 'unitsbot', 'exec')); import base64
WANT[:] = ['Hegel Buster', 'Grom Buster']; SUV = {r['name']: r for r in json.load(open(TOP_ + '/sheets/suv.json', encoding='utf-8'))['rows']}; NUM = dict(U=lambda p, o: struct.unpack_from('<H', p, o)[0])['U']
def cast(P):
    """makes them a CAST: the race in the character's block, written between two logins"""
    P.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', P.xuid + '.json'); a = json.loads(read_save(path)); c = a['Characters'][0]; b = bytearray(base64.b64decode(c['Block'])); b[0x40] = 2; c['Block'] = base64.b64encode(bytes(b)).decode(); a['SaveNumber'] += 100
    write_save(path, json.dumps(a).replace('"/Date(', '"\\/Date(').replace(')/"', ')\\/"')); time.sleep(.5); login(P, False); P.say('/colony'); P.until('021B'); P.arrive(); time.sleep(.5); P.drain(.5)
A, C, G = start(1), start(2), start(3); cast(A); cast(C); L = [A, C, G]; mission(L); foes = [FOE['bil-de-vear'], FOE['fullyen-curtz'], FOE['delnadian']]
hears = lambda ps, who, kind=0x13: [p for p in ps if cmd(p) == '0102' and U(p, 0x2C) == who.gid and p[0x34] == kind]; answers = lambda ps, kind: [p for p in ps if cmd(p) == '0111' and p[0x34] == kind]; gauges = lambda ps, P: [NUM(p, 0x3C) for p in ps if cmd(p) == '0115' and U(p, 0x2C) == P.gid]
def ask(P, kind=1): q = packet(1, 0x10, 0x3C); q[0x2C:0x34] = struct.pack('<II', P.gid, P.id); q[0x34] = kind; P.send(q); return P.drain(.25)
def act(P, kind): q = packet(1, 2, 92); q[0x2C:0x34] = struct.pack('<II', P.gid, P.id); q[0x34] = kind; P.send(q); return P.drain(.15)
def fill(P, to=10000, foe=0):
    """blows until the gauge holds that much: what it held after each"""
    seen = [P.gauge] if hasattr(P, 'gauge') else [0]; n = 0
    while seen[-1] < to and n < 3000:
        blow(P, foes[(n // 60 + foe) % 3], P.id, P.ids['saber']); n += 1; seen += gauges(P.drain(.004), P)
        if n % 60 == 0: [o.drain(.005) for o in L if o is not P]
    P.gauge = seen[-1]; return seen
for P in L: wear(P, 'saber'); wear(P, 'full')
for P, unit in ((A, 'Hegel Buster'), (C, 'Grom Buster'), (G, 'Hegel Buster')):
    [o.drain(.05) for o in L]; b = wear(P, unit); want = SUV[unit]['number'] if ON and P is not G else 0; far = [p[0x47] for o in L if o is not P for p in o.drain(.2) if cmd(p) == '0105' and U(p, 0x38) == P.ids[unit]]
    ok('%s on %s: the player\'s game is told number %d, the others the same' % (unit, 'a Human' if P is G else 'a CAST', want), b[7] == want and far == [want, want], (b.hex(), far))
r = ask(A); ok('a call with an empty gauge is refused, nobody else hears of it', len(answers(r, 0)) == 1 and not hears(r, A) and not hears(C.drain(.2), A), [cmd(p) for p in r])
r = ask(G); ok('a Human\'s call is refused', len(answers(r, 0)) == 1 and not hears(r, G), [cmd(p) for p in r])
if not ON:
    s = []
    for k in range(20): blow(A, foes[0], A.id, A.ids['saber']); s += gauges(A.drain(.01), A)
    ok('no gauge fills', not [x for x in s if x], s); r = ask(A, 6); ok('an end asked for is answered all the same', len(answers(r, 5)) == 1)
else:
    seen = fill(A, 2000); steps = {b - a for a, b in zip(seen, seen[1:])}; ok('hits dealt fill it: %d after %d hits, %s a hit' % (seen[-1], len(seen) - 1, sorted(steps)), seen[-1] >= 2000 and steps <= {25, 40, 60, 90, 150, 300}, seen[:9])
    was = A.gauge; A.drain(.02); got = []
    for k in range(40):
        d, st, w, left = blow(A, A.id, foes[k % 3], 0); x = gauges(A.drain(.01), A)
        if d: got += [(d, x[-1] - was if x else None)]; was = x[-1] if x else was
    A.gauge = was; ok('hits taken fill it more: %s' % got[:5], got and all(g in (20, 80, 280, 500, 700, 1000) for _, g in got), got)
    r = ask(A); ok('still refused at %d' % A.gauge, len(answers(r, 0)) == 1 and not hears(r, A)); fill(A); ok('it stops at 10000', A.gauge == 10000, A.gauge)
    def call(P):
        """a full gauge and the call; whether everybody heard it and the gauge is empty again"""
        [o.drain(.03) for o in L]; r = ask(P); P.gauge = 0; return len(hears(r, P)) == 1 and r and all(p[6] == 3 for p in hears(r, P)) and gauges(r, P)[-1:] == [0] and all(hears(o.drain(.2), P) for o in L if o is not P)
    ok('full: the call is seen by all three, and the gauge is empty', call(A))
    atp = NUM(bytes(A.block), 0x18) if hasattr(A, 'block') else None; hit = []
    for k in range(40):
        d, st, w, left = blow(A, foes[1], A.id, 0xFFFFFFFF)
        if d and not st & 0x400000: hit.append((d, w))
    ds = [d for d, _ in hit]; row = SUV['Hegel Buster']; ok('it strikes for %d to %d; its status (%s) is given' % (min(ds), max(ds), row['status']), len(set(ds)) > 5 and any(w & int(row['bit'], 16) for _, w in hit), hit[:6])
    ok('   and fills nothing while it is out', not [x for x in gauges(A.drain(.1), A) if x]); plain = max(d for d in [blow(A, foes[1], A.id, A.ids['saber'])[0] for _ in range(12)]); print('   a saber\'s plain blow of theirs on the same creature: %d' % plain)
    act(A, 8); d = [blow(A, foes[1], A.id, 0xFFFFFFFF)[0] for _ in range(8)]; ok('the next step ends it: a hit without a weapon is no SUV hit any more (%d)' % max(d), max(d) < min(ds), d)
    A.gauge = max([0] + gauges(A.drain(.1), A)); fill(A); ok('called again', call(A)); t = time.time(); r = []
    while time.time() - t < 20 and not answers(r, 5): r += A.drain(.5)
    ok('nothing heard since: after %.0f s the game is told that it is over' % (time.time() - t), answers(r, 5) and 13 < time.time() - t < 17); r = ask(A); ok('   and a call right after is refused, not lost', len(answers(r, 0)) == 1)
    A.gauge = 0; fill(A); ok('a third call', call(A)); r = ask(A, 6); ok('a scene begins (the game asks for the end): told at once', len(answers(r, 5)) == 1); act(A, 1)
    def again_in(P): enter(P, B[0], 0, False, P is not A); P.drain(.3); P.id = P.lid(); [o.drain(.1) for o in L if o is not P]
    late = next(o for o in L if o is not A and o is not C); came = []; rd = late.rd; late.rd = lambda *x: (came.append(rd(*x)), came[-1])[1]; again_in(late); late.rd = rd; told = [p[0x47] for p in came if cmd(p) == '0105' and len(p) > 0x47 and struct.unpack_from('<I', p, 0x2C)[0] == A.gid and p[0x36] in (2, 8)]
    ok('someone who comes in later is told A\'s number (%s) ...' % told, 1 in told, told); A.gauge = 0; fill(A); [o.drain(.05) for o in L]; q = packet(1, 0x10, 0x3C); q[0x2C:0x34] = struct.pack('<II', A.gid, A.id); q[0x34] = 1; A.send(q); time.sleep(.3); x = late.drain(.3); ok('   ... and sees the next call', len(hears(x, A)) == 1); A.drain(.1); act(A, 1)
    C.gauge = 0; fill(C, 500); was = C.gauge
    for k in range(400):
        if blow(C, C.id, foes[k % 3], 0)[3] == 0: break
    C.drain(.1); r = ask(C, 7); ok('down: the gauge is empty (it held %d)' % was, gauges(r, C)[-1:] == [0], gauges(r, C))
    q = packet(1, 0x10, 0x3C); q[0x2C:0x34] = struct.pack('<II', C.gid, C.id); q[0x34] = 8; C.send(q); C.until('021B'); C.arrive(); to_counter(C, M['counter']); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); C.send(q); C.until('0C02'); again_in(C)      # by the lobby: since 2026-12-27 who lies lies in the next block, too
    C.gauge = 0; fill(C); A.gauge = 0; fill(A); [o.drain(.05) for o in L]
    for P in (A, C): q = packet(1, 0x10, 0x3C); q[0x2C:0x34] = struct.pack('<II', P.gid, P.id); q[0x34] = 1; P.send(q)
    time.sleep(.4); got = [(len(hears(ps, A)), len(hears(ps, C))) for ps in (o.drain(.3) for o in L)]; ok('two CASTs at once: every game sees both', got == [(1, 1)] * 3, got)
    dc = [blow(C, foes[2], C.id, 0xFFFFFFFF)[0] for _ in range(8)]; da = [blow(A, foes[2], A.id, 0xFFFFFFFF)[0] for _ in range(8)]; mid = lambda v: sorted(x for x in v if x)[sum(1 for x in v if x) // 2]; ok('   both strike with their own: Hegel %d, Grom %d' % (mid(da), mid(dc)), mid(dc) > mid(da) > min(ds) // 2, (da, dc))      # the middle one: a critical hit is half as much again (2026-12-27)
    C.g.close(); time.sleep(1.5); L.remove(C); r = A.drain(.5); act(A, 1); A.gauge = 0; ok('C is gone while it is out: A plays on', blow(A, foes[2], A.id, A.ids['saber'])[3] > 0); A.gauge = max([0] + gauges(A.drain(.1), A))
    fill(A, 600); was = A.gauge; again_in(A); x = [g for k in range(20) if blow(A, foes[k % 3], A.id, A.ids['saber'])[0] for g in gauges(A.drain(.1), A)][:1]; ok('into a block again: the gauge goes on (%d, then %s)' % (was, x), x and was < x[-1] <= was + 300)
    held = A.account()['Meseta']; shown = lambda ps: [(cmd(p), NUM(p, m.start() + 4)) for p in ps if len(p) > 0x200 for m in re.finditer(re.escape(struct.pack('<H', 70)) + b'.{18}' + re.escape(struct.pack('<I', held)), bytes(p), re.S)]
    A.say('/colony'); p, got = A.until('021B'); A.arrive(); x = shown(got + [p] + A.drain(1.5)); ok('back in the city it is empty: %s' % x, x and not any(g for _, g in x), x)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
