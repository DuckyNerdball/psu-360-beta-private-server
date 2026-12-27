"""Every photon art of the game known by one character (added 2026-12-26, sheets/arts_limit.json 255). The bag carries 36, the others follow in parts of 36 right behind it; a disk makes the 37th and every later one;
an art past the 36th place is linked, seen by a second player, gains experience and a level (one part goes, not all), and all are there after a new block and a new login. An old save with 38 shows them all.
run.sh starts it. usage: limitbot.py <account> <host> <rows file>"""
import os, sys
sys.argv.append('on'); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testailments/ailbot.py'; s_ = open(HERE_, encoding='utf-8').read()
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index('def make(n):')], 'ailbot', 'exec')); run(s_[s_.index('def note('):s_.index('def fresh(')], 'ailbot')
u_ = open(HERE + '/psuteam/testunused/unusedbot.py', encoding='utf-8').read(); run(u_[u_.index('ITEMS_AT, ITEM_SIZE'):u_.index("if MODE in ('fight'")], 'unusedbot')
ALL_ = sheet('photon_arts'); LAST = ['Grand Crusher', 'Vivi Dezza', 'Diga', 'Burning Shot'] if any(r['name'] == 'Diga' for r in ALL_) else ['Grand Crusher', 'Vivi Dezza']; FIRST = [r['name'] for r in ALL_ if r['name'] not in LAST]; N = len(ALL_)
said = lambda ps: ' | '.join(p[0x44:].decode('utf-16-le', 'ignore').split('\0')[0] for p in ps if cmd(p) == '0304'); arts = lambda P: [a['Name'] for a in P.account()['Arts']]; CODE_OF = {r['name']: r['code'][:6] for r in ALL_}
def word(p): v = U(p, 0x2C); return v & 0xFFFF, v >> 16 & 0xFF, v >> 24      # rows, first place, all
def whole(ps):
    """the list a game holds after these packets, by the rules of the patch: 0A0A's 36, then each part of 0A0B; and the order they came in"""
    L, n, order = {}, 0, []
    for p in ps:
        if cmd(p) == '0A0A': n = p[0x2D]; L = {i: p[0x2C + 0x24 + 8 * i + 4:0x2C + 0x24 + 8 * i + 7].hex() for i in range(n)}; order.append('bag')
        if cmd(p) == '0A06': order.append('ids')
        if cmd(p) == '0A0B':
            c, s, t = word(p); order.append((s, c)); L.update({s + i: p[0x30 + 0x38 * i + 4:0x30 + 0x38 * i + 7].hex() for i in range(c)}); n = t or n
            if len(p) < 0x30 + 36 * 0x38 and t: order.append('SHORT')
    return [L.get(i) for i in range(n)], order
def login_seen(P):
    """he logs in anew: every packet up to his ids"""
    P.g.close(); time.sleep(3.5); login(P, False); P.say('/colony'); P.until('021B'); P.send(packet(2, 0x1C, 44)); P.held = False; p, got = P.until('0236'); P.send(packet(8, 0x15, 44)); return got + [p] + P.until('0A06')[1] + P.drain(.8)
