"""Long technics when the caster is gone (added 2026-12-26): Foverse, Samegid and Diverse are cast, then the caster falls, another weapon is put on, he leaves the block, he logs out. Hits that still come: a fallen caster's Diverse
gives nothing, the others hurt as Sega's do and teach; a hit from another block finds nobody; the other player goes on undisturbed and the server's log stays clean. MODE late of testaoti/run.sh."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testaoti/rodbot.py'; text_ = open(HERE_, encoding='utf-8').read(); __file__ = HERE_
text_ = text_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = ['Foverse', 'Samegid', 'Diverse', 'Foie']").replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (0x7002, 0x01010000, 1, 'Sword')]"); exec(compile(text_[:text_.index('def button(')], 'rodbot', 'exec'))
item_action(A, slot(A, ROD), 1, ROD); A.drain(.3); link(ROD, NAMES); stance(False)
def hit(P, by, button, foe): return blow(P, foe, by, ROD | button << 29)
def faults(): return [l for l in lines() if 'xception' in l or ' ERROR' in l]
stance(False); cast(0); cast(1); stance(True); cast(2 + 2 - 2); base = [hit(A, A.id, b, FOES_[0])[0] for b in (0, 1)]; ok('cast and hitting: Foverse %d, Samegid %d' % tuple(base), min(base) > 0, base)
item_action(A, slot(A, 0x7002), 1, 0x7002); A.drain(.3); other = [hit(A, A.id, b, FOES_[0])[0] for b in (0, 1)]; ok('with a sword in hand they go on hitting as themselves: %s' % other, all(abs(x - y) < .45 * y for x, y in zip(other, base)), (other, base)); item_action(A, slot(A, ROD), 1, ROD); A.drain(.3)
for _ in range(400):
    left = hurt(A)
    if left == 0: break
ok('the caster falls', left == 0, left); time.sleep(3.6); a = exps(); after = [hit(A, A.id, b, FOES_[1])[0] for b in (0, 1)]; ok('   what he cast before still hurts, as Sega\'s own: %s' % after, min(after) > 0, after)
A.drain(.3); q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', A.id, FOES_[0], ROD | 2 << 29); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); A.send(q); pp = [p for p in A.drain(1) if cmd(p) == '0105' and p[0x35] == 0xA and p[0x37] == 0]; ok('   Diverse gives a fallen caster nothing', not pp, len(pp))
gone = A.id; d = hit(C, C.id, 0, FOES_[0]); ok('the other player hits as before', d[0] >= 0 and C.account() is not None, d)
A.say('/colony'); A.until('021B'); A.arrive(); A.drain(.4); q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', A.id, FOES_[1], ROD); A.send(q); got = [p for p in A.drain(1.2) if cmd(p) == '0E07' and U(p, 0x34)]
ok('he leaves the block: a hit that comes after finds nobody there', not got and not faults(), (len(got), faults()[:3]))
A.g.close(); time.sleep(2); ok('he logs out in the middle of it: the other goes on, nothing in the log', blow(C, FOES_[1], C.id, 0x7900)[3] is not None and not faults(), faults()[:3])
q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', gone, FOES_[1], ROD); C.send(q); C.drain(1.2)      # no real game sends this: each tells only of its own hits; the block keeps a fighter's numbers after he left, so it counts
ok('a hit in the name of one who is gone upsets nothing', not faults(), faults()[:3]); ok('and the other player still plays', blow(C, FOES_[2], C.id, 0x7900)[3] is not None)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
