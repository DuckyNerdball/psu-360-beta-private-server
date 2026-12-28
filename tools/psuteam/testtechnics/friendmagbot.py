"""A full party: three players who each bring a mag, in a mission with two areas (added 2026-12-27, server/Servers/LobbyFriendArts.cs). run.sh with BOT=friendmagbot. usage: friendmagbot.py <account> <host> <rows file> on
A: a rod with four technics and a mag with a blade; C: a saber with an art, a left-hand gun with a bullet, a mag with guns; D: a rifle with a bullet, a mag that casts. D arrives late, C changes the weapon, D goes home and comes back in the next area.
Each game's table of other characters' arts is played along as 821D8148, 821D9398 and 822372B0 keep it: five places, emptied as a place loads; whether every weapon in a hand has its row and its link, no more than five are ever asked for, none is anyone else's."""
import os, sys
TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; HERE_ = TOP_ + '/tools/psuteam/testaoti'; s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
exec(compile(s_[:s_.index("ROD, WAND = 0x7000")], 'rodbot', 'exec')); plain_rd = Player.rd; W4 = lambda p, a: struct.unpack_from('<I', p, a)[0]; TECH = {(r['family'] - 1) * 10 + r['kind'] + 1: r['name'] for r in sheet('photon_arts') if r['category'] == 'technic'}
def rd(P, *a): p = plain_rd(P, *a); game(P, bytes(p)); return p
rd.__defaults__ = plain_rd.__defaults__; Player.rd = rd
plain_recv = recv_packet
def recv_packet(s):
    while True:      # a keep-alive can come at any moment, in the middle of a login too
        p = plain_recv(s)
        if cmd(p) != '022D': return p
        s.sendall(packet(2, 0x2E, 60))
class Table:
    def __init__(t): t.rows, t.hands, t.most, t.lost, t.log = {}, {}, 0, [], []
T = {}
def game(P, p):
    """One game's own table, as its program keeps it"""
    t = T.setdefault(P, Table()); c = cmd(p)
    if c == '1005': t.party = bytes(p)
    if c in ('0205', '0208'): t.rows.clear(); t.hands.clear() if c == '0205' else None; t.log.append(c)
    elif c == '0A01':
        who, w, n = W4(p, 0x10), W4(p, 0x34), p[0x38]; t.log.append(('row', who, w, p[0x39], n))
        if who not in t.rows and len(t.rows) >= 5: t.lost.append((who, w)); return
        for k in range(n): t.rows.setdefault(who, {})[p[0x3C + k]] = (w, p[0x39])
        t.most = max(t.most, len(t.rows))
    elif c == '0105' and p[0x35] in (1, 2, 3):
        if p[0x36] in (2, 8): return      # a shield or a unit is in nobody's hand (8223D2C8)
        who, w = W4(p, 0x2C), W4(p, 0x38); has = any(v[0] == w for v in t.rows.get(who, {}).values()); h = t.hands.setdefault(who, {})
        if p[0x35] == 1: h[w] = has; t.log.append(('equip', who, w, has))
        elif p[0x35] == 3 and w in h: h[w] = has or h[w]; t.log.append(('link', who, w, has))
        elif p[0x35] == 2: h.pop(w, None)
def bring(P, form, stats):
    """The mag's form and stats in the account file, read at the next login; then her card is invited"""
    P.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', P.xuid + '.json'); s = open(path, encoding='utf-8-sig').read(); s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), s); s = re.sub(r'"MagForm":\d+', '"MagForm":%d' % form, s); s, n = re.subn(r'"MagStats":\[[^\]]*\]', '"MagStats":[%s]' % stats, s)
    assert n, 'no mag in the account'; open(path, 'w', encoding='utf-8').write(s); time.sleep(.5); login(P, False); P.say('/colony'); P.until('021B'); P.arrive(); time.sleep(.5); P.drain(.5)
    q = packet(0x10, 0x1B, 112); q[0x2C:0x30] = struct.pack('<I', 0x7E000000 | P.gid & 0xFFFFFF); P.send(q); P.until('1005'); P.drain(.3)
ROD, SABER, GUN, SWORD, RIFLE = 0x7000, 0x7100, 0x7101, 0x7102, 0x7200; order = lambda P, n: [a['Name'] for a in P.account()['Arts']].index(n); quiet = lambda *L: [P.drain(.4) for P in L]
A = make(1, [(ROD, 0x01180000, 1, 'Rod')], ['Foie', 'Barta', 'Zonde', 'Diga'], level=70); C = make(2, [(SABER, 0x01090000, 1, 'Saber'), (GUN, 0x01140000, 1, 'Handgun'), (SWORD, 0x01010000, 1, 'Sword')], ['Rising Strike', 'Burning Hit', 'Gravity Break'], level=70); D = make(3, [(RIFLE, 0x010E0000, 1, 'Rifle')], ['Burning Shot'], level=70); ALL = [A, C, D]
def ready(P, item, arts): item_action(P, slot(P, item), 1, item); P.drain(.3); [(item_action(P, slot(P, item), 3, item, order(P, n), b), P.drain(.3)) for b, n in enumerate(arts)]
ready(A, ROD, ['Foie', 'Barta', 'Zonde', 'Diga']); ready(C, SWORD, ['Gravity Break']); ready(C, SABER, ['Rising Strike']); ready(C, GUN, ['Burning Hit']); ready(D, RIFLE, ['Burning Shot']); time.sleep(3.6)
bring(A, 8, '2000,500,500,500,45'); bring(C, 10, '500,2000,500,500,45'); bring(D, 12, '500,500,2500,0,45'); NPC = {A: 42, C: 44, D: 46}; NAME_ = {A: 'A', C: 'C', D: 'D'}
HAND = {A: {ROD}, C: {SABER, GUN}, D: {RIFLE}}; view = lambda P: 0x7E000000 | P.gid & 0xFFFFFF
def call(P):
    """The mission's script calls the player's own mag"""
    q = packet(8, 0xC, 648); q[0x30:0x32] = struct.pack('<H', NPC[P]); P.send(q); P.until('100F'); P.drain(.6)
