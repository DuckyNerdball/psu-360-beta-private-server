"""A player's own health from block to block, a party of two (added 2026-12-27; server/Servers/LobbyOwnHealth.cs, damage_rules own_health). testtechnics/run.sh with BOT=../testhealth/ownbot. usage: ownbot.py <account> <host> <rows file> on | off
A has a rod (Resta, Giresta) and medicine, C a saber and two Scape Dolls; Card Check has two blocks. Each arrival is played as the game does it, and what it hears of its own character then must be what the server has. off: full in every block."""
import os, sys
MODE = sys.argv[-1]; ON = MODE == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'; NM = ['Resta', 'Giresta', 'Reverser', 'Foie']
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = %r" % NM).replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (0x7100, 0x03010000, 9, 'Monomate')]").replace("(0x7900, 0x01090000, 1, 'Saber')", "(0x7900, 0x01090000, 1, 'Saber'), (0x7901, 0x03010900, 2, 'Scape Doll')")
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); W4 = lambda p, a: struct.unpack_from('<I', p, a)[0]
def take(P, wait):
    out = []; end = time.time() + wait
    while time.time() < end:
        try: out.append(bytes(P.rd(max(.01, end - time.time()))))
        except (socket.timeout, TimeoutError): break
    return out
def res(L): return [(W4(p, 0x30 + i * 0x68 + 0x14), W4(p, 0x30 + i * 0x68 + 0x18), W4(p, 0x30 + i * 0x68 + 4), W4(p, 0x30 + i * 0x68 + 0x34), W4(p, 0x30 + i * 0x68 + 0x3C)) for p in L if cmd(p) == '0E07' for i in range(W4(p, 0x2C))]      # who, on whom, how much, status, left
def report(P, who, on, word=1, wait=.12): q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', who, on, word); P.send(q); return [r for r in res(take(P, wait)) if r[0] == who and r[1] == on and any(r[2:])]
ailed = lambda L, lid: [(W4(p, 0x30), W4(p, 0x34), W4(p, 0x38)) for p in L if cmd(p) == '0E09' and W4(p, 0x2C) == lid]      # status, ailments, health
told = lambda L, lid: [(a, 0, b) for a, w, b in ailed(L, lid)]      # what the creatures here lower is left out
AT = {}
def striker(P):
    """a creature of the block they stand in that hurts them"""
    n = AT.get(P, 1)
    if n == 1: return foe
    if n not in AT:
        for k in list(range(0x401, 0x440)):
            if any(r[2] for _ in range(4) for r in report(P, k, P.id, 1, .05)): AT[n] = k; break
        else: fail('no creature hurts anybody in block %d' % n)
    return AT[n]
def down_to(P, most):
    left, by = None, striker(P)
    for _ in range(4000):
        for r in report(P, by, P.id, 1, .06): left = r[4]
        if left is not None and left <= most: return left
    fail('not hurt enough')
def struck(P):
    """one blow that hurts: its answer"""
    by = striker(P)
    for _ in range(60):
        r = report(P, by, P.id)
        if r and r[0][2]: return r
    fail('nothing hurts them')
BL = sorted(R[NAME + ' - Blocks'], key=lambda b: b['block']); MAPS = [int(b['map'][8:12]) for b in BL]
def go(P, n, entry=0, between=None, wait=1.6):
    """Into block n as the game does it; what it hears of itself once it says it has loaded: [(status, ailments, health)]"""
    q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', QUEST, n - 1, MAPS[n - 1], entry); P.send(q); early = P.until('0236')[1]; P.id = P.lid()
    if between: between(P)
    P.send(packet(8, 0x14, 44)); L = [bytes(x) for x in P.until('1202')[1]] + take(P, wait); P.heard = L; AT[P] = n; return told(L, P.id)
def ask(P, kind, wait=.4): q = packet(1, 0x10, 0x3C); struct.pack_into('<II', q, 0x2C, P.gid, P.id); q[0x34] = kind; P.send(q); return take(P, wait)
window = lambda L: any(cmd(p) == '0111' and p[0x34] == 3 for p in L)
FULL = struck(A)[0]; FULL = FULL[4] + FULL[2]; print('   A full', FULL)
x = down_to(A, 800); t = go(A, 2); y = struck(A)
if not ON:
    ok('block 2: health is full, and nothing else is told (an ailment that is gone may be): %s %s' % (t, y), all(v == (0, 0, FULL) for v in t) and bool(y) and y[0][4] > FULL - 200); t = go(A, 1, 1); ok('and back: %s' % t, all(v == (0, 0, FULL) for v in t)); print('PASS' if checks and all(checks) else 'FAIL', len(checks)); sys.exit()
ok('A comes into block 2 with the %d left: %s' % (x, t[:2]), bool(t) and all(v == (0, 0, x) for v in t)); ok('   and the next blow counts from there: %s' % y, bool(y) and y[0][4] < x)      # looking for a creature that hurts took some already

