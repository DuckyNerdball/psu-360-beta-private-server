"""Rare missions against a running test server (added 2026-12-29; server/Data/RareMissions.cs). Six players at level 70 at the Linear Line's counter.
usage: MELTY_NET_DIR=<server's folder> python -X utf8 tools/rarebot.py <account json> <host> <what>
  always   rare_mission_percent = 100: the list, asking for it directly, C to S2, parties of two and of six, somebody late, out and in again, through both blocks and the last door, told once each
  never    the feature off (0): Unsafe Passage stays, Plant Recovery is in the list and can be taken; nobody is told anything
  count N  the sheet's own chance: N starts one after the other
  clear    a party of two beats it, block by block, and is paid: run against 100 and against 0, the results have to be the same
  down     back to the lobby when down, and into the same run again (100)
  drops N  N runs a rank as a party of two, everything beaten and broken: what falls, and a friend picks it up (100: the rare lists; 0: the plain ones)
  chain    two that always turn into each other; ranks: the rare one goes up to A only (both by rarecase.sh)
  dump     what a game is sent, into dump.json, to compare two servers
  far      PSU_TEST_RARE_MAPS=1, 100: everybody counts as another PC; without the launcher's word nobody is taken, with it they are"""
import os, sys, tempfile, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); WHAT = sys.argv[3]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 0
bot = open(os.path.join(HERE, 'sixbot.py'), encoding='utf-8').read()
run, tail = bot[:bot.index('# ---------- parties in the city')], bot[bot.index('# ---------- missions as a party of six'):bot.index('def heal_round(')]
from mission_drops import Mongo      # noqa: E402
again = 'for P in players:\n    login(P, False)'; assert run.count(again) == 1      # the missions need the database, and it would win over the files changed here
run = run.replace(again, "Mongo('127.0.0.1', 49709).delete(os.environ.get('DB', 'PSUCopyRare'), 'PSU', [P.xuid for P in players])\n" + again)
assert run.count("        c = cmd(p)\n        if c == '022D':") == 1; run = run.replace("        c = cmd(p)\n        if c == '022D':", "        c = cmd(p); HAD.setdefault(self.name, []).append(p)\n        if c == '022D':")
assert run.count('time.sleep(4)\n') == 1; run = run.replace('time.sleep(4)\n', 'time.sleep(9)\n')      # six saves into the database take longer
run = run.replace('MAX_MESETA = 99999999', 'MAX_MESETA = 5000')      # room for what a mission pays
HAD = {}; exec(run); exec(tail)
bad = []
def ok(what, good, more=''): print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:600])); bad.extend([] if good else [what])
UP, PR = 1000000, 1070000; RANKS = ['C', 'B', 'A', 'S', 'S2']; NAME = 'Plant Recovery'.encode('utf-16-le'); FLAG = 251; ROUTINE = b'_flag251_on'; WORDS = 'Rare mission found!'
Z2, END = (1, 7035), (1100000, 3, 4, 0)      # the rare one's second block; Guardians Colony 4, where its last door leads
u32 = lambda p, at: struct.unpack('<I', p[at:at + 4])[0]
def at_counter(P):
    q = packet(8, 0x11, 60); q[0x2C] = 1; q[0x2E:0x38] = struct.pack('<HHHI', 3, 4, 6, 0); P.send(q); P.until('0236'); P.loaded(); P.send(packet(0xC, 5, 48)); p, got = P.until('0C06'); return p, got
def ask(P, quest):
    """0C01; (the answer, the quest the game was given)"""
    q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', quest); P.send(q); p, got = P.until('0C02'); return p[0x2C], next((u32(x, 0x2C) for x in got if cmd(x) == '1015'), None)
def given(P, more=0):
    """the mission they were given; more: seconds to wait for another. A leader who left one by /colony still has it, and a member who comes to the counter gets that one first"""
    P.until('1015'); P.drain(more) if more else None; return u32([p for p in HAD[P.name] if cmd(p) == '1015'][-1], 0x2C)
def go_in(P, quest, member=False):
    if not member:
        q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', quest); q[0x30:0x36] = b'\xFF' * 6; P.send(q)
    HAD[P.name] = []; P.until('0236'); P.loaded(mission=True, member=member); return HAD[P.name]
