"""A mag that casts, beside her owner in a mission (added 2026-12-26). run.sh with BOT=magbot. usage: magbot.py <account> <host> <rows file> on | off
A partner machine of form 12 (Granarod with Foie on attack and Rafoie on art, level 25 on her weapon) and stats of level 35: her swings beside a creature hit with each technic's own percent at level 25, never miss, two players see the same.
off: built with technics_count 0: one damage for both."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
s_ = s_.replace("ALL = [A, C]\n", "ALL = [A, C]; bring(A)\n", 1)
def bring(P):
    """The account file with the mag's form and stats, read at the next login; then her card is invited"""
    P.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', P.xuid + '.json'); s = read_save(path); s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), s); s = re.sub(r'"MagForm":\d+', '"MagForm":12', s); s, n = re.subn(r'"MagStats":\[[^\]]*\]', '"MagStats":[500,500,2500,0,45]', s)
    assert n, 'no mag in the account'; write_save(path, s); time.sleep(.5); login(P, False); P.say('/colony'); P.until('021B'); P.arrive(); time.sleep(.5); P.drain(.5)
    q = packet(0x10, 0x1B, 112); q[0x2C:0x30] = struct.pack('<I', 0x7E000000 | P.gid & 0xFFFFFF); P.send(q); P.until('1005'); P.drain(.3)
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); ON = MODE == 'on'
PC = {r['name']: r['tiers'] for r in sheet('photon_arts')}; NPC = 46; q = packet(8, 0xC, 648); q[0x30:0x32] = struct.pack('<H', NPC); A.send(q); p = A.until('100F')[0]; HER = struct.unpack_from('<I', p, 0x30)[0]; A.drain(.5); C.drain(.3)
e = next(x for x in R[NAME + ' - Enemies'] if x['block'] == 1); X, Y, Z = e['x'], e['y'], e['z']; RS = 0x68; print('   mag object', HER, 'creatures at', X, Z)
def swing(kind):
    q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', NPC + 1); q[0x34] = kind; q[0x3C:0x48] = struct.pack('<3f', X, Y, Z); A.send(q); out = []
    for P in ALL:
        end = time.time() + .7; got = None
        while time.time() < end and got is None:
            try: p = P.rd(max(.01, end - time.time()))
            except (socket.timeout, TimeoutError): break
            if cmd(p) == '0E07':
                for i in range(struct.unpack_from('<I', p, 0x2C)[0]):
                    r = 0x30 + i * RS
                    if struct.unpack_from('<I', p, r + 0x14)[0] == HER: got = (struct.unpack_from('<I', p, r + 4)[0], struct.unpack_from('<I', p, r + 0x18)[0], struct.unpack_from('<I', p, r)[0])
        out.append(got)
    time.sleep(.5); return out
GOT = {}
for kind, name in ((2, 'Foie'), (3, 'Rafoie')): GOT[name] = [swing(kind) for _ in range(45)]
hit = {n: [a for a, c in v if a] for n, v in GOT.items()}; same = [(a, c) for v in GOT.values() for a, c in v if a and a[:2] != (c or ())[:2]]; print('  ', {n: sorted({(x[1], x[0]) for x in v})[:40] for n, v in hit.items()})
ok('she hits a creature with nearly every swing (%d and %d of 45), and the other player sees the same' % tuple(len(v) for v in hit.values()), all(len(v) > 35 for v in hit.values()) and not same, same[:3])
foe = max({x[1] for v in hit.values() for x in v}, key=lambda f: min(sum(x[1] == f for x in v) for v in hit.values())); d = {n: sorted(x[0] for x in v if x[1] == foe) for n, v in hit.items()}; pc = lambda n: PC[n][2]['attack'] + 4 * PC[n][2]['attack_growth']
mid = {n: (lambda h: h[len(h) // 2] if h else 0)([x for x in v if x]) for n, v in d.items()}
if ON:
    SHEET = json.load(open(TOP_ + '/sheets/technic_hits.json', encoding='utf-8')); who = next(k for k, v in FOE.items() if v == foe); row = next(r for r in sheet('enemies') if r['id'] == who); rate = next(r['rate'] for r in SHEET['rows'] if r['kind'] == row['kind']); mst = int(SHEET['levels'][109] * rate); tp = {n: (mid[n] * 5 + mst) * 100 / pc(n) for n in mid}
    ok('on %s: Foie %d (%d%%), Rafoie %d (%d%%): the same TP behind both, %.0f and %.0f' % (who, mid['Foie'], pc('Foie'), mid['Rafoie'], pc('Rafoie'), *tp.values()), abs(tp['Foie'] - tp['Rafoie']) < 40 and mid['Rafoie'] > mid['Foie'] and all(min(v) > 0 for v in d.values()), (d, tp))
else: ok('one damage for both, %s, and some miss' % mid, mid['Foie'] == mid['Rafoie'] > 0 and any(0 in v for v in d.values()), d)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
