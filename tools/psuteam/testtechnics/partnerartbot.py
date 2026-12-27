"""Mags with a blade and with guns use the arts AOTI gave them (added 2026-12-27, server/Data/PartnerArts.cs). run.sh with BOT=partnerartbot. usage: partnerartbot.py <account> <host> <rows file> on | off
Form 8: Hanzo with Spinning Break 25, Dual Durandal with Assault Crush 15; form 10: Railgun with Frozen Hit 25. Her bag row has the link, both games get the art's row (0A01) when she comes and at a change of weapon; a swing's step names the part
and each part hits with its own percent, a plain blow as before; nobody learns from it. off: built with partner_arts_count 0: no links, no rows, art swings hit as plain blows."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; m_ = open(TOP_ + '/tools/psuteam/testtechnics/magbot.py', encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(TOP_ + '/tools/psuteam/testtechnics/magbot.py'), 1)
FORM, NPC_, STATS = {'gun': (10, 44, '500,2000,500,500,45')}.get(os.environ.get('KIND'), (8, 42, '2000,500,500,500,45'))
m_ = m_.replace('"MagForm":12', '"MagForm":%d' % FORM).replace('[500,500,2500,0,45]', '[%s]' % STATS).replace('NPC = 46', 'NPC = %d' % NPC_).replace("p = A.until('100F')[0]; HER = struct.unpack_from('<I', p, 0x30)[0]; A.drain(.5); C.drain(.3)", "p = A.until('100F')[0]; HER = struct.unpack_from('<I', p, 0x30)[0]; CAME = [take(A, 1.5), take(C, 1.5)]")
m_ = m_.replace("def bring(P):", "def take(P, wait):\n    out = []; end = time.time() + wait\n    while time.time() < end:\n        try: out.append(bytes(P.rd(max(.01, end - time.time()))))\n        except (socket.timeout, TimeoutError): break\n    return out\ndef bring(P):", 1)
exec(compile(m_[:m_.index("def swing(kind)")], 'magbot', 'exec')); ON = MODE == 'on'; W4 = lambda p, a: struct.unpack_from('<I', p, a)[0]
KIT = [r for r in sheet('partner_arts') if r['npc'] == NPC_]; CODE = {r['weapon'].lower(): r for r in KIT}; ROW_ = {r['name']: r for r in sheet('photon_arts')}; PARTS_ = {r['name']: r['parts'] for r in sheet('art_parts')}
bag = next(p for p in CAME[0] if cmd(p) == '0A04'); ROWS_ = [(i, W4(bag, 0xC0 + i * 0x24 + 4), bag[0xC0 + i * 0x24 + 8:][:4].hex(), bag[0xC0 + i * 0x24 + 0x1C:][:3]) for i in range(bag[0x2C])]
mine = {c: (i, d, l) for i, d, c, l in ROWS_ if c in CODE}; art = lambda c: ROW_[CODE[c]['art_name']]
ok('her bag: %s' % {CODE[c]['weapon_name']: (l.hex(), CODE[c]['art_name'], CODE[c]['level']) for c, (i, d, l) in mine.items()}, len(mine) == len(KIT) and all((l == bytes((art(c)['family'], art(c)['kind'], CODE[c]['level'] - 1))) == ON for c, (i, d, l) in mine.items()))
def rows(L, gid=None): return [(W4(p, 0x34), p[0x39], p[0x3C], p[0x2C:0x2F]) for p in L if cmd(p) == '0A01' and p[0x39] in (4, 5)]
first = next(iter(mine)) if False else next(c for i, d, c, l in ROWS_ if c in CODE); want = lambda c: (mine[c][1], 4 if int(c[2:4], 16) < 14 else 5, 0 if int(c[2:4], 16) < 14 else 2, bytes((art(c)['family'], art(c)['kind'], CODE[c]['level'] - 1)))
ok('the art of the weapon in her hand reaches both games: %s' % [rows(x) for x in CAME], [rows(x) for x in CAME] == ([[want(first)]] * 2 if ON else [[], []]), want(first))
def swing(kind, step):
    take(C, .01); q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', NPC + 1); q[0x34] = kind; q[0x38] = step; q[0x3C:0x48] = struct.pack('<3f', X, Y, Z); A.send(q); got = []
    for p in take(A, .45):
        if cmd(p) == '0E07':
            for i in range(W4(p, 0x2C)):
                r = 0x30 + i * RS
                if W4(p, r + 0x14) == HER: got.append((W4(p, r + 4), W4(p, r + 0x18), W4(p, r)))
    return got
def damage(kind, step, n=7):
    """{creature: damage of a hit that is not critical}, and how many results a swing had at most; few, or the creature is dead before the last part"""
    seen, most = {}, 0
    for _ in range(n):
        g = swing(kind, step); most = max(most, len(g))
        for d, f, st in g:
            if d and not st & 0x400000: seen.setdefault(f, set()).add(d)
    return {f: sorted(v) for f, v in seen.items()}, most
def percent(c, part):
    a, l = art(c), CODE[c]['level']; t, k = (l - 1) // 10, (l - 1) % 10; r = a['tiers'][t]; band = lambda b: b[0] + int((b[1] - b[0]) * k / 9 + .5); first = band(r['wiki_attack']) if 'wiki_attack' in r else r['attack'] + r['attack_growth'] * k
    if part == 1 or a['name'] not in PARTS_: return first
    x = PARTS_[a['name']][t][part - 2]; return first if x is None else band(x['wiki']) if 'wiki' in x else x['attack'] + x['growth'] * k
strong = {'01010600': 1.2}
def fight(c):
    name = CODE[c]['weapon_name']; blade = int(c[2:4], 16) < 14; res = {0: damage(2, 0x11)}; res.update({p: damage(3, (p + 1) << 4 | 1) for p in ((1, 2, 3) if blade else ())}); both = set.intersection(*[set(v[0]) for v in res.values()]); f = next(iter(both), None)
    if f is None: ok(name + ': no creature was hit by all', False, res); return
    d = {p: v[0][f][0] for p, v in res.items()}
    if not blade: ok('%s: a shot %d (its bullet %s)' % (name, d[0], CODE[c]['art_name']), d[0] > 0, res); return d[0]
    pc = {p: percent(c, p) * strong.get(c, 1) for p in (1, 2, 3)}; base = (d[1] - d[0]) * 5 / (pc[1] / 100 - 1); follows = {p: d[0] + base * (pc[p] / 100 - 1) * .2 for p in (2, 3)}
    ok('%s with %s %d: plain %d, parts %s (%s%%), one hit a swing' % (name, CODE[c]['art_name'], CODE[c]['level'], d[0], [d[p] for p in (1, 2, 3)], [round(pc[p]) for p in (1, 2, 3)]), max(v[1] for v in res.values()) == 1 and (d[1] > d[0] and all(abs(d[p] - follows[p]) <= 3.5 for p in (2, 3)) if ON else len(set(d.values())) == 1), (d, follows)); return d[0]
before = [(a['Name'], a['Exp']) for a in A.account()['Arts']]; fight(first)
for c in [x for x in mine if x != first][:1]:
    q = packet(1, 5, 0x4C); q[0x2C:0x30] = struct.pack('<I', NPC + 1); q[0x34], q[0x35], q[0x37] = mine[c][0], 1, 1; q[0x38:0x3C] = struct.pack('<I', mine[c][1]); take(C, .05); A.send(q); a, b = take(A, .6), take(C, .4); order = [cmd(p) for p in a if cmd(p) in ('0A01', '0105')]
    ok('she takes %s: its row comes before the weapon, to both games' % CODE[c]['weapon_name'], (order == ['0A01', '0105'] and rows(a) == [want(c)] and rows(b) == [want(c)]) if ON else (order == ['0105'] and not rows(a) and not rows(b)), (order, rows(a), rows(b))); fight(c)
time.sleep(3.6); ok('nobody learned from her arts', [(a['Name'], a['Exp']) for a in A.account()['Arts']] == before); print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
