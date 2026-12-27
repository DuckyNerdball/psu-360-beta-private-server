"""A mag that heals (added 2026-12-27, Lobby.MagHelps). run.sh with BOT=maghealbot. usage: maghealbot.py <account> <host> <rows file> on | off
Form 12: Granarod, Foie and Rafoie, and with the second pair up Gifoie and Resta 15. Her Resta reaches the owner and a friend near her if they are hurt, nobody whole, fallen or far away; her stance picks the pair. off: built with
heals_count 0: it heals nobody."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; m_ = open(TOP_ + '/tools/psuteam/testtechnics/magboostbot.py', encoding='utf-8').read(); m_ = m_.replace('os.path.abspath(__file__)', repr(TOP_ + '/tools/psuteam/testtechnics/magboostbot.py'), 1)
m_ = m_.replace("""m_ = m_.replace('"MagForm":12', '"MagForm":33').replace('[500,500,2500,0,45]', '[1100,1100,1100,3700,85]').replace('NPC = 46', 'NPC = 64'); """, ''); exec(compile(m_[:m_.index("walk(A, X, Y, Z); walk(C")], 'magboostbot', 'exec')); ON = MODE == 'on'; foe = FOE['fullyen-curtz']
def her_stance(two): q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', NPC + 1); q[0x34:0x38] = struct.pack('<I', 2 if two else 0); A.send(q); A.drain(.1)
def hurt_(P, most):
    for k in range(4000):
        d, st, word, left = blow(P, P.id, foe, 0)
        if left <= most: return left
heals_ = lambda r: {t: v[2] for t, v in r['A'].items() if t < 0x400 and v[2]}
walk(A, X, Y, Z); walk(C, X + 20, Y, Z); time.sleep(.3); hurt_(A, 800); hurt_(C, 800); her_stance(False); r = swing(3); ok('first pair, art button: Rafoie, it hits a creature and heals nobody: %s' % r['A'], not heals_(r) and any(t > 0x400 and v[2] for t, v in r['A'].items()), r)
her_stance(True); r = swing(3); h = heals_(r); ok('second pair: Resta heals both by %s; the friend\'s game hears the same' % h, (set(h) == {A.id, C.id} and all(150 < v < 700 for v in h.values()) and r['A'] == r['C']) if ON else not h, r)
r = swing(2); ok('second pair, attack button: Gifoie on a creature: %s' % r['A'], not heals_(r) and any(t > 0x400 and v[2] for t, v in r['A'].items()), r)
walk(C, X + 3000, Y, Z); time.sleep(.3); hurt_(C, 700); hurt_(A, 700); h = heals_(swing(3)); ok('a friend far away gets nothing: %s' % h, set(h) == {A.id} if ON else not h)
if ON:
    for _ in range(9): h = heals_(swing(3))
    ok('whole again: nothing to heal: %s' % h, not h); walk(C, X + 20, Y, Z); time.sleep(.3); hurt_(C, 0); r = swing(3); ok('Resta leaves the fallen lying: %s' % heals_(r), not heals_(r))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
