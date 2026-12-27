"""The PSP games' bullets on a practice server (added 2026-12-27): each learned from its disk; at the next login its row in the bag says the sheet's power, accuracy, PP, reaction, shots, speed and range; set on its gun (the second
player is told, once with its place), one shot takes the sheet's PP, a hit hurts in the sheet's proportion to the plain shot, teaches it, and does to the creature what its row says. MODE bullet of testaoti/run.sh."""
import os, statistics, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testaoti/rodbot.py'; text_ = open(HERE_, encoding='utf-8').read(); __file__ = HERE_
import json as J_; NEW = J_.load(open(os.path.dirname(HERE_) + '/../../../sheets/pspi_bullets.json', encoding='utf-8'))['rows']
SHEET_ = lambda n: J_.load(open(os.path.dirname(HERE_) + '/../../../sheets/%s.json' % n, encoding='utf-8'))['rows']; ROWS_ = {r['code']: r['tiers'] for r in SHEET_('aoti_bullets')} if next(r['value'] for r in SHEET_('damage_rules') if r['id'] == 'bullets_count') == 1 else {}
for r in NEW: r['tiers'] = [dict(t, **n) for t, n in zip(r['tiers'], ROWS_.get(r['code'], r['tiers']))]      # beside AOTI's plain shot while its rows are in force (2026-12-27)
GUNS = {14: '010e0200', 15: '010f0202', 16: '01100201', 17: '01110103', 18: '01120600', 19: '01130000', 20: '01140000', 21: '01150602', 22: '01160a01', 23: '01170200'}
text_ = text_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = ['Burning Shot']").replace("[(ROD, 0x01180000, 1, 'Rod'), (WAND, 0x01190100, 1, 'Staff')]", "BAG").replace("A = make(1, BAG", "BAG = [(0x7000 + f, int(c, 16), 1, 'gun %d' % f) for f, c in GUNS.items()] + [(0x7050, 0x011b0000, 1, 'Duke')] + [(0x7100 + i, int(r['disk'], 16), 1, r['name']) for i, r in enumerate(NEW)]; A = make(1, BAG")
at_ = text_.index('invite_all(A, [C])'); exec(compile(text_[:at_], 'rodbot', 'exec')); arts = lambda P: [a['Name'] for a in P.account()['Arts']]; before = arts(A); bad = []
for i, r in enumerate(NEW):
    A.drain(.1); item_action(A, slot(A, 0x7100 + i), 7, 0x7100 + i, 0x24, 0); p, _ = A.until('0105'); A.drain(.6)
    if p[0x36] != len(before) + i: bad.append((r['name'], p[0x36]))
time.sleep(3.6); ok('%d bullets learned from their disks, one after the other' % len(NEW), not bad and arts(A) == before + [r['name'] for r in NEW], (bad, arts(A)))
bag, _ = again(A); bad = []; order = arts(A)
for r in NEW:
    k = order.index(r['name']); e = bag[0x2C + 0x24 + 8 * k:][:8]; row = bytes(bag[0x1AC0 + 0x30 * k:][:0x30]); t = r['tiers'][0]; want = bytearray(bytes.fromhex(t['head'] + t['pairs']))
    for w in (0xE, 0x10, 0x12, 0x14, 0x16): want[w:w + 2] = want[w:w + 2][::-1]      # its 16-bit numbers, as the game reads the bag
    if e[4:8].hex() != r['code'] or struct.unpack_from('<HH', row) != (t['attack'], t['accuracy']) or want not in row: bad.append((r['name'], e.hex(), row.hex(), bytes(want).hex()))
ok('at the next login each with its own row, byte for byte', not bad, bad[:2]); A.arrive()
exec(compile(text_[at_:text_.index('def button(')], 'rodbot', 'exec')); PLAIN = {r['family']: r for r in sheet('bullets')}; exp = lambda n: next(a['Exp'] for a in A.account()['Arts'] if a['Name'] == n); big = max(FOES_, key=lambda f: blow(A, f, A.id, 0x7000 + 14)[3])
def shots(gun, n): return [(d, st) for d, st, w, left in (blow(A, big, A.id, gun) for _ in range(n)) if d and not st & 0x400000]
def fire():
    n = len(lines()); q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 2; q[0x38:0x3C] = struct.pack('<I', 0x11); A.send(q); A.drain(.25); L = [l for l in lines()[n:] if ' spent ' in l and ' PP from ' in l]; return int(L[-1].split(' spent ')[1].split()[0]) if L else 0
def saved_exp(n):
    end = time.time() + 14
    while not exp(n) and time.time() < end: time.sleep(.3)
    return exp(n)
FALLS = {1: 'twitches', 2: 'flinches', 3: 'falls', 4: 'is launched', 5: 'is thrown'}; REACT = {r['code']: r['does'] for r in sheet('player_reactions')}
for r in NEW:
    g = 0x7000 + r['family']; t = r['tiers'][0]; q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34:0x38] = struct.pack('<I', 2); item_action(A, slot(A, g), 1, g); A.drain(.2); A.send(q); A.drain(.1); C.drain(.1)
    item_action(A, slot(A, g), 3, g, order.index(r['name']), 0); A.drain(.3); told = [p for p in C.drain(.3) if cmd(p) == '0105' and p[0x35] == 3 and U(p, 0x38) == g]; pp = fire(); e0 = 0; mine = shots(g, 16); e1 = saved_exp(r['name'])
    share = statistics.mean(d for d, _ in mine) if mine else 0; flags = {st & 0x780 for _, st in mine}; want = {1: 0x80, 2: 0, 3: 0x100, 4: 0x400}[t['reaction']]
    good = bool(told) and told[0][0x36] == order.index(r['name']) and pp == t['pp'] and mine and e1 > e0 and REACT[r['code']][0] == t['reaction'] and flags == {want}; ok('%s: told %s, %d PP, mean damage %.0f, flags %s (its row: the creature %s), experience %d' % (r['name'], bool(told), pp, share, sorted(hex(f) for f in flags), FALLS[t['reaction']], e1 - e0), good, (pp, t['pp'], len(mine), e0, e1))
# an R-Mag is no machinegun any more and takes no bullet (0.6.454)
RM = 0x7050; before_ = next(x for x in A.account()['Items'] if x['Id'] == RM)['Technics']; item_action(A, slot(A, RM), 3, RM, order.index('Long-Range Fever'), 0); A.drain(.5); time.sleep(3.6); x = next(x for x in A.account()['Items'] if x['Id'] == RM); ok('Long-Range Fever does not go onto an R-Mag (%08x)' % x['Code'], not [t for t in x['Technics'] if t], (before_, x['Technics']))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
