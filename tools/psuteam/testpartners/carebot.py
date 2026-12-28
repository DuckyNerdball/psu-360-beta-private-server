"""Partners invited by their cards in an ordinary mission, hurt, fallen and healed (added 2026-12-27; server/Servers/LobbyPartnerUp.cs, damage_rules partners_fall). testtechnics/run.sh with BOT=../testpartners/carebot. usage: carebot.py <account> <host> <rows file> on | off
One player with a rod (Resta, Giresta, Reverser) and medicine, Laia (25, a claw, a pike and a healing wand) and Lou (7) beside them; a second player who joins later. off: nothing hurts the partners, nothing heals them, as before."""
import os, sys
MODE = sys.argv[-1]; ON = MODE == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'; NM = ['Resta', 'Giresta', 'Reverser', 'Foie']
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = %r" % NM).replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (0x7100, 0x03010300, 9, 'Star Atomizer'), (0x7101, 0x03010700, 9, 'Moon Atomizer')]")
s_ = s_.replace("ALL = [A, C]\n", "ALL = [A, C]; cards(A)\n", 1).replace("invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]", "ALL = [A]; to_counter(A, M['counter'])").replace("C.until('1015'); ", "").replace("; C.until('0236'); C.loaded(mission=True, member=True)", "")
def cards(P):
    """Both cards in the save, then invited"""
    P.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', P.xuid + '.json'); s = read_save(path); s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), s); s, n = re.subn(r'"StoryCards":\[\]', '"StoryCards":[25,7]', s, 1)
    assert n, 'no place for the cards'; write_save(path, s); time.sleep(.5); login(P, False); P.say('/colony'); P.until('021B'); P.arrive(); time.sleep(.5); P.drain(.5)
    for npc in (25, 7): q = packet(0x10, 0x1B, 112); q[0x2C:0x30] = struct.pack('<I', 0x7D000000 | npc); P.send(q); P.until('1005'); P.drain(.3)
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); W4 = lambda p, a: struct.unpack_from('<I', p, a)[0]
def take(P, wait):
    out = []; end = time.time() + wait
    while time.time() < end:
        try: out.append(bytes(P.rd(max(.01, end - time.time()))))
        except (socket.timeout, TimeoutError): break
    return out
def call(npc):
    q = packet(8, 0xC, 648); q[0x30:0x32] = struct.pack('<H', npc); A.send(q); L = take(A, .5); p = next((p for p in L if cmd(p) == '100F'), None); return W4(p, 0x30) if p else None, L
def res(L): return [(W4(p, 0x30 + i * 0x68 + 0x14), W4(p, 0x30 + i * 0x68 + 0x18), W4(p, 0x30 + i * 0x68 + 4), W4(p, 0x30 + i * 0x68 + 0x34), W4(p, 0x30 + i * 0x68 + 0x3C)) for p in L if cmd(p) == '0E07' for i in range(W4(p, 0x2C))]      # who, on whom, how much, status, left
def report(P, who, on, word): q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', who, on, word); P.send(q); return [r for r in res(take(P, .12)) if r[1] == on]
told = lambda L, lid: [(W4(p, 0x30), W4(p, 0x38)) for p in L if cmd(p) == '0E09' and W4(p, 0x2C) == lid]
def ask(P, npc, lid, wait=.4): take(P, .02); q = packet(1, 0x10, 0x3C); struct.pack_into('<II', q, 0x2C, npc + 1, lid); q[0x34] = 4; P.send(q); return told(take(P, wait), lid)
def down_to(lid, most, n=3000):
    left = None
    for _ in range(n):
        for r in report(A, foe, lid, 1): left = r[4]
        if left is None: return None
        if left <= most: return left
    return left
LAIA, LA = call(25); LOU, LB = call(7); ok('both come in with their cards: objects %s and %s' % (LAIA, LOU), bool(LAIA and LOU))
X, Y, Z = next((e['x'], e['y'], e['z']) for e in R[NAME + ' - Enemies'] if e['block'] == 1)
def at(who, x, z): q = packet(5, 3, 100); q[0x2C:0x30] = struct.pack('<I', who); q[0x44:0x50] = struct.pack('<3f', x, Y, z); A.send(q); take(A, .05)
for g_ in (A.gid, 26, 8): at(g_, X, Z)
hit_ = [report(A, foe, LAIA, 1) for _ in range(6)]; ok('a creature strikes Laia: %s' % hit_[:3], any(h and h[0][2] > 0 for h in hit_) if ON else not any(hit_), hit_)
if not ON:
    ok('no answer to an ask to get up', ask(A, 25, LAIA) == []); print('PASS' if checks and all(checks) else 'FAIL', len(checks)); sys.exit()