def settle(): time.sleep(3.8)      # the mags already there are shown to an arrival 3.5 seconds after (Lobby.ShowMagsTo)
def look(what, here, mags, loading=()):
    """Every game in the area: what it holds, and whether each weapon in a hand is ready to use its art"""
    quiet(*here); bad = []
    for P in here:
        t = T[P]; legit = {Q.gid for Q in (*here, *loading) if Q is not P} | {view(Q) for Q in mags if Q is not P} | ({NPC[P] + 1} if P in mags else set())
        if set(t.rows) - legit: bad.append((NAME_[P], 'a row of nobody here', [hex(x) for x in set(t.rows) - legit]))
        if P in mags and NPC[P] + 1 not in t.rows: bad.append((NAME_[P], 'own mag without a row'))
        for Q in here:
            if Q is P: continue
            for w in HAND[Q]:
                if not t.hands.get(Q.gid, {}).get(w): bad.append((NAME_[P], 'sees', NAME_[Q], hex(w), 'without its art', t.hands.get(Q.gid)))
            if Q in mags:
                h = t.hands.get(view(Q), {})
                if view(Q) not in t.rows or not h or not all(list(h.values())[-1:]): bad.append((NAME_[P], 'sees the mag of', NAME_[Q], 'without her art', h, view(Q) in t.rows))
        if t.lost: bad.append((NAME_[P], 'a row too many', t.lost))
    ok('%s: places filled %s' % (what, {NAME_[P]: len(T[P].rows) for P in here}), not bad, bad)
# the party
invite_all(A, [C, D]); quiet(*ALL); count = [T[P].party.count('Partner machine'.encode('utf-16le')) for P in ALL]; ok('three players and their three mags are one party', count == [3, 3, 3], count); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
[P.until('1015') for P in (C, D)]; warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); call(A); C.until('0236'); C.loaded(mission=True, member=True); call(C); settle(); look('two players with their mags, the third still loading', [A, C], [A, C], [D])
time.sleep(5); D.until('0236'); D.loaded(mission=True, member=True); settle(); look('the third arrives late, his mag not yet called', ALL, [A, C]); call(D); look('and with her', ALL, ALL)
item_action(C, slot(C, SWORD), 1, SWORD); HAND[C] = {SWORD}; look('C takes a sword in both hands', ALL, ALL)
q = packet(1, 5, 0x4C); bag = next(iter(T[A].hands.get(NPC[A] + 1, {}))); mine = [w for w in T[A].hands[NPC[A] + 1]]; item_action(C, slot(C, SABER), 1, SABER); item_action(C, slot(C, GUN), 1, GUN); HAND[C] = {SABER, GUN}; look('back to the saber and the gun', ALL, ALL)
rows0 = {P: len(T[P].log) for P in ALL}; [(lambda q: (q.__setitem__(slice(0x2C, 0x30), struct.pack('<I', P.gid)), q.__setitem__(0x34, 3), q.__setitem__(slice(0x38, 0x3C), struct.pack('<I', 0x21)), P.send(q)))(packet(1, 2, 92)) for P in ALL for _ in range(5)]; quiet(*ALL); ok('fifteen swings bring no row to anyone', all(not [x for x in T[P].log[rows0[P]:] if x[0] == 'row'] for P in ALL))
# one goes home, the others go on, he comes back in the next area
D.say('/colony'); D.until('021B'); D.arrive(); quiet(*ALL); gone = {NPC[D] + 1, D.gid, view(D)}
b2 = B[1]; entry = 0
for P in (A, C): warp(P, QUEST, b2['block'] - 1, int(b2['map'][8:12]), entry); P.loaded(mission=True); call(P)      # no creatures here: a member's game loads it as the leader's does (HasObjects)
settle(); look('the next area, two of them', [A, C], [A, C]); ok('   nothing left of the one who went', not any(gone & set(T[P].rows) for P in (A, C)))
warp(D, QUEST, b2['block'] - 1, int(b2['map'][8:12]), entry); D.loaded(mission=True); call(D); settle(); look('he comes back with his mag', ALL, ALL)
ok('never more than five places in any game: %s' % {NAME_[P]: T[P].most for P in ALL}, max(T[P].most for P in ALL) == 5 and not any(T[P].lost for P in ALL))
alive = []
for P in ALL:
    P.say('here'); 
    try: P.drain(.4); P.g.getpeername(); alive.append(NAME_[P])
    except OSError: pass
ok('all three are still connected', len(alive) == 3, alive); L = open(os.path.join(DATA, 'server.log'), encoding='utf-8', errors='replace').read().splitlines(); odd = [l for l in L if ' WARN ' in l or ' ERR' in l or 'xception' in l]; ok('the server log has no warning', not odd, odd[:3])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
