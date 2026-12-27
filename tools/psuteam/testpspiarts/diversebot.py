"""Diverse with two players (added 2026-12-26, server/Servers/LobbyPspiTechnics.cs): the PP go to the caster alone, once for each enemy his game reports, as many at a beat as the row says, never above the weapon's full PP;
no damage, no status, no health lost; a dead creature and the other player give nothing; it learns; the weapon's own rise of PP waits meanwhile; another weapon in hand doesn't matter. MODE diverse of testaoti/run.sh."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testaoti/rodbot.py'; text_ = open(HERE_, encoding='utf-8').read(); __file__ = HERE_
text_ = text_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = ['Diverse', 'Foie']").replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (0x7002, 0x01010000, 1, 'Sword')]"); exec(compile(text_[:text_.index('def button(')], 'rodbot', 'exec'))
ROW = next(r for r in json.load(open(HERE + '/../sheets/pspi_technics.json', encoding='utf-8'))['rows'] if r['name'] == 'Diverse')['tiers'][0]; POWER, EVERY, MANY = ROW['attack'], ROW['plus1'] / 30, ROW['targets']; FULL = lambda: next(x for x in A.account()['Items'] if x['Id'] == ROD)
def hits(foes, button=0):
    """a hit on each, as the game sends it: [(damage, flags, status, health)] and the PP the two players hear of"""
    out, heard = [], []
    for on in foes:
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', A.id, on, ROD | button << 29); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); q[0x64:0x74] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 0); A.send(q)
        while True:
            p, ps = A.until('0E07'); heard += ps
            if U(p, 0x44) == A.id and U(p, 0x48) == on: out.append((U(p, 0x34), U(p, 0x64), U(p, 0x68), U(p, 0x6C))); break
    got = lambda ps: [(p[0x37], U(p, 0x38), U(p, 0x3C)) for p in ps if cmd(p) == '0105' and p[0x35] == 0xA]; return out, got(heard + A.drain(.3)), got(C.drain(.05))
used = lambda: (time.sleep(3.4), FULL()['PpUsed'])[1]
item_action(A, slot(A, ROD), 1, ROD); A.drain(.3); link(ROD, NAMES); stance(False)
for _ in range(14): cast(1); A.drain(.05)      # some PP gone
A.drain(.3); C.drain(.3); before = used(); ok('the rod has PP to gain (%d used)' % before, before > 3 * POWER, before); A.drain(.2); C.drain(.2)
foe = FOES_[0]; heard = blow_state = None; out, mine, his = hits([foe]); ok('one beat, one creature: no damage, no flags of a hurt or a miss, and the caster gets %d PP as an addition' % POWER, out[0][0] == 0 and out[0][1] & 0x11 == 0 and mine == [(0, ROD, POWER)], (out, mine)); ok('   the other player hears of no PP', his == [], his)
time.sleep(EVERY); out, mine, his = hits(FOES_[:3]); ok('three creatures in one beat: only %d gives' % MANY, len([m for m in mine if m[0] == 0]) == MANY and all(o[0] == 0 for o in out), (out, mine))
time.sleep(EVERY); out, mine, his = hits([C.id]); ok('the other player gives nothing and loses nothing', not [m for m in mine if m[0] == 0] and out[0][0] == 0, (out, mine))
time.sleep(EVERY); a = exps(); start = time.time(); given = 0; own = []
for _ in range(4):
    out, mine, his = hits([foe]); given += sum(m[2] for m in mine if m[0] == 0); own += [m for m in mine if m[0] == 8]; time.sleep(max(0, EVERY - .45))
ok('four beats give four times', given == 4 * POWER, given); ok('   and no total of the rod\'s own rise comes in between', not own, own); time.sleep(3.6); z = exps(); ok('   it learns from them, Foie does not', z['Diverse'] > a['Diverse'] and z['Foie'] == a['Foie'], (a, z))
item_action(A, slot(A, 0x7002), 1, 0x7002); A.drain(.4); out, mine, his = hits([foe]); ok('with a sword in hand meanwhile: still Diverse, still the rod', out[0][0] == 0 and mine == [(0, ROD, POWER)], (out, mine)); item_action(A, slot(A, ROD), 1, ROD); A.drain(.4)
for _ in range(20): hits([foe]); time.sleep(EVERY - .4)
ok('never above full: the server counts 0 used in the end', used() == 0, FULL()['PpUsed'])
weak = min(FOES_, key=lambda f: blow(A, f, A.id, ROD | 1 << 29)[3]); left = 1; n = 0
while left and n < 1500: d, st, w, left = blow(A, weak, A.id, ROD | 1 << 29); n += 1
if not left:
    for _ in range(6): cast(1)
    time.sleep(EVERY); A.drain(.3); out, mine, his = hits([weak]); ok('a dead creature gives nothing', not [m for m in mine if m[0] == 0], (out, mine))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