FULL = next(h[0][4] + h[0][2] for h in hit_ if h)      # an answer may come too late to be read here: the first says it
left = down_to(LAIA, FULL // 2); L2 = down_to(LOU, 100000); item_action(A, slot(A, ROD), 1, ROD); A.drain(.2); link(ROD, NM)
stance(False); cast(0); r = report(A, A.id, LAIA, ROD); ok('the player\'s Resta on Laia, %s left: %s' % (left, r), bool(r) and r[0][2] > 0 and r[0][4] == min(FULL, left + r[0][2]))
def item(i): item_action(A, slot(A, i), 8, i, 0x3C); take(A, .2)
left = down_to(LAIA, FULL // 3); item(0x7100); r = report(A, A.id, LAIA, 0x7100); ok('a Star Atomizer on her: %s' % r, bool(r) and r[0][4] == FULL)
# her own wand: she heals Lou, herself and the player
wand = next(p for p in LA if cmd(p) == '0A04'); bagrow = [(i, W4(wand, 0xC0 + i * 0x24 + 4), wand[0xC0 + i * 0x24 + 8:][:4].hex()) for i in range(wand[0x2C])]; w = next(x for x in bagrow if x[2][2:4] in ('18', '19'))
q = packet(1, 5, 0x4C); q[0x2C:0x30] = struct.pack('<I', 26); q[0x34], q[0x35], q[0x37] = w[0], 1, 1; q[0x38:0x3C] = struct.pack('<I', w[1]); A.send(q); take(A, .4)
def swing(npc, x=0, wait=.5): q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', npc + 1); q[0x34] = 2; q[0x38] = 0x11; q[0x3C:0x48] = struct.pack('<3f', X + x, Y, Z); take(A, .02); A.send(q); return res(take(A, wait))
a, b = down_to(LAIA, FULL // 2), down_to(LOU, 60); c = down_to(A.id, 900); g = swing(25); by = {r[1]: r for r in g if r[0] == LAIA and r[2] > 0}; ok('Laia\'s Resta: herself %s, Lou %s, the player %s' % tuple(by.get(k, (0, 0, 0))[2] for k in (LAIA, LOU, A.id)), set(by) == {LAIA, LOU, A.id} and all(r[3] & 0x80000 for r in by.values()), (g, a, b, c))
at(8, X + 500, Z); down_to(LOU, 60); g = swing(25); ok('Lou 500 away: not healed', not any(r[1] == LOU for r in g), g); at(8, X, Z)
d = down_to(LOU, 0); ok('Lou falls', d == 0); g = swing(25); ok('her Resta raises nobody', not any(r[1] == LOU for r in g), g)
stance(False); cast(0); r = report(A, A.id, LOU, ROD); ok('nor does the player\'s: %s' % r, not r or r[0][2] == 0 and r[0][4] == 0); cast(1); r = report(A, A.id, LOU, ROD | 1 << 29); ok('his Giresta does: %s' % r, bool(r) and r[0][4] > 0 and bool(r[0][3] & 0x40000))
down_to(LOU, 0); item(0x7101); r = report(A, A.id, LOU, 0x7101); ok('and a Moon Atomizer: %s' % r, bool(r) and r[0][4] > 0 and bool(r[0][3] & 0x40000))
down_to(LAIA, 0); g = swing(25); ok('one who lies neither heals nor strikes', not any(r[0] == LAIA for r in g), g); r = ask(A, 25, LAIA); ok('asked for, she gets up: %s' % r, len(r) == 1 and r[0][0] == 0 and r[0][1] == FULL); r = ask(A, 25, LAIA); ok('and an ask for one who stands is told so: %s' % r, r == [(0, FULL)])
# a wandering ask from someone else's number, and from a game whose partners these are not
ok('an ask for somebody who isn\'t here', ask(A, 12, 77) == [])
# the player falls beside a fallen partner; the partner still gets up
down_to(LAIA, 0); down_to(A.id, 0); r = ask(A, 25, LAIA); ok('she gets up with the player on the ground too: %s' % r, len(r) == 1); stance(False)
# on into the next block with Laia on the ground and Lou hurt; the ask of the old block comes late; then the mission's end with both down
down_to(LAIA, 0); down_to(LOU, 700); hurt_ = report(A, foe, LOU, 1); two = sorted(R[NAME + ' - Blocks'], key=lambda b: b['block'])[1]; warp(A, QUEST, 1, int(two['map'][8:12]), 0); A.loaded(mission=True); take(A, .5)
L1, _ = call(25); t = told(take(A, 1.6), L1); ok('block 2: Laia comes in lying: %s' % t[:2], bool(t) and t[0] == (0x20000, 0)); O1, _ = call(7); t = told(take(A, 1.6), O1); ok('   Lou with what he had, %s: %s' % (hurt_, t[:2]), bool(t) and t[0][1] == hurt_[0][4]); r = ask(A, 25, L1); ok('   and she gets up: %s' % r, r == [(0, FULL)])
warp(A, QUEST, 0, int(sorted(R[NAME + ' - Blocks'], key=lambda b: b['block'])[0]['map'][8:12]), 1); A.loaded(mission=True); take(A, .5); LAIA, _ = call(25); LOU, _ = call(7); take(A, 1.2)
# the line is lost while both lie; back again and in a new mission they are well
down_to(LAIA, 0); down_to(LOU, 0); A.g.close(); time.sleep(4); login(A, False); A.say('/colony'); A.until('021B'); A.arrive(); take(A, 1); ok('the line lost with both on the ground, and back', True)
for npc in (25, 7): q = packet(0x10, 0x1B, 112); q[0x2C:0x30] = struct.pack('<I', 0x7D000000 | npc); A.send(q); A.until('1005'); take(A, .3)
to_counter(A, M['counter']); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q); A.until('0C02'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); take(A, .5)
LAIA, _ = call(25); t = told(take(A, 2.2), LAIA); ok('in a new mission she is well: %s' % t, bool(LAIA) and not t); r = report(A, foe, LAIA, 1); ok('   full health but for that blow: %s' % r, bool(r) and r[0][4] + r[0][2] == FULL)
print('PASS' if checks and all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
