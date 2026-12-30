"""Guns and shields with an element of their own, on a practice server (added 2026-12-29; sheets/element_drops.json, server/Data/ElementDrops.cs). run.sh starts it. usage: elementbot.py <account> <host> <rows file> <mode>
shots: a rifle without, one with fire 49, one with dark 30, each plain, with a bullet that has no element and with Burning Shot, at creatures without an element, of ice, fire, light and dark: every blow must be the rule's.
drops: creatures leave guns, shields, a launcher, a card, a Duke and a saber: which may have an element, both players see the same, the chat says it, the save has it, it is put on and counts. again: after the server was
started anew all of it is still there. grind: ground at the Colony's counter. hurt: creatures' blows on a player's shield. ordinary: another counter's mission, nothing has one. off, offdrops: the sheet on 0."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/../testunused/unusedbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/../testunused/unusedbot.py'
exec(compile(s_[:s_.index("if MODE in ('fight', 'off', 'low'):")], 'unusedbot', 'exec')); from math import isclose
E = json.load(open(HERE + '/../sheets/element_drops.json', encoding='utf-8')); D_ = E['damage']; NAMES = ['', 'Fire', 'Ice', 'Lightning', 'Ground', 'Light', 'Dark']; KEEP_ = os.path.join(DATA, 'elements.json')
RIFLE = 0x010e0200; GUNS = {0x7000: (0, 0), 0x7001: (1, 49), 0x7002: (6, 30)}; SKIN = {'polavohra': 0, 'grarl-basta': 2, 'booma': 1, 'delnadian': 5, 'endrum-vobis': 6, 'rogues-male': 0}      # the colours mission.py gives; 0: none
OWN_ = next(r['on'] for r in sheet('spawn_fields') if r['id'] == 'own_element'); FORM_ = {r['row']: r for r in sheet('enemy_forms') if r['from'] <= 110 <= r['to']}; PCT = FORM_[1]['element_percent'] if OWN_ else 0      # a creature's own element and Sega's percent (2026-12-29)
if OWN_: SKIN = {e: n or NAMES.index(FORM_[next(r['row'] for r in sheet('enemies') if r['id'] == e)]['element'].capitalize().replace('None', '')) for e, n in SKIN.items()}
MASK = lambda c: (lambda b: b'\xff\xff' if b == b'\xff\x7f' else b)(bytes.fromhex(DETAIL[c]['detail'])[0xE:0x10])      # who may wear it; for all types means the sixteenth too (NewClass.Shields)
ownel = lambda x: (x.get('Element', 0), x.get('ElementPercent', 0)); say_ = lambda p: bytes(p[0x44:]).decode('utf-16-le', 'replace').split('\0')[0]; lines_ = lambda: open(os.path.join(DATA, 'server.log'), encoding='utf-8', errors='replace').read().splitlines()
def elements(gun, bullet, foe):
    """the factor by the user's rule; gun, bullet: (number, percent)"""
    if not gun[0]: L = [bullet]
    elif not bullet[0]: L = [(gun[0], gun[1] * D_['gun_alone'])]
    elif gun[0] == bullet[0]: L = [(gun[0], min(D_['same_most'], gun[1] * D_['gun_same'] + bullet[1] * D_['bullet_same']))]
    else: L = [(gun[0], gun[1] * D_['gun_split']), (bullet[0], bullet[1] * D_['bullet_split'])]
    pair = lambda n: (n - 1) // 2; f = 1
    for n, p in L:
        if n and foe and pair(n) == pair(foe): f += (-1 if n == foe else 1) * (p + PCT) / 100
    return max(0, f)
def start(A, C):
    invite_all(A, [C]); [to_counter(P, M['counter']) for P in (A, C)]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
    if A.until('0C02')[0][0x2C]: fail('the mission could not start')
    C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
    for P in (A, C): P.id = P.lid(); P.drain(.3)
