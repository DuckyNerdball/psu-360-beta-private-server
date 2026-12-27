"""T-Mags in the left hand (sheets/mag_types.json left_hand, added 2026-12-26), played by two players on a server with types 1. MODE left of run.sh; LEFT=0: the same T-Mag in the right hand, for its numbers.
Beside a saber and beside a wand: what is in hand, the buttons its technics go to, PP, what a heal gives (the caster's TP and the T-Mag's own, never the wand's), a hit on a creature, what the other player is
sent; a gun in its place; and everything still there at the next login."""
import os,sys
TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'
os.environ.setdefault('MAG_TYPES', '1'); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); rod_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
exec(compile(rod_[:rod_.index("ROD, WAND = 0x7000")], 'rodbot', 'exec')); LEFT = os.environ.get('LEFT', '1') == '1'
MAG, WAND, SABER, GUN = 0x7000, 0x7001, 0x7002, 0x7003; NAMES = ['Giresta', 'Resta', 'Foie']; PIT = N('01190200'); PP = {r['name']: r['pp_cost'] for r in sheet('photon_arts')}; POWER = {'Resta': 101, 'Giresta': 151}
A = make(1, [(MAG, int(PIT, 16), 1, 'Pit'), (WAND, 0x01190100, 1, 'Staff'), (SABER, 0x01090000, 1, 'Saber'), (GUN, 0x01140000, 1, 'Handgun')], NAMES, level=70); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]
b_ = rod_[rod_.index("invite_all(A, [C])"):rod_.index("def button(b, weapon")]; exec(compile(b_, 'rodbot', 'exec'))
worn = lambda: {x['Id'] for x in A.account()['Items'] if x['Equipped'] and x['Id'] in (MAG, WAND, SABER, GUN)}; wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.3)); it = lambda i: next(x for x in A.account()['Items'] if x['Id'] == i); left_pp = lambda i: it(i)['PpUsed']
def cast_from(button, drawn):      # (which weapon paid, how much)
    was = {i: left_pp(i) for i in (MAG, WAND)}; stance(drawn); n = len(lines()); cost = cast(button); L = [l for l in lines()[n:] if ' PP from ' in l]; return (L[-1].split(' PP from ')[1].split(',')[0] if L else None, cost)
word = lambda weapon, button: weapon | (button + 2 if LEFT and weapon == MAG else button) << 29      # as the game names a technic's hit: the button in the three bits above the id
sheet_ = lambda n: json.load(open(TOP_ + '/sheets/%s.json' % n, encoding='utf-8'))
class Same(int):
    """A heal's amount: it rolls between the weapon's low and high TP (server/Data/TechnicHeals.cs, since 2026-12-27), so two are the same weapon's when they are no further apart than that"""
    def __new__(cls, v, by): o = int.__new__(cls, v); o.by = by; return o
    def __eq__(a, b): return abs(int(a) - int(b)) <= a.by
    def __ne__(a, b): return not a == b
    __hash__ = int.__hash__
LOW_ = {w['code'].lower(): w['high'] - w['low'] for w in sheet_('technic_hits')['weapons']}; ROLL = {MAG: LOW_['01190200'], WAND: LOW_['01190100']}
def heal(button, drawn, weapon):
    stance(drawn); left = hurt(C)
    while left > 250: left = hurt(C)
    cast(button); return Same(blow(A, C.id, A.id, word(weapon, button))[0], ROLL[weapon] * 1.52 + 1)
