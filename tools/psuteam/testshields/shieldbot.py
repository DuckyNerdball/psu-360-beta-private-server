"""Shields' own numbers, weapon sets, the shield's element and Resta, played by two players in a mission (added 2026-12-26). run.sh starts it. usage: shieldbot.py <account> <host> <rows file> on | off
on: as the sheets have it (shields_count 1); off: built with shields_count 0, everything as before."""
import os, sys
MODE = sys.argv.pop(); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testunits/unitsbot.py'; s_ = open(HERE_, encoding='utf-8').read(); sys.argv.append('off')
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index("if MODE == 'show'")].replace('MODE = sys.argv.pop(); ', 'sys.argv.pop(); ', 1), 'unitsbot', 'exec'))
STATS = json.load(open(HERE + '/../sheets/shield_stats.json', encoding='utf-8')); GIVES = {r['code']: r['gives'] for r in STATS['rows']}; PAIRS = {r['name']: r for r in STATS['sets'] if r['shield']}; ON = MODE == 'on'
MOST = next(r['value'] for r in sheet('damage_rules') if r['id'] == 'shield_element_most')
GEAR.clear(); GEAR.update({'Saber': '01090000', 'Brand': '01090100', 'Jitseen': '01090600', 'Rayharod': '01180201', 'Brandline': '02010b00', 'Zeetline': '02010d00', 'Reiha-senba': '02010a01', 'Serafi-senba': '02011c01', 'Hardline': '02010600', 'Har-senba': '02010601', 'Sori-senba': '02010701'})
WANT = ['Orpa / Force', 'Vijerina / Power']; near = lambda new, old, more: abs(new - old - more * .2) <= 1.01; STRONG = (0x02010800, 1, 'Fire 80')      # a Catiline made with 80% fire
def begin(n): bag = give(WANT, 0x7000 + n * 0x100); P = make(n, bag + [(0x7FF0 + n,) + STRONG + (',"Element":1,"ElementPercent":80',)], ['Foie', 'Resta'] if n == 1 else [], level=70); P.ids = {b[3]: b[0] for b in bag}; P.ids['Fire 80'] = 0x7FF0 + n; return P


A, C = begin(1), begin(2); ALL = [A, C]; A.pp = {}; index = [a['Name'] for a in A.account()['Arts']]; mission(ALL)


def pair(weapon, shield, other, foe='koltova'):
    """(with a shield that gives nothing, with its own, with none): the blow's damage"""
    wear(A, weapon); wear(A, other); a = plain(A, foe, A.ids[weapon]); wear(A, shield); b = plain(A, foe, A.ids[weapon]); wear(A, shield, False); return a, b, plain(A, foe, A.ids[weapon])


for w in ('Brand', 'Jitseen'):
    s = PAIRS[w]; a, b, c = pair(w, s['shield_name'], 'Har-senba'); m = s['gives']['atp'] + GIVES.get(s['shield'], {}).get('atp', 0); ok('%s and %s belong together (+%d ATP): %d, with another shield %d, with none %d' % (w, s['shield_name'], m, b, a, c), a == c and (near(b, a, m) and b > a if ON else a == b))
a, b, c = pair('Saber', 'Brandline', 'Har-senba'); ok('a Saber has no part in it: %d, %d, %d' % (a, b, c), a == b == c)
a, b, c = pair('Saber', 'Serafi-senba', 'Har-senba'); ok('Serafi-senba\'s own 20 ATP: %d, without %d' % (b, a), a == c and (near(b, a, 20) and b > a if ON else a == b))
wear(A, 'Brandline'); wear(A, 'Saber'); a = plain(A, 'koltova', A.ids['Saber']); wear(A, 'Brand'); b = plain(A, 'koltova', A.ids['Brand']); wear(A, 'Saber'); c = plain(A, 'koltova', A.ids['Saber']); ok('weapon away: its share goes with it at once', a == c and b > a, (a, b, c))
# a creature's fire technic (Foie, its level 11) on a shield of no element, fire, ice, and a made one of 80% fire
FOIE = 0x80000000 | 10 << 25 | 1 << 16; got = {}
for what in ('Har-senba', 'Hardline', 'Sori-senba', 'Fire 80'):
    wear(C, what); v = []
    for _ in range(12):
        use(C, 'Trimate')
        for _ in range(5):
            d, st, word, left = blow(C, C.id, FOE['delsaban'], FOIE)
            if not st & 0x400000: v.append(d)
            if left == 0: break
    got[what] = sum(v) / max(1, len(v)); A.drain(.02)
x, f, i, m = got.values(); ok('a fire technic: %.0f with no element, %.0f on fire 20%%, %.0f on ice 23%%, %.0f on fire 80%% (the limit is %d%%)' % (x, f, i, m, MOST), (m < f < x * .9 and i > x * 1.1) if ON else abs(f - x) < x * .1 and abs(i - x) < x * .1 and abs(m - x) < x * .15)
# Resta on the other player
def heal(shield, *units):
    """the most of thirty casts: a heal rolls over the weapon's own range, and does nothing for somebody who is down (since 0.6.457), so the friend eats one Killing Chocolat before each"""
    wear(A, shield); [wear(A, u) for u in units]; most = 0
    for _ in range(30):
        use(C, 'Killing Chocolat'); q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 2; q[0x38:0x3C] = struct.pack('<I', 0x11); A.send(q); A.drain(.05); [o.drain(.01) for o in ALL]; d, st, word, left = blow(A, C.id, A.id, A.ids['Rayharod']); C.drain(.05); most = max(most, d)
        for _ in range(6): blow(A, C.id, A.id, A.ids['Rayharod'])      # well again for the next
    return most


wear(C, 'Har-senba'); wear(A, 'Rayharod'); item_action(A, place(A, 'Rayharod'), 3, A.ids['Rayharod'], index.index('Resta'), 0); A.drain(.3)
r0 = heal('Har-senba'); r1 = heal('Reiha-senba'); r2 = heal('Serafi-senba'); r3 = heal('Serafi-senba', 'Orpa / Force'); print('    Resta: %d; with Reiha-senba (its set 35 TP, 5 of its own) %d; Serafi-senba (20 TP) %d; and Orpa / Force (108 TP) %d' % (r0, r1, r2, r3))
rate = (r3 - r0) / 128 if ON else 0; ok('Resta takes the shield\'s, the set\'s and the unit\'s TP', r0 > 0 and (r0 < r2 < r1 < r3 and abs(r1 - r0 - 40 * rate) <= 5 and abs(r2 - r0 - 20 * rate) <= 5 if ON else abs(r1 - r0) <= 5 and abs(r2 - r0) <= 5 and r3 >= r0 - 5), (r0, r1, r2, r3))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