ENEMY = {r['id']: r for r in sheet('enemies')}; LEVEL_ = {r['level']: r for r in sheet('enemy_levels')}; DFP = {f: int(LEVEL_[110]['dfp'] * ENEMY[f]['dfp_rate']) for f in FOE}
def blows(A, foe, gun, n=9): return [(d, w) for d, st, w, left in (blow(A, FOE[foe], A.id, gun) for _ in range(n)) if not st & 0x400000 and not st & 0x40]
if MODE in ('shots', 'off'):
    A = make(1, [(i, RIFLE, 1, 'Rifle', ',"Element":%d,"ElementPercent":%d' % e if e[0] else '') for i, e in GUNS.items()], ['Burning Shot', 'Killer Shot'], level=110); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')], level=110); p, items = again(A); held = {x['Id']: k for k, x in enumerate(items)}
    seen = {i: (bag_of(p, held[i])[0][8 + 0x10], bag_of(p, held[i])[0][8 + 0x11]) for i in GUNS}; ok('the game gets the three rifles with their own element' + (', the sheet off: as before, where it counts nothing' if MODE == 'off' else ''), seen == GUNS, seen)
    start(A, C); index = [a['Name'] for a in A.account()['Arts']]; bad = []; n = 0; ROW = {'Burning Shot': (1, 10), 'Killer Shot': (0, 0), None: (0, 0)}; atp = None; learned = {}; ridden = []; T_ = {r['name']: r['tiers'][0] for r in sheet('aoti_bullets') if r['gun'] == 'Rifle'}; burnt = {}
    for bullet in (None, 'Killer Shot', 'Burning Shot'):
        for gun, el in GUNS.items():
            item_action(A, slot(A, gun), 1, gun); A.drain(.2)
            if bullet: item_action(A, slot(A, gun), 3, gun, index.index(bullet), 0); A.drain(.3)
            if MODE == 'off': el = (0, 0)
            for foe in FOE:
                if not bullet: rider = [d for d, _ in blows(A, foe, 0xFFFFFFFF, 5) if d]; ridden.append(set(rider) <= set(d for d, _ in blows(A, foe, gun, 9)) or (el, foe, rider))      # a shot from the airboard names no weapon: it is the one in hand
                got = blows(A, foe, gun, 60 if foe in ('polavohra', 'booma') else 9); D = [d for d, _ in got if d]; n += 1
                if atp is None:      # the first: a plain shot of the rifle without an element at a creature without one says the ATP, to five
                    v = sorted(D)[len(D) // 2]; lo = v * 5 + DFP[foe]; atp = (lo, lo + 5); print('   ATP between', atp, 'DFP', DFP)
                def wants(level):      # the bullet learns as it hits: 1 percent of attack and of its element a level
                    pct, own = 100, ROW[bullet]
                    if bullet: pct = T_[bullet]['attack'] + T_[bullet]['attack_growth'] * (level - 1); own = (own[0], own[1] + level - 1) if own[0] else own
                    f = elements(el, own, SKIN[foe]); return f, [int(max(0, int(a * pct / 100) * f - DFP[foe]) * .2) for a in atp]
                off = []
                for d in D:
                    fit = next((l for l in range(learned.get(bullet, 1), 11 if bullet else 2) if wants(l)[1][0] - 1 <= d <= wants(l)[1][1] + 1), None)
                    if fit is None: off.append(d)
                    else: learned[bullet] = fit
                f, (low, high) = wants(learned.get(bullet, 1))
                if off or (high > 1 and not D): bad.append((bullet, el, foe, 'factor %.3f' % f, 'wanted %d to %d' % (low, high), 'got', sorted(set(D))))
                if foe in ('polavohra', 'booma'): burnt[bullet, el[0]] = burnt.get((bullet, el[0]), False) or any(w & BIT['burn'] if 'burn' in BIT else w & 1 for _, w in got)
                if gun or not bullet: print('   %-12s %-9s at %-12s %-9s factor %.3f: %s' % (bullet or 'plain', NAMES[el[0]] + ' %d' % el[1] if el[0] else 'no own', foe, NAMES[SKIN[foe]] or 'none', f, sorted(set(D))))
    ok('%d pairings of gun, bullet and creature: every blow is the rule\'s' % n, not bad, bad[:4]); ok('   a hit that names no weapon, as a rider\'s does, counts the gun in hand the same', all(x is True for x in ridden), [x for x in ridden if x is not True]); print('   set on fire:', burnt); ok('only Burning Shot sets on fire, whatever the gun\'s element', any(burnt.values()) and not any(v for (b, _), v in burnt.items() if b != 'Burning Shot'), burnt)
elif MODE in ('drops', 'ordinary', 'offdrops'):
    A = make(1, [(0x7000, int('01050003', 16), 1, 'Ank Bico')], ['Burning Shot'], level=110); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')], level=110); start(A, C); item_action(A, slot(A, 0x7000), 1, 0x7000); A.drain(.2); lay = {}; other = {}
    for foe, number in FOE.items():
        left = 1; k = 0
        while left and k < 900: d, st, word, left = blow(A, number, A.id, 0x7000); k += 1
        for P, into in ((A, lay), (C, other)):
            for p in P.drain(.5):
                if cmd(p) == '0A02': into[bytes(p[0x74:0x78])] = (p[0x78:0x7C].hex(), (p[0x88], p[0x89]), bytes(p[0x74:0x94]), bytes(p[0x5C:0x74]), foe)
    MAY = {'01140900', '010e0200', '01120800'}; SH = {'02011b01', '02011900', '02010100'}; by = lambda S: [v for v in lay.values() if v[0] in S]; print('   ', len(lay), 'things on the ground:', [v[:2] for v in lay.values() if v[1][0]])
    rest = [v[:2] for v in by({'01110103', '01160a01', '01170100', '011b0000', '01090000'})]; ok('launcher, card, Duke and saber have none', len(rest) >= 18 and all(v[1] == (0, 0) or MODE == 'offdrops' and v[0] in ('01170100', '011b0000') for v in rest), rest)      # a Duke's own in its table was always sent and never shown
    if MODE != 'drops': ok(('a mission of another counter' if MODE == 'ordinary' else 'Infinity\'s mission, the sheet off') + ': %d guns and %d shields, only the Hardline has its own as ever' % (len(by(MAY)), len(by(SH))), len(by(MAY)) == 18 and len(by(SH)) == 18 and all(v[1] == ((1, 8) if v[0] == '02010100' else (0, 0)) for v in by(MAY | SH)), [v[:2] for v in by(MAY | SH)])
    else:
        ok('every gun has one, 5 to 49 %%: %s' % [v[1] for v in by(MAY)], len(by(MAY)) == 18 and all(1 <= v[1][0] <= 6 and 5 <= v[1][1] <= 49 for v in by(MAY)), [v[:2] for v in by(MAY)]); s = by(SH)
        ok('shields: most have one, 1 to 100 %%; a Hardline stays fire and never under 8: %s' % [v[1] for v in s], len(s) == 18 and sum(v[1][0] > 0 for v in s) >= 11 and all(v[1][0] == 1 and v[1][1] >= 8 for v in s if v[0] == '02010100'), [v[:2] for v in s])
        ok('the other player sees the same lie there', {k: v[:4] for k, v in lay.items()} == {k: v[:4] for k, v in other.items()})
        ok('a shield\'s details keep who may wear it, with element and percent in their own place', all(v[3][0xE:0x10] == MASK(v[0]) and (not v[1][0] or (v[3][0x10] & 15, v[3][0x11]) == v[1]) for v in s), [(v[0], v[3].hex()) for v in s][:2])
        want = {}; told = []; bad = []; C.drain(.1)
        for P, things in ((A, by(MAY)[:4] + s[:3]), (C, by(MAY)[4:6] + s[3:5])):
            for v in things:
                q = packet(1, 6, 92); q[0x35] = 6; q[0x3C:0x5C] = v[2]; P.send(q); got = P.drain(.5); pick = next((p for p in got if cmd(p) == '0106' and bytes(p[0x3C:0x40]) == v[2][:4]), None); chat = [say_(p) for p in got if cmd(p) == '0304' or cmd(p)[:2] == '03']
                line = '%s %d %%' % (NAMES[v[1][0]], v[1][1]); told.append((v[1], chat)); want.setdefault(P.xuid, []).append([v[0], *v[1]])
                if pick is None or (pick[0x3C + 0x14], pick[0x3C + 0x15]) != v[1] or (v[1][0] and not any(line in c for c in chat)) or (not v[1][0] and any(' %' in c for c in chat)): bad.append((v[:2], pick and pick[0x3C:0x5C].hex(), chat))
        ok('picked up: each keeps it, and the chat says it: %s' % [c for e, c in told if e[0]][:2], not bad, bad[:2]); time.sleep(4)
        kept = lambda P: sorted([('%08x' % (x['Code'] & 0xFFFFFFFF)), *ownel(x)] for x in P.account()['Items'] if ownel(x)[0]); sure = lambda P: sorted(x for x in want[P.xuid] if x[1]); ok('and the saves have it', kept(A) == sure(A) and kept(C) == sure(C), (kept(A), sure(A)))
        g = next(x for x in A.account()['Items'] if '%08x' % (x['Code'] & 0xFFFFFFFF) in MAY and ownel(x)[0]); i = g['Id']; C.drain(.1); item_action(A, slot(A, i), 1, i); p, _ = C.until('0105'); ok('put on, the other player is told', U(p, 0x38) == i and p[0x35] == 1)
        l = next(x for x in A.account()['Items'] if x['Code'] >> 24 == 2 and ownel(x)[0]); item_action(A, slot(A, l['Id']), 1, l['Id']); A.drain(.5); json.dump({P.xuid: [P is A, sure(P), i, l['Id']] for P in (A, C)}, open(KEEP_, 'w'))
elif MODE == 'hurt':      # creatures' blows on a player: one shield, first without an element, then with each at 20, 50 and 100 percent; LEVEL_1=1: a new character in the Line Shield alone, creatures of level 1 (2026-12-29)
    import base64, statistics; NEW = os.environ.get('LEVEL_1') == '1'; LV_ = 1 if NEW else 110; KIND_ = lambda f: FORM_[ENEMY[f]['row']]['kind']; ATT_ = {r['kind']: r['attacks'] for r in sheet('enemy_attacks')}
    LINES = {0x7000: (0, 0)} if NEW else {0x7000: (0, 0), **{0x7001 + 3 * k + j: (e, p) for k, e in enumerate((1, 2, 3, 6)) for j, p in enumerate((20, 50, 100))}}; CODE_ = 0x02010000 if NEW else 0x02010900      # an Orpaline: every type may wear it, and it has no element
    A = make(1, [(i, CODE_, 1, 'shield', ',"Element":%d,"ElementPercent":%d' % e if e[0] else '') for i, e in LINES.items()] + [(0x7100 + k, 0x03010200, 99, 'Trimate') for k in range(12)], level=LV_); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')], level=LV_); start(A, C)
    me = A.account(); b_ = base64.b64decode(me['Block']); row = max((r for r in sheet('class_levels') if r['job'] == b_[0x42] and r['points'] <= (me.get('ClassPoints') or [0] * 16)[b_[0x42]]), key=lambda r: r['class_level'])
    mine = next(r for r in sheet('levels') if (r['race'], r['sex'], r['level']) == (b_[0x40], b_[0x41], LV_))['stats'][1] * row['stat_rates'][1] * row['race_rates'][b_[0x40]] // 10000; line = bytes.fromhex(DETAIL['%08x' % CODE_]['detail']); mine += line[6] | line[7] << 8; bad = []; n = 0; print('   DFP', mine); FULL = [0]; EAT = {0x7100 + k: next((x['Count'] for x in A.account()['Items'] if x['Id'] == 0x7100 + k), 0) for k in range(12)}; EAT = {k: v for k, v in EAT.items() if v}; print('   Trimates', sum(EAT.values()))
    def struck(foe, times):
        """damages, critical ones left out, of the creature's first plain blow; a Trimate at half health"""
        a = next(k for k, x in enumerate(ATT_[KIND_(foe)]) if int(x.split()[0], 16) & 0x1600 == 0x1200 and int(x.split()[0], 16) & 0xC != 0xC and not int(x.split()[0], 16) & 0x10000); share = float(ATT_[KIND_(foe)][a].split()[3]); out = []
        for _ in range(times):
            d, st, w, left = blow(A, A.id, FOE[foe], a)
            if d and not st & 0x400000: out.append(d)
            FULL[0] = max(FULL[0], left)
            if left < FULL[0] * .55:
                x = next(x for x in A.account()['Items'] if x['Id'] in EAT); EAT[x['Id']] -= 1; i_ = x['Id']; item_action(A, slot(A, i_), 8, i_, 0x3C); A.drain(.05); q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', A.id, A.id, i_); A.send(q); p, _ = A.until('0E07')
                if U(p, 0x6C) < FULL[0] * .9: fail('the Trimate did not heal: %d of %d' % (U(p, 0x6C), FULL[0]))
                if EAT[i_] <= 0: del EAT[i_]
        return out, share
    for x in [x for x in A.account()['Items'] if x['Code'] >> 24 == 2 and x['Equipped']]: item_action(A, slot(A, x['Id']), 2, x['Id'], 0, 1); A.drain(.2)
    worn = None
    for i, el in LINES.items():
        if worn: item_action(A, slot(A, worn), 2, worn, 0, 1); A.drain(.1)      # off with the old one first, as the game does
        item_action(A, slot(A, i), 1, i, 0, 1); A.drain(.2); worn = i
        for foe in FOE:
            got, share = struck(foe, 25 if NEW else 9); atk = int(LEVEL_[LV_]['atp'] * ENEMY[foe]['atp_rate']); f = 1; pct = int(os.environ.get("FOE_DAMAGE", 30)) / 100      # the rows' damage percent (rows.py)
            if el[0] and SKIN[foe] and (el[0] - 1) // 2 == (SKIN[foe] - 1) // 2: f = 1 + (-1 if el[0] == SKIN[foe] else 1) * (el[1] + PCT) / 100
            top, low = (max(0, int(max(0, int(share * int(atk * k)) * f - mine) * .2 * pct)) for k in (1, ENEMY[foe]['atp_low'])); n += 1
            if (max(got) if got else 0) > top + 1 or (min(got) if got else top) < low - 1: bad.append((el, foe, SKIN[foe], round(f, 2), (low, top), sorted(set(got))))
            if foe in ('grarl-basta', 'booma', 'rogues-male') or NEW: print('   shield %-13s %-13s %-9s factor %.2f: %d to %d, wanted %d to %d, mean %.1f' % ('%s %d' % (NAMES[el[0]] or 'none', el[1]), foe, NAMES[SKIN[foe]] or 'none', f, min(got or [0]), max(got or [0]), low, top, statistics.mean(got or [0])))
    ok('%d pairings of shield and creature: every blow on the player is the rule\'s' % n, not bad, bad[:4])
elif MODE == 'grind':      # ground once at the Colony's counter (a second time can break it): element and percent stay, in the save and in what the game gets
    SHOPS_ = SHOPS; el = {0x7001: (2, 49), 0x7002: (5, 50)}; A = make(1, [(0x7000, 0x0f010000, 20, 'Grinder C +1')] + [(i, 0x010e0200, 1, 'Rifle', ',"Element":%d,"ElementPercent":%d' % e) for i, e in el.items()], meseta=900000)
    def trip(P, x, y, z): walk(P, x, y, z); P.until('021B'); P.arrive(); P.drain(.1)
    door = next(e for e in sheet('exits') if e['id'] == 'colony-grinder-door'); trip(A, 192, 34.7, -520); trip(A, *door['at']); g = next(s for s in SHOPS_.values() if s['place'] == 'colony-grinder'); t = packet(0x1A, 1, 0x40); t[0x30:0x34] = struct.pack('<I', g['shop']); A.send(t); A.until('1A02')
    for i in el:
        q = packet(0x0A, 9, 0x30); q[0x2C], q[0x2D] = 1, slot(A, 0x7000); q[0x2E:0x30] = struct.pack('<H', slot(A, i)); A.send(q); A.until('0A09'); item_action(A, slot(A, 0x7000), 8, 0x7000, 0, slot(A, i)); A.until('0106'); time.sleep(3.8)
    G_ = {x['Id']: (x['Grind'], ownel(x)) for x in A.account()['Items'] if x['Id'] in el}; ok('ground at the counter: the element stays', G_ == {0x7001: (1, (2, 49)), 0x7002: (1, (5, 50))}, G_)
    p, items = again(A); held = {x['Id']: k for k, x in enumerate(items)}; b = {i: bag_of(p, held[i])[0] for i in el}; ok('   and the game gets it so', {i: (x[0x16] >> 4, (x[0x18], x[0x19])) for i, x in b.items()} == G_, {i: x.hex() for i, x in b.items()})
else:
    W = json.load(open(KEEP_)); A, C = Player(1), Player(2); A.xuid = next(x for x, v in W.items() if v[0]); C.xuid = next(x for x, v in W.items() if not v[0])
    for P in (A, C): login(P, False)
    kept = lambda P: sorted([('%08x' % (x['Code'] & 0xFFFFFFFF)), *ownel(x)] for x in P.account()['Items'] if ownel(x)[0])
    for P in (A, C): ok('the server started anew: %s has all of it' % ('the first' if P is A else 'the second'), kept(P) == W[P.xuid][1], (kept(P), W[P.xuid][1]))
    gun, line = W[A.xuid][2:]; p, items = again(A); held = {x['Id']: k for k, x in enumerate(items)}; g = next(x for x in items if x['Id'] == gun); l = next(x for x in items if x['Id'] == line); e, d = bag_of(p, held[line])
    ok('still worn: the gun and the shield', g.get('Equipped') and l.get('Equipped'), (g, l)); ok('   the game gets the shield\'s in its bag, and who may wear it unchanged', (e[0x18], e[0x19]) == ownel(l) and bytes(d[0x30 + 0xE:0x30 + 0x10]) == MASK('%08x' % l['Code']), (e.hex(), d.hex()))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
