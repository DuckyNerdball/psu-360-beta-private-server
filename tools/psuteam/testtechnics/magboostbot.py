"""A mag that strengthens (added 2026-12-27, Lobby.MagHelps). run.sh with BOT=magboostbot. usage: magboostbot.py <account> <host> <rows file> on | off
Form 33: Granarod with Shifta 25 on attack, Razonde on art. Her Shifta reaches the owner and a friend near her, not one far away; both games hear it; Razonde still hits creatures. off: built with technic_boosts 0: Shifta does nothing."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; m_ = open(TOP_ + '/tools/psuteam/testtechnics/magbot.py', encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(TOP_ + '/tools/psuteam/testtechnics/magbot.py'), 1)
m_ = m_.replace('"MagForm":12', '"MagForm":33').replace('[500,500,2500,0,45]', '[1100,1100,1100,3700,85]').replace('NPC = 46', 'NPC = 64'); exec(compile(m_[:m_.index("def swing(kind)")], 'magbot', 'exec')); ON = MODE == 'on'; W4 = lambda p, a: struct.unpack_from('<I', p, a)[0]
def swing(kind):
    """{game: {target: (its word, status)}} of what she did"""
    q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', NPC + 1); q[0x34] = kind; q[0x38] = 0x11; q[0x3C:0x48] = struct.pack('<3f', X, Y, Z); A.send(q); out = {}
    for P in ALL:
        got = out.setdefault('AC'[ALL.index(P)], {}); end = time.time() + .7
        while time.time() < end:
            try: p = P.rd(max(.01, end - time.time()))
            except (socket.timeout, TimeoutError): break
            if cmd(p) == '0E07':
                for i in range(W4(p, 0x2C)):
                    r = 0x30 + i * RS
                    if W4(p, r + 0x14) == HER: got[W4(p, r + 0x18)] = (W4(p, r + 0x38), W4(p, r + 0x34), W4(p, r + 4))
    time.sleep(.35); return out
walk(A, X, Y, Z); walk(C, X + 3000, Y, Z); time.sleep(.3); r = swing(2); ok('Shifta, the friend far away: %s' % r, (set(r['A']) == set(r['C']) == {A.id} and r['A'][A.id][0] & 0x80000 and r['A'][A.id][1] & 0x1000000) if ON else not r['A'] and not r['C'], r)
walk(C, X + 20, Y, Z); time.sleep(.3); r = swing(2); ok('both near: %s' % r, (set(r['A']) == set(r['C']) == {A.id, C.id} and all(v[0] & 0x80000 for g in r.values() for v in g.values())) if ON else not r['A'] and not r['C'], r)
r = [swing(3) for _ in range(4)]; ok('Razonde still hits creatures: %s' % r[-1], any(v[2] > 0 and k > 0x400 for g in r for k, v in g['A'].items()), r)
L = open(os.path.join(DATA, 'server.log'), encoding='utf-8', errors='replace').read(); ok('at her weapon\'s level: %s' % sorted({l.split(' is stronger: ')[1] for l in L.splitlines() if ' is stronger: ' in l}), ('80000 level 3' in L) == ON); print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