GUN = next(r for r in sheet('item_details') if r['item'].startswith('01140000')); SW, VI, RI = 0x7200, 0x7201, 0x7202
A = make(1, [(SW, 0x01010000, 1, 'Sword'), (VI, 0x010c0602, 1, 'Vish'), (RI, 0x01140000, 1, 'Rifle')] + [(0x7100 + i, int(next(r['disk'] for r in ALL_ if r['name'] == a), 16), 1, a) for i, a in enumerate(LAST)], FIRST); base = arts(A)
ok('all but %d arts known' % len(LAST), len(base) == N - len(LAST), len(base)); got = login_seen(A); L, order = whole(got); want = [CODE_OF[a] for a in arts(A)]
ok('login: the bag with 36, the parts behind it, then the ids', L == want and order[:1] == ['bag'] and order[-1] == 'ids' and all(c == 36 for s, c in order[1:-2]) and 'SHORT' not in order, order)
for i, a in enumerate(LAST):
    A.drain(.2); item_action(A, slot(A, 0x7100 + i), 7, 0x7100 + i, 0x24, 0); p, ps = A.until('0105'); ps += A.drain(1.2); time.sleep(3.6); at = len(base) + i; l = [q for q in ps if cmd(q) == '0A0B']
    ok('%s: learned as art %d, the answer names the place, one part follows' % (a, at + 1), arts(A) == base + LAST[:i + 1] and p[0x36] == at and len(l) == 1 and word(l[0]) == (at % 36 + 1, at // 36 * 36, at + 1), (p[0x36], [word(q) for q in l])); ok('   no question of room', '36' not in said(ps), said(ps))
ok('every art of the game: %d' % N, sorted(arts(A)) == sorted(r['name'] for r in ALL_)); index = arts(A); got = login_seen(A); L, order = whole(got); ok('all there at the next login', L == [CODE_OF[a] for a in index], (len(L), order))
C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]; A.g.close(); time.sleep(4)
path = os.path.join(DATA, 'accounts', A.xuid + '.json'); t_ = read_save(path); t_ = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), t_); need = next(r for r in ALL_ if r['name'] == 'Vivi Dezza')['exp']
t_ = re.sub(r'("Name":"Vivi Dezza","Level":1,"Exp":)0', lambda m: m[1] + str(need - 1), t_); write_save(path, t_); login(A, False); A.say('/colony'); A.until('021B'); A.arrive(); [P.drain(.5) for P in ALL]
invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
for P in ALL: P.id = P.lid(); P.drain(.3)
for wid, a in ((SW, 'Grand Crusher'), (VI, 'Vivi Dezza')):
    at = index.index(a); item_action(A, slot(A, wid), 1, wid); C.until('0105'); A.drain(.1); C.drain(.1); item_action(A, slot(A, wid), 3, wid, at, 0); mine = A.drain(.4); got = C.drain(.4)
    ok('%s, art %d, linked: the game is answered with the place, the second player told' % (a, at + 1), any(p[0x35] == 3 and p[0x36] == at for p in mine if cmd(p) == '0105') and any(p[0x35] == 3 and p[0x36] == at for p in got if cmd(p) == '0105'), [bytes(p)[0x2C:0x40].hex() for p in got if cmd(p) == '0105'])
    foe = list(FOE.values())[0 if wid == SW else 1]; s = packet(1, 2, 92); s[0x34] = 3; s[0x38:0x3C] = struct.pack('<I', 0x21); A.send(s); A.drain(.3); C.drain(.1); exp = lambda: next(x for x in A.account()['Arts'] if x['Name'] == a)
    before = exp(); ps = []
    for k in range(12):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', A.id, foe, wid | 0x20000000); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); q[0x64:0x74] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 0); A.send(q); ps += A.drain(.4)
        if any(cmd(p) == '0A0B' for p in ps): break
    l = [word(p) for p in ps if cmd(p) == '0A0B']; time.sleep(3.6); after = exp(); ok('   it gains experience: one part of the list goes, the one it stands in', (after['Exp'] > before['Exp'] or after['Level'] > before['Level']) and l and set(l) == {(N - 144 if at >= 144 else 36, at // 36 * 36, N)}, (before['Exp'], after['Exp'], after['Level'], l))
    if a == 'Vivi Dezza': row = next(p for p in ps if cmd(p) == '0A0B')[0x30 + 0x38 * (at % 36):]; ok('   and level 2, in the save and in the row the game gets', after['Level'] == 2 and row[7] == 1, (after['Level'], row[:8].hex()))
A.say('/colony'); A.until('021B'); A.send(packet(2, 0x1C, 44)); A.held = False; p, got = A.until('0236'); A.send(packet(8, 0x15, 44)); ps = got + [p] + A.until('0A06')[1]; L, order = whole(ps); ok('another place: the same list, the parts behind the bag', L == [CODE_OF[a] for a in index], (len(L), order))
# ---- an old save with 38
B2 = make(3, [(0x7800, 0x01090000, 1, 'Saber')], [r['name'] for r in ALL_[:38]]); got = login_seen(B2); L, order = whole(got); n = len(arts(B2)); ok('an old save with %d: all of them in the list' % n, len(L) == n > 36 and L == [CODE_OF[a] for a in arts(B2)], order); ok('   nothing is said of room', 'full' not in said(got), said(got))
print('ALL PASS' if all(checks) else '%d BAD of %d' % (checks.count(False), len(checks)))