x = y[0][4]; t = go(A, 1, 1); ok('back into block 1: %s' % t[:2], bool(t) and all(v == (0, 0, x) for v in t)); t2 = told(take(C, .5), A.id); ok('   C, who stayed there, hears it too: %s' % t2[:2], any(v[2] == x for v in t2))
c = down_to(C, 900); z = go(A, 2); t = go(C, 2); ok('C follows with %d: %s' % (c, t[:2]), bool(t) and t[-1] == (0, 0, c)); ok('   and hears how A is: %s' % told(C.heard, A.id)[:2], any(v[2] == x for v in told(C.heard, A.id)))
# medicine, a friend's Resta, straight after arriving
item_action(A, slot(A, 0x7100), 8, 0x7100, 0x3C); take(A, .2); r = report(A, A.id, A.id, 0x7100); ok('a Monomate right after arriving: %s' % r, bool(r) and r[0][2] > 0 and r[0][4] == x + r[0][2])
item_action(A, slot(A, ROD), 1, ROD); A.drain(.2); link(ROD, NM); stance(False); cast(0); r = report(A, A.id, C.id, ROD); ok('A\'s Resta on C right after arriving: %s' % r, bool(r) and r[0][4] == c + r[0][2] > c)
# an ailment goes along and runs on
word = 0
for k in range(400):
    f = 0x401 + k % 6; report(A, f, A.id, 1 + k % 5, .05)
    if k % 25 == 24:
        w = [v[1] for v in ailed(take(A, 1.1), A.id)]
        if w and w[-1]: word = w[-1]; break
        if struck(A)[0][4] < 300: cast(0); [report(A, A.id, A.id, ROD) for _ in range(3)]
if word: go(A, 1, 1, wait=2.6); t = ailed(A.heard, A.id); ok('an ailment goes along: %X before, then %s' % (word, t), any(v[1] & word for v in t))
else: print('   no ailment took in 400 blows: not played')
go(A, 2)
# down, and carried along: lies, is asked, a friend raises
down_to(A, 0); t = go(A, 1, 1); ok('down at the change: A comes in lying: %s' % t[:2], bool(t) and all(v == (0x20000, 0, 0) for v in t)); L = ask(A, 7); ok('   and is asked whether to go back to the lobby', window(L))
q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34] = 2; q[0x38] = 0x11; take(A, .1); [A.send(q) for _ in range(5)]; t = told(take(A, .6), A.id); ok('   a game that has A standing and striking is told, once: %s' % t, t == [(0x20000, 0, 0)])
t = go(C, 1, 1); ok('   C hears that A lies: %s' % told(C.heard, A.id)[:2], (0x20000, 0, 0) in told(C.heard, A.id)); link(ROD, NM) if False else None
# a fall while the block loads: the game is told once it is there
A.say('/colony'); A.until('021B'); A.arrive(); take(A, .5); to_counter(A, M['counter']); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q); A.until('0C02'); q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.send(q); A.until('0236'); A.id = A.lid(); A.send(packet(8, 0x14, 44)); L = [bytes(x) for x in A.until('1202')[1]] + take(A, 1.5); t = told(L, A.id)
ok('to the city and back into the mission C is in: full: %s' % t[:2], bool(t) and all(v == (0, 0, FULL) for v in t))
def hits(P):
    for _ in range(300):
        q = bytearray(0x38 + 0x50 * 20); struct.pack_into('<I', q, 0, len(q)); q[4] = 0xE; q[6] = 2; struct.pack_into('<I', q, 0x2C, 20)
        for i in range(20): struct.pack_into('<III', q, 0x38 + i * 0x50 + 0xC, AT.get(2, 0x401), P.id, 1)
        P.send(q)
        if any(r[4] == 0 and r[3] & 0x20000 for r in res(take(P, .05)) if r[1] == P.id): return
t = go(A, 2, between=hits); ok('struck down while the block loads: %s' % t[:2], bool(t) and all(v == (0x20000, 0, 0) for v in t)); ok('   and asked', window(ask(A, 7)))
# the menu after a fall: back to the lobby, and into the same mission again
q = packet(1, 0x10, 0x3C); struct.pack_into('<II', q, 0x2C, A.gid, A.id); q[0x34] = 8; A.send(q); A.until('021B'); A.arrive(); t = told(take(A, 1.5), A.id); ok('Yes: in the lobby nobody lies: %s' % t, all(not v[0] & 0x20000 for v in t))
to_counter(A, M['counter']); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q); A.until('0C02'); q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.send(q); A.until('0236'); A.id = A.lid(); A.send(packet(8, 0x14, 44)); t = told([bytes(x) for x in A.until('1202')[1]] + take(A, 1.5), A.id); ok('   and back into the mission: full: %s' % t[:2], bool(t) and all(v == (0, 0, FULL) for v in t))
# their game has them on the ground, the server not
L = ask(A, 7); ok('a game that has A lying though A stands: told so, no question: %s' % told(L, A.id), (0, 0, FULL) in told(L, A.id) and set(told(L, A.id)) == {(0, 0, FULL)} and not window(L))
# C falls, goes on before the Doll is asked for: it raises C in the next block
down_to(C, 0); t = go(C, 2); ok('C comes in lying: %s' % t[:1], bool(t) and t[0] == (0x20000, 0, 0)); L = ask(C, 7); t = told(L, C.id); ok('   and the Scape Doll raises C there: %s' % t, any(v[0] == 0 and v[2] > 0 for v in t) and not window(L)); full_c = t[-1][2] if t else 0
# the line lost while down, and a new login into the running mission
down_to(A, 0); A.g.close(); time.sleep(4); login(A, False); A.say('/colony'); A.until('021B'); A.arrive(); t = told(take(A, 1), A.id); ok('the line lost while down, a new login: nobody lies: %s' % t, all(not v[0] & 0x20000 for v in t))
to_counter(A, M['counter']); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q); A.until('0C02'); q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.send(q); A.until('0236'); A.id = A.lid(); A.send(packet(8, 0x14, 44)); t = told([bytes(x) for x in A.until('1202')[1]] + take(A, 1.5), A.id); ok('   a mission after it: full: %s' % t[:2], bool(t) and all(v == (0, 0, FULL) for v in t))
a = json.dumps(A.account()); ok('nothing of it is written into the save', 'Health' not in a.replace('RoomHealth', ''))
print('PASS' if checks and all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