def told(P, wait=3.2):
    """what the flag was set to, off (1) then on (0) means the routine runs"""
    return [u32(p, 0x30) for p in P.drain(wait) if cmd(p) == '1205' and u32(p, 0x2C) == FLAG]
casino = open(os.path.join(HERE, 'casinobot.py'), encoding="utf-8").read(); import nbl      # noqa: E401, E402
exec(casino[casino.index('def files(p):'):casino.index('def texts(b):')])      # unpacks a place's script as the game does
def sega():
    import gzip; d = json.loads(gzip.open(STORY).read()); r = next(x for x in d['routines'] if x['n'] == 'cw_Se_Play_Jingle_Event'); w = base64.b64decode(r['w']); return list(struct.unpack('>%dI' % (len(w) // 4), w)), {a: b for a, b in r['l']}
STORY = next(os.path.join(d, f) for d, _, fs in os.walk(os.path.join(HERE, '..')) for f in fs if f == 'StoryScripts.gz' and '\\bin\\' not in d and '\\obj\\' not in d)
def routine(got):
    """whether the block's script has the news, word for word what it should be"""
    p = next((p for p in reversed(got) if cmd(p) == '020F'), None)
    if p is None: return False
    F = files(p)
    if 'script.bin' not in F: return False
    R = script(F['script.bin']); name = next((n for n in R if n.endswith('_flag251_on')), None)
    if name is None: return False
    b = F['text.bin']; n = (struct.unpack_from('<I', b, 12)[0] - 12) // 4; T = [b[o:].decode('utf-16-le', 'ignore').split('\0')[0] for o in struct.unpack_from('<%dI' % n, b, 12)]
    words, links = R[name]; at = T.index(WORDS); head = [2, 0, 2, 0, 2, 0, 2, at, 2, 0, 0x61, 130, 2, 98]; want, names = sega(); mine = [0xFFFFFFFF if i in links else w for i, w in enumerate(words)]
    want = [0xFFFFFFFF if i in names else w for i, w in enumerate(want)]
    if not (mine == head + want and {i - len(head): n for i, n in links.items()} == names and 'wait.frame_sync' in R): print('   routine:', [hex(x) for x in mine], links, 'Sega:', [hex(x) for x in want], names); return False
    return True
def colony(ps):
    for P in ps: P.say('/colony'); P.until('021B'); P.arrive()
def place(P): lines = re.findall(r':%d entered (.+?) as player (\d+) of (\d+)' % P.port, log_since(0)); return lines[-1]
def out(ps):
    for P in ps: leave(P)
    colony(ps); settle(ps)
A, B, C, D, E, F = players
if WHAT == 'always':
    pack, _ = at_counter(A); ok('the list has Unsafe Passage and not Plant Recovery', 'Unsafe Passage'.encode('utf-16-le') in pack and NAME not in pack and struct.pack('<I', PR) not in pack)
    for k, r in enumerate(RANKS): a, q = ask(A, PR + k); ok('asked for directly, Plant Recovery %s is refused' % r, a != 0 and q is None, (a, q))
    for k, r in enumerate(RANKS):
        a, q = ask(A, UP + k); got = go_in(A, UP + k); ok('Unsafe Passage %s is Plant Recovery %s' % (r, r), (a, q) == (0, PR + k), (a, q)); w = told(A)
        ok('   its block carries the words, and the game is told once', routine(got) and w == [1, 0], (routine(got), w)); ok('   it stands in the Ship', place(A)[0] == 'Ship', place(A)); colony([A]); r == 'S2' or at_counter(A)
    for ps in ([A, B], players):
        invite_all(A, ps[1:]); check_party(players, [ps])
        for P in ps: at_counter(P)
        mark = os.path.getsize(LOG); a, q = ask(A, UP); qs = [given(P, .3) for P in ps[1:]]; go_in(A, UP); gots = [list(go_in(P, UP, True)) for P in ps[1:]]
        ok('a party of %d: everybody gets Plant Recovery' % len(ps), q == PR and qs == [PR] * len(qs), (q, qs)); where = [place(P) for P in ps]
        ok('   in one copy of it', {w[0] for w in where} == {'Ship'} and sorted(int(w[1]) for w in where) == list(range(len(ps))), where); ok('   one roll for all', log_since(mark).count('rare missions: Unsafe Passage C is') == 1)
        w = [told(P, 3.2 if P is A else .3) for P in ps]; ok('   each hears it once', w == [[1, 0]] * len(ps), w); ok('   the routine is in every member\'s block', all(routine(g) for g in gots))
        if len(ps) == 2:
            invite_all(A, [C]); at_counter(C); q = given(C); got = go_in(C, UP, True); ok('somebody who joins later comes into the same', q == PR and place(C)[0] == 'Ship' and place(C)[1] == '2', (q, place(C))); ok('   and hears it, the others not again', told(C) == [1, 0] and told(A, .5) == [] and told(B, .5) == [])
            B.send(packet(0xC, 0x0E, 44)); B.until('0236'); at_counter(B); q = given(B); B.until('0236'); B.loaded(mission=True, member=True); ok('B leaves and comes back: the same run, not announced again', q == PR and place(B)[0] == 'Ship' and told(B) == [], (q, place(B))); ps = [A, B, C]
        zone, mp = Z2
        for i, P in enumerate(ps): warp(P, PR, zone, mp, 0); P.loaded(mission=True, member=i > 0)
        ok('   on into its second block, together', len({place(P)[0] for P in ps}) == 1 and told(A, 2.5) == [], [place(P) for P in ps])
        mark = os.path.getsize(LOG)
        for i, P in enumerate(ps): warp(P, *END); P.loaded(member=i > 0)
        t = log_since(mark); ok('   out of its last door: finished for everybody, as Plant Recovery C, in Guardians Colony', t.count('finished Plant Recovery C') == len(ps) and 'finished Unsafe' not in t, [l for l in t.splitlines() if 'INFO' in l][:8]); out(ps)
    ids = [[x['Id'] for x in P.account()['Items']] for P in players]; ok('the bags are whole', all(len(i) == len(set(i)) for i in ids))
    at_counter(A); ask(A, UP); go_in(A, UP); out([A]); at_counter(A); a, q = ask(A, UP + 1); ok('left and started again, it rolls anew', (a, q) == (0, PR + 1))
elif WHAT == 'never':
    pack, _ = at_counter(A); ok('the list has both again', 'Unsafe Passage'.encode('utf-16-le') in pack and NAME in pack)
    for k, r in enumerate(RANKS): a, q = ask(A, UP + k); ok('Unsafe Passage %s stays Unsafe Passage' % r, (a, q) == (0, UP + k), (a, q))
    got = list(go_in(A, UP + 4)); ok('   no words, no flag', not routine(got) and told(A) == []); colony([A]); at_counter(A); a, q = ask(A, PR); got = go_in(A, PR); ok('Plant Recovery is taken at the counter as before, without words', (a, q) == (0, PR) and not routine(got) and told(A) == [], (a, q))
elif WHAT == 'clear':
    # the same mission beaten, come to by luck (100) or taken at the counter (0): the end has to be the same
    invite_all(A, [B]); at_counter(A); at_counter(B); pack = HAD[A.name][-1]; pick = PR if NAME in pack else UP; pick += 1; a, q = ask(A, pick); given(B, .3); go_in(A, pick); go_in(B, pick, True); ok('in Plant Recovery B', q == PR + 1, q)
    def strike(P, target):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x38 + 0xC:0x38 + 0x18] = struct.pack('<III', P.lid(), target, 0); q[0x38 + 0x2C:0x38 + 0x38] = struct.pack('<fff', 160, 0, 1000); P.send(q)
        try: return u32(P.until('0E07', 1)[0], 0x64)
        except (socket.timeout, TimeoutError): return 0
    def beat(ids):
        dead = 0
        for t in ids:
            for _ in range(200):
                if strike(A, t) & 0x20000: dead += 1; break
        return dead
    n = beat([0x401 + g * 10 + i for g in range(3) for i in range(3)]); ok('the nine of block 1 fall', n == 9, n)
    for i, P in enumerate((A, B)): warp(P, PR, *Z2, 0); P.loaded(mission=True, member=i > 0)
    n = beat([0x401]); ok('and the one of block 2', n == 1, n); A.drain(4); B.drain(1)
    for P in (A, B):
        e = [p for p in HAD[P.name] if cmd(p) == '0C09']; ok('%s gets one result' % P, len(e) == 1, len(e))
        if e: p = e[0]; b = p[0x34:]; print('   END', P, 'rank', 'CBAS'[b[0]], 'share', b[1], 'points', struct.unpack('<H', b[0x5F6:0x5F8])[0], 'Meseta', u32(b, 0x8C), 'time', u32(p, 0x30))
    mark = os.path.getsize(LOG)
    for i, P in enumerate((A, B)): warp(P, *END); P.loaded(member=i > 0)
    ok('and both are home, finished', log_since(mark).count('finished Plant Recovery B') == 2)
    time.sleep(6); print('   SAVED', [(P.name, P.account()['Meseta'], len(P.account()['Items'])) for P in (A, B)])
elif WHAT == 'drops':
    # a party of two through N runs a rank: everything that falls is of the list that belongs there (by luck: rare_drops.json; at the counter, with the chance at 0: the mission's own), and a friend picks some of it up
    SH = json.load(open(SHEETS + 'rare_drops.json', encoding='utf-8'))['rows']; EXTRA = {'07072100'} | {x['item'] for x in json.load(open(SHEETS + 'unused_weapons.json', encoding='utf-8'))['drops'] if x['from'] in ('pannon', 'seed-vance', 'bel-pannon', 'seed-vitace')}; invite_all(A, [B]); at_counter(A); lucky = NAME not in HAD[A.name][-1]; got = 0
    # 07072100, Art Flowers: a Pannon's extra throw in every mission (unused_weapons.json)
    def strike(target):
        for _ in range(400):
            q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x38 + 0xC:0x38 + 0x18] = struct.pack('<III', A.lid(), target, 0); q[0x38 + 0x2C:0x38 + 0x38] = struct.pack('<fff', 160, 0, 1000); A.send(q)
            try:
                if u32(A.until('0E07', 1)[0], 0x64) & 0x20000: return 1
            except (socket.timeout, TimeoutError): pass
        return 0
    for k, r in enumerate(RANKS):
        want = {x['item'] for x in SH if x['rank'] == r} | EXTRA; fell = []; down = 0
        for _ in range(N):
            colony([A, B]) if (k or _) else None; at_counter(A) if (k or _) else None; at_counter(B); pick = (UP if lucky else PR) + k; ask(A, pick); given(B, .3); go_in(A, pick); go_in(B, pick, True); HAD[A.name] = []; HAD[B.name] = []
            down += sum(strike(0x401 + g * 10 + i) for g in range(3) for i in range(3)) + sum(strike(0x41E + i) for i in range(8)); A.drain(.6); B.drain(.6); one = [p for p in HAD[B.name] if cmd(p) == '0A02']; fell += one
            for p in [p for p in one if p[0x78] in (1, 2, 8)][:1]:
                q = packet(1, 6, 92); q[0x35] = 6; q[0x3C:0x5C] = p[0x74:0x94]; B.send(q); x, _g = B.until('0106'); got += x[0x36] != 3 and x[0x3C:0x40] == p[0x74:0x78]
            for i, P in enumerate((A, B)): warp(P, PR, *Z2, 0); P.loaded(mission=True, member=i > 0)
            HAD[B.name] = []; down += strike(0x401); A.drain(.6); B.drain(.6); fell += [p for p in HAD[B.name] if cmd(p) == '0A02']
        codes_ = [p[0x78:0x7C].hex() for p in fell]; codes_ = ['12000000' if c[:2] == '12' else c for c in codes_]; stray = [c for c in codes_ if c not in want]; good = sum(c[:2] in ('01', '02', '08') for c in codes_)
        names = [p[0x2E:0x5C].decode('utf-16-le').split('\0')[0] for p in fell]; print('    %s: %d down, %d things fell, %d of them gear:' % (r, down, len(fell), good), ', '.join(names[:14]))
        if lucky: ok('%s: all of the rare list' % r, down == 18 * N and not stray and good >= 3 * N, (down, stray[:5], good))
        else: ok('%s: at the counter the rare list stays away' % r, down == 18 * N and good <= 2 * N, (down, good))
    ok('B picked up what fell', got >= (N if lucky else 0) * 3, got); time.sleep(6); c = [x['Id'] for x in B.account()['Items']]; ok('and has it saved, each once', len(c) == len(set(c)) and (not lucky or len(c) > 6), len(c))
elif WHAT == 'count':
    at_counter(A); n = 0
    for _ in range(N): a, q = ask(A, UP); assert a == 0; n += q == PR
    want, spread = N * .1, 4 * (N * .1 * .9) ** .5; print('%d of %d, %.2f %%' % (n, N, 100 * n / N)); ok('about 10 in 100', abs(n - want) < spread)
elif WHAT == 'down':
    at_counter(A); ask(A, UP); go_in(A, UP); told(A); q = packet(1, 0x10, 60); struct.pack_into('<I', q, 0x2C, A.gid); q[0x34] = 8; A.send(q); A.until('021B'); A.arrive()      # the downed window's Yes
    at_counter(A); mark = os.path.getsize(LOG); a, q = ask(A, UP); go_in(A, UP); t = log_since(mark); ok('back to the lobby when down, Unsafe Passage picked again: the same rare run', (a, q) == (0, PR) and 'goes back into Plant Recovery C' in t and 'becomes' not in t and ' is Plant Recovery' not in t, (a, q)); ok('   not announced again', told(A) == [])
elif WHAT == 'chain':
    at_counter(A)      # each turns into the other, always: one step and no more
    for k in range(5): got = (ask(A, UP + k), ask(A, PR + k)); ok('one step each way at ' + RANKS[k], got == ((0, PR + k), (0, UP + k)), got)
elif WHAT == 'ranks':
    at_counter(A); got = [ask(A, UP + k)[1] - k for k in range(5)]; ok('up to A it comes, at S and S2 never', got == [PR] * 3 + [UP] * 2, got)
elif WHAT == 'dump':
    # what a game gets at the counter, at the start and in each block, to hold beside another server's (an older one, or one with the chance at 0)
    import hashlib; out_ = {}
    def keep(name, got, want):
        for c in want:
            for i, p in enumerate(x for x in got if cmd(x) == c): out_['%s %s %d' % (name, c, i)] = (len(p), hashlib.sha1(bytes(p[0x2C:])).hexdigest()[:12], bytes(p[0x2C:]).hex() if len(p) < 7000 else '')
    HAD[A.name] = []; at_counter(A)
    for quest in (UP, PR):
        for k in range(5):
            HAD[A.name] = []; at_counter(A); keep('%d counter' % (quest + k), HAD[A.name], ['0C06']); HAD[A.name] = []; ask(A, quest + k); keep(str(quest + k), HAD[A.name], ['1020', '1015', '0C02'])
            go_in(A, quest + k); keep(str(quest + k), HAD[A.name], ['020E', '020F', '0210', '1202']); colony([A])
    json.dump(out_, open(os.path.join(DATA, 'dump.json'), 'w'), indent=0); print(len(out_), 'messages kept')
elif WHAT == 'far':
    url = 'http://127.0.0.1:%s/psu/content' % os.environ['PSU_API_PORT']; get = lambda u: urllib.request.urlopen(u, timeout=10).read().decode(); at_counter(A)
    a, q = ask(A, UP); ok('a PC that has said nothing plays the mission it picked', (a, q) == (0, UP), (a, q)); maps = json.loads(get(url)).get('rare_maps'); ok('the host names the maps', maps == ['xf_sn_sn7005_00', 'xf_sn_sn7035_00'], maps)
    get(url + '?have_maps=' + maps[0]); ok('one map of two is not enough', ask(A, UP) == (0, UP)); get(url + '?have_maps=' + ','.join(maps + ['../x', 'xf_sn_sn1200_00'])); ok('with both it can come', ask(A, UP) == (0, PR))
    go_in(A, UP); get(url + '?have_maps='); invite_all(A, [B]); at_counter(B); said = B.drain(3); ok('a friend without the maps is not taken in after it, and is told', not any(cmd(p) == '1015' for p in said) and 'may not follow' in log_since(0), [cmd(p) for p in said])
print('PASS' if not bad else 'FAIL', bad)
for P in players: P.g.close()
sys.exit(bool(bad))
