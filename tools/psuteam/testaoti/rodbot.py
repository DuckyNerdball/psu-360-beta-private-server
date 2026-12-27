"""A rod's four buttons and a wand's two, played by two players (added 2026-12-26). The game casts button action - 2, a rod with its second pair drawn (C2S 0104 flag 2) button action. For each: the PP
it takes, what it heals on the other player, the art that learns from it, the status it gives a creature; the other player hears stance and cast; a new block starts with the first pair. Hits name the weapon as the game does: the button in the three bits above its id (823ABA90). MODE rod of run.sh."""
import os,sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/aotibot.py', encoding='utf-8').read(); __file__ = HERE_ + '/aotibot.py'; exec(compile(s_[:s_.index("if MODE == 'mags':")], 'aotibot', 'exec'))
ROD, WAND = 0x7000, 0x7001; NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']; PP = {r['name']: r['pp_cost'] for r in sheet('photon_arts')}; BURN = {r['name']: int(r['bit'], 16) for r in sheet('player_ailments') if r['name'] in NAMES}
A = make(1, [(ROD, 0x01180000, 1, 'Rod'), (WAND, 0x01190100, 1, 'Staff')], NAMES, level=70); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]
invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
for P in ALL: P.id = P.lid(); P.drain(.3)
foe = FOE['bil-de-vear']; FOES_ = list(FOE.values()); LOG = os.path.join(DATA, 'server.log'); lines = lambda: open(LOG, encoding='utf-8', errors='replace').read().splitlines()
def stance(two): q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34:0x38] = struct.pack('<I', 2 if two else 0); A.send(q); A.drain(.1)
def cast(button):      # what the game sends for it; the PP taken
    n = len(lines()); q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 2 + button % 2; q[0x38:0x3C] = struct.pack('<I', 0x11); A.send(q); A.drain(.25); L = [l for l in lines()[n:] if ' spent ' in l and ' PP from ' in l]
    return int(L[-1].split(' spent ')[1].split()[0]) if L else 0
def hurt(P):
    for k in range(80):
        d, st, word, left = blow(P, P.id, foe, 0)
        if d: return left
    fail('nothing hurt ' + str(P))
def link(weapon, names):
    order = [a['Name'] for a in A.account()['Arts']]
    for b, n in enumerate(names): item_action(A, slot(A, weapon), 3, weapon, order.index(n), b); A.drain(.3)
exps = lambda: {a['Name']: a['Exp'] for a in A.account()['Arts'] if a['Name'] in NAMES}
def saved(f, want, wait=12):
    end = time.time() + wait; v = f()
    while v != want and time.time() < end: time.sleep(.5); v = f()
    return v
def button(b, weapon, name, heals):
    pp = cast(b); before = {}
    if name in ('Resta', 'Giresta'):
        # three times, the other player badly hurt, so that no heal is cut by full health
        amount = set(); start = len(lines())
        for _ in range(3):
            left = hurt(C)
            while left > 250: left = hurt(C)
            cast(b); d, st, word, now = blow(A, C.id, A.id, weapon | b << 29); amount.add(d); time.sleep(.15)
        heals.setdefault(name, set()).update(amount); L = []; end = time.time() + 8
        while not L and time.time() < end: time.sleep(.3); L = [l for l in lines()[start:] if 'a player on a player' in l]      # the log comes a little later
        said = L[-1].split('(a player on a player')[1].split(')')[0].strip(', ') if L else ''; return pp, said, max(amount)
    was = exps(); n = 0; before = len(lines())
    for k in range(90):      # a creature that can have it; what the others had before doesn't count
        f = FOES_[k % len(FOES_)]; cast(b); d, st, w, left = blow(A, f, A.id, weapon | b << 29); n += d > 0
        if k >= 5 and w & BURN[name]: return pp, was, w & BURN[name], n
    return pp, was, 0, n
heals = {}; bad = []; ROLL_ = {'Resta': 22, 'Giresta': 32}      # a heal rolls between the rod's 50 and 70 TP (since 2026-12-27)
for order in (NAMES, NAMES[::-1]):
    item_action(A, slot(A, ROD), 1, ROD); A.drain(.2); link(ROD, order); got = []
    for b, name in enumerate(order):
        stance(b > 1); C.drain(.05); r = button(b, ROD, name, heals)
        if name in ('Resta', 'Giresta'): got.append('%d %s: %d PP, heals %d as %s' % (b + 1, name, r[0], r[2], r[1])); r[0] == PP[name] and r[1] == name and r[2] > 0 or bad.append(got[-1])
        else:
            time.sleep(.2); now = saved(exps, None, 5); gained = sorted(k for k in now if now[k] > r[1][k] and k not in ('Resta', 'Giresta')); got.append('%d %s: %d PP, learns %s, status %x in %d hits' % (b + 1, name, r[0], gained, r[2], r[3])); r[0] == PP[name] and (gained == [name] if order is NAMES else set(gained) <= {name}) and r[2] or bad.append(got[-1])
    print('  ', ' | '.join(got))
ok('a rod\'s four buttons, in this order and the other way round: PP, heal, learning and status are those of the technic on that button', not bad, bad)
late = saved(lambda: all(exps()[n] > 0 for n in ('Resta', 'Giresta')), True); ok('   and the heals learned as well (since 2026-12-27; saved a moment later)', late, exps())
ok('   Giresta heals more than Resta, each within the rod\'s own range on every button', all(max(v) - min(v) <= ROLL_[n] for n, v in heals.items()) and max(heals['Giresta']) > max(heals['Resta']), heals)
# Resta and Giresta of one rod under way at once, the hits coming in either order: each heals its own amount
item_action(A, slot(A, ROD), 1, ROD); A.drain(.2); link(ROD, NAMES); both = []; own = {k: max(v) for k, v in heals.items()}
def low():
    left = hurt(C)
    while left > 250: left = hurt(C)
for casts in ((0, 3), (3, 0)):
    for hits in ((0, 3), (3, 0)):
        low()
        for b in casts: stance(b > 1); cast(b)
        for b in hits: both.append((NAMES[b], blow(A, C.id, A.id, ROD | b << 29)[0])); low()
ok('Resta and Giresta of one rod under way at once, in all four orders: each heals its own amount', all(own[n] - ROLL_[n] - 22 <= v <= own[n] + ROLL_[n] for n, v in both), (both, own))
link(ROD, NAMES[::-1])      # as before this
C.drain(.3); stance(True); cast(2); seen = [cmd(p) for p in C.drain(.6)]; ok('the other player hears the second pair drawn and the cast', '0104' in seen and '0102' in seen, seen)
stance(False); item_action(A, slot(A, WAND), 1, WAND); A.drain(.2); link(WAND, ['Giresta', 'Resta']); w = [cast(0), cast(1)]; stance(True); w += [cast(0), cast(1)]; stance(False); ok('a wand: its two technics as before, and nothing while the left hand\'s weapon is drawn', w == [PP['Giresta'], PP['Resta'], 0, 0], w)
item_action(A, slot(A, ROD), 1, ROD); A.drain(.2); stance(True)
A.say('/colony'); A.until('021B'); A.arrive(); A.drain(.3); r = [cast(0), cast(1)]; order = NAMES[::-1]; ok('a new place with the second pair drawn before: the game starts with the first pair, so does the server', r == [PP[order[0]], PP[order[1]]], r)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