order = [a['Name'] for a in A.account()['Arts']]; Y = 1 if LEFT else 0
wear(MAG); echo = []
for b, n in enumerate(('Giresta', 'Resta')): item_action(A, slot(A, MAG), 3, MAG, order.index(n), b); p, _ = A.until('0105'); echo.append(p[0x37]); A.drain(.2)
code_ = {r['name']: int(r['code'], 16) & 0xFFFFFF00 for r in sheet('photon_arts') if r['name'] in NAMES}; kept = saved(lambda: it(MAG)['Technics'], ([0, 0] if LEFT else []) + [code_['Giresta'], code_['Resta']])
ok('technics set on the window\'s two buttons stand on the T-Mag\'s own', echo == ([2, 3] if LEFT else [0, 1]) and kept == ([0, 0] if LEFT else []) + [code_['Giresta'], code_['Resta']], (echo, kept))
tp = lambda weapon: int.from_bytes(bytes.fromhex(DETAIL['%08x' % it(weapon)['Code']]['detail'])[6:8], 'little')
got = {}
got['alone'] = [cast_from(0, LEFT), cast_from(1, LEFT)]; amount = [heal(0, LEFT, MAG), heal(1, LEFT, MAG)]; ok('a T-Mag alone: Giresta and Resta, PP from the T-Mag', got['alone'] == [('Pit', PP['Giresta']), ('Pit', PP['Resta'])] and min(amount) > 0, (got, amount)); print('   HEALS', *amount)
own = amount[1] * 100 / POWER['Resta'] - tp(MAG); ok('   as much as the caster\'s TP and the T-Mag\'s own (%d) make of it' % tp(MAG), abs(amount[0] - (own + tp(MAG)) * POWER['Giresta'] / 100) < 4 + ROLL[MAG] * 3, (amount, own))
if LEFT:
    wear(SABER); saved(worn, {MAG, SABER}); ok('a saber in the right hand and the T-Mag in the left, both in hand', worn() == {MAG, SABER}, worn())
    r = [cast_from(0, False), cast_from(0, True), cast_from(1, True)]; ok('   with the saber drawn nothing is cast, with the left drawn the T-Mag\'s two', r == [(None, 0), ('Pit', PP['Giresta']), ('Pit', PP['Resta'])], r); r = [heal(0, True, MAG), heal(1, True, MAG)]; ok('   and it heals as much as alone', r == amount, (r, amount))
    C.drain(.3); wear(WAND); w = ['Resta', 'Foie']
    for b, n in enumerate(w): item_action(A, slot(A, WAND), 3, WAND, order.index(n), b); A.drain(.3)
    saved(worn, {MAG, WAND}); ok('a wand in the right hand takes the saber off and leaves the T-Mag', worn() == {MAG, WAND}, worn())
    told = [p for p in C.drain(.5) if cmd(p) == '0A01']; [(item_action(A, slot(A, MAG), 3, MAG, order.index(n), b), A.drain(.3)) for b, n in enumerate(('Giresta', 'Resta'))]; told += [p for p in C.drain(.5) if cmd(p) == '0A01']      # each weapon's as it is put on or linked; a 0A01 writes only its own buttons of the row (821D8148), so the other hand's stay
    ids = {i for p in told for i in (MAG, WAND) if struct.pack('<I', i) in bytes(p)}; ok('   the other player is sent the technics of both', ids == {MAG, WAND}, (len(told), ids))
    r = [cast_from(0, False), cast_from(1, False), cast_from(0, True), cast_from(1, True)]; ok('   four technics: the wand\'s two from the wand, the T-Mag\'s two from the T-Mag', r == [('Staff', PP['Resta']), ('Staff', PP['Foie']), ('Pit', PP['Giresta']), ('Pit', PP['Resta'])], r)
    r = [heal(0, False, WAND), heal(1, True, MAG)]; want = int((own + tp(WAND)) * POWER['Resta'] / 100); ok('   Resta from the wand with the wand\'s TP (%d), from the T-Mag with its own (%d)' % (tp(WAND), tp(MAG)), want - ROLL[WAND] * 1.02 - 3 < r[0] < want + 3 and r[1] == amount[1], (r, want, amount[1]))
    def low():
        left = hurt(C)
        while left > 250: left = hurt(C)
    for n, b in ((WAND, 0), (WAND, 1)): item_action(A, slot(A, n), 3, n, order.index('Resta'), b); A.drain(.2)
    both = {}      # two Restas under way at once, the hits coming in either order: each by the weapon it names
    for name, casts in (('wand then T-Mag', ((0, False), (1, True))), ('T-Mag then wand', ((1, True), (0, False)))):
        for hits in ((WAND, MAG), (MAG, WAND)):
            low(); [(stance(d_), cast(b)) for b, d_ in casts]; got_ = []
            for w_ in hits: got_.append((w_, blow(A, C.id, A.id, word(w_, 0 if w_ == WAND else 1))[0])); low()
            both[name, hits] = got_
    ok('   two Restas cast one after the other before either lands: every heal with the TP of the weapon its hit names', all(v == (r[0] if w_ == WAND else amount[1]) for got_ in both.values() for w_, v in got_), both)
    # what learns: the technic on the button the hit names (heals learn too since 2026-12-27, so the count starts after them)
    was = exps(); low(); stance(True); cast(0); blow(A, C.id, A.id, word(MAG, 0)); item_action(A, slot(A, WAND), 3, WAND, order.index('Foie'), 1); A.drain(.2); time.sleep(4); was = exps(); n = 0
    while n < 12: stance(False); cast(1); stance(True); cast(1); n += 1; blow(A, FOES_[n % len(FOES_)], A.id, word(WAND, 1))
    time.sleep(.3); gain = saved(lambda: sorted(k for k, v in exps().items() if v > was[k]), ['Foie']); ok('   a Foie from the wand that lands after a Resta from the T-Mag: Foie learns, not Resta', gain == ['Foie'], gain)
    item_action(A, slot(A, WAND), 3, WAND, order.index('Foie'), 1); A.drain(.2)      # a Foie from the wand and a Resta from the T-Mag, the later cast landing first and last
    mixed = []
    for casts in (((1, False), (1, True)), ((1, True), (1, False))):
        for first in (MAG, WAND):
            low(); [(stance(d_), cast(b)) for b, d_ in casts]; n = len(lines()); got_ = {}
            for w_ in (first, WAND if first == MAG else MAG): got_[w_] = blow(A, C.id, A.id, word(MAG, 1))[0] if w_ == MAG else blow(A, FOES_[0], A.id, word(WAND, 1))[0]
            mixed.append(got_[MAG])
    ok('   a Foie from the wand and a Resta from the T-Mag under way: the Resta heals whichever was cast last', mixed == [amount[1]] * 4, mixed); item_action(A, slot(A, WAND), 3, WAND, order.index('Resta'), 1); A.drain(.2)
    low(); stance(True); cast(1); x = blow(A, C.id, A.id, 0xFFFFFFFF)[0]; low(); stance(False); cast(0); y = blow(A, C.id, A.id, 0xFFFFFFFF)[0]; ok('   a hit that names no weapon: by the last cast', (x, y) == (amount[1], r[0]), (x, y))
    for b, n in enumerate(w): item_action(A, slot(A, WAND), 3, WAND, order.index(n), b); A.drain(.3)
    stance(False); cast(1); d = max(blow(A, FOES_[k % len(FOES_)], A.id, word(WAND, 1))[0] for k in range(6)); ok('   Foie from the wand hurts', d > 0, d)
    C.drain(.2); wear(GUN); saved(worn, {GUN, WAND}); ok('a handgun takes the T-Mag\'s place in the left hand, not the wand\'s', worn() == {GUN, WAND}, worn()); r = cast_from(0, True); ok('   its shot costs what a shot costs, no technic goes off', r[0] in ('Handgun', None), r)
    wear(MAG); saved(worn, {MAG, WAND}); ok('   and the T-Mag the gun\'s', worn() == {MAG, WAND}, worn())
    item_action(A, slot(A, MAG), 4, MAG, 0, 0b1000); A.drain(.3)      # onto the palette's fourth row
    p, items = again(A); ok('at the next login: both in hand, its technics on buttons 3 and 4', worn() == {MAG, WAND} and it(MAG)['Technics'] == [0, 0, code_['Giresta'], code_['Resta']], (worn(), it(MAG)['Technics']))
    pal = base64.b64decode(A.account()['Palette']); L = [[struct.unpack_from('<I', pal, l * 24 + r * 4)[0] for r in range(6)] for l in (0, 1)]; ok('   on the palette in the left hand\'s list only', MAG not in L[0] and L[1][3] == MAG, L)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
