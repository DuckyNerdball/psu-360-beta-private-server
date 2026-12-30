"""The airboard race on a practice server with one, two or three players (added 2026-12-28; server/Servers/LobbyRace.cs, tools/panther_blitz.py). The bots say where they are as a rider's game does, twice a second, along the ring at the speeds
given, and ask for their news as the mission's script does (0D04 number E1). Checked: the mission's file (stopwatch bit, two entries, the news routine), the fence that waits for the party and opens for all, the start, each
section, lap and difference, places, results, somebody who leaves while the others wait or race. Dev tool, never shipped.
usage: python -X utf8 tools/racebot.py <account json> <host> <mongo port> <database> single | party | leaver | cut"""
import json, math, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl      # noqa: E402
SRC, HOST, PORT, DB, HOW = sys.argv[1:6]; import panther_blitz as PB      # noqa: E402
QUEST = PB.QUEST + (0 if HOW == 'single' else 1); LAPS = 1 if HOW == 'single' else 3; FULL = 60 if HOW == 'single' else 180
rows_of = lambda f: json.load(open(os.path.join(HERE, '..', 'sheets', f + '.json'), encoding='utf-8'))['rows']; door = next(d for d in rows_of('doors') if d['counter'] == PB.COUNTER); lobby = next(z for z in rows_of('zones') if z['id'] == door['place'])
sys.argv = [sys.argv[0], SRC, HOST]; bot = open(os.path.join(HERE, 'partybot.py'), encoding='utf-8').read(); bot = bot[:bot.index('to_counter(a)\nto_counter(b)')]
for x, y in (('QUEST = 1000000', 'QUEST = %d' % QUEST), ("'<HHHI', 3, 4, 6, 0)", "'<HHHI', lobby['zone'], lobby['map'], door['entry'], PB.COUNTER)")): assert x in bot, x; bot = bot.replace(x, y)
import base64, socket      # noqa: E401, E402
exec(bot)
bad = []; FENCE = 48; KIND = ['none', 'section', 'faster', 'slower', 'behind', 'FINAL LAP', 'FINISH', 'over', 'waiting', 'place']
def ok(what, good, more=''): print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:700])); bad.extend([] if good else [what])
WAY = [(-330, -170), (-150, -230), (40, -270), (166, -438), (334, -570), (478, -738), (646, -894), (826, -990), (1114, -1182), (1306, -1314), (1390, -1518), (1342, -1830), (1174, -1974), (898, -2090), (694, -2080), (300, -2100), (-150, -2060), (-500, -2060), (-842, -2150), (-1070, -2334),
       (-1370, -2406), (-1646, -2394), (-1862, -2370), (-2080, -2230), (-2250, -2000), (-2150, -1700), (-2060, -1446), (-2090, -1182), (-2066, -978), (-1934, -762), (-1740, -500), (-1610, -282), (-1406, -90), (-1200, 130), (-950, 250), (-720, 160), (-560, -60), (-330, -170)]
CUM = [0]
for p, q in zip(WAY, WAY[1:]): CUM.append(CUM[-1] + math.dist(p, q))
def along(s):
    s %= CUM[-1]; i = max(k for k in range(len(WAY) - 1) if CUM[k] <= s); f = (s - CUM[i]) / (CUM[i + 1] - CUM[i]); return tuple(a + (b - a) * f for a, b in zip(WAY[i], WAY[i + 1]))
class Player:
    def __init__(s, g, name): s.g, s.name, s.got, s.news, s.flags, s.gone = g, name, [], [], [], False
    def send(s, p):
        try: s.g.sendall(p)
        except OSError: s.gone = True
    def start(s, pick=True):
        def first(want):
            while True:
                p = recv_packet(s.g); s.got.append(p)
                if cmd(p) == '022D': s.g.sendall(packet(2, 0x2E, 60))
                if cmd(p) == want: return p
        s.g.settimeout(15)
        if pick:
            q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); s.g.sendall(q); r = first('0C02')[0x2C]
            if r: return False
        q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', QUEST); q[0x30:0x36] = struct.pack('<HHH', 0xFFFF, 0xFFFF, 0xFFFF); s.g.sendall(q); first('0236'); threading.Thread(target=s.read, daemon=True).start(); return True
    def loaded(s): s.send(packet(8, 0x14, 44)); s.send(packet(8, 8, 48))
    def read(s):
        s.g.settimeout(None)
        try:
            while True:
                p = recv_packet(s.g); c = cmd(p)
                if c == '022D': s.send(packet(2, 0x2E, 60))
                if c == '1205': f, v = struct.unpack('<II', p[0x2C:0x34]); s.flags.append((time.time(), f, v)); f == 250 and v == 0 and s.ask()
                if c == '0D04':
                    n = struct.unpack('<i', p[ANS:ANS + 4])[0]
                    if n > 0: s.news.append((time.time(), KIND[n & 15], n >> 4 & 8191, n >> 17)); s.ask()
                if c == '0C09' and p[0x2C] == 0: s.begun = time.time()
                s.got.append(p)
        except (OSError, SystemExit): s.gone = True
    def ask(s): q = packet(0xD, 4, ASK['size']); struct.pack_into('<BB', q, ASK['Kind'], 3, 1); struct.pack_into('<H', q, ASK['Id'], 0xE1); s.send(q)
    def at(s, x, z): q = packet(0xF, 3, 0x54); struct.pack_into('<I', q, 0x2C, s.board); struct.pack_into('<3f', q, 0x30, x, 0., z); struct.pack_into('<B', q, 0x50, 2); s.send(q)
    def on(s, n): s.board = 0xEF0 + n; q = packet(0xF, 2, 0x38); struct.pack_into('<II', q, 0x2C, s.lid, s.board); s.send(q)
    def results(s, phase): return [p for p in s.got if cmd(p) == '0C09' and p[0x2C] == phase]
ASK = dict(size=72, Kind=0x3C, Op=0x3D, Id=0x40); ANS = 0x44
def news(p, t0=0): return [(k, a, b) if k == 'place' else (k, a, b) for t, k, a, b in p.news if t >= t0]
def run(players, starts, speeds, seconds, step=.25, stop=None):
    """everybody along the ring from where they stand, units a second each; a dict of what each has ridden"""
    t0 = time.time(); s = dict(starts)
    while time.time() - t0 < seconds and not (stop and stop()):
        time.sleep(step); now = time.time()
        for p in players: s[p] = starts[p] + speeds[p] * (now - t0); p.at(*along(s[p]))
    return s
a.settimeout(15); A, B = Player(a, 'PARTYA'), Player(b, 'PARTYB'); A.lid, B.lid = 0, 1; LAP = CUM[-1]; mark = time.time()
if HOW == 'single':
    to_counter(a); ok('two in a party are refused the single player mode', not A.start()); b.close(); time.sleep(1.5); a.settimeout(.5)
    try:
        while True: recv_packet(a)
    except OSError: pass
    ok('alone, it starts', A.start()); quest = next(p for p in reversed(A.got) if cmd(p) == '020E'); P = [A]
else:
    to_counter(a); to_counter(b); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); a.sendall(q)
    ok('the leader starts the party mode', A.start(pick=False)); quest = next(p for p in reversed(A.got) if cmd(p) == '020E'); P = [A, B]
def files(p, at): c = nbl.part(bytes(p[at:])); return {f['name']: c['body'][f['pos']:f['pos'] + f['size']] for f in c['files']}, c
F, c = files(quest, 0x30); y = F['quest.ynr']; f0 = next(f for f in c['files'] if f['name'] == 'quest.ynr')['pos']; root = struct.unpack('>I', y[8:12])[0]; root = root - f0 if root >= len(y) else root
ok('the mission file switches the stopwatch on (root +34 bit 11)', struct.unpack('>I', y[root + 0x34:root + 0x38])[0] >> 11 & 1 == 1, y[root:root + 0x40].hex()); ok('its result window says Final Time', 'Final Time'.encode('utf-16-le') in F['text_result.bin'] or 'Final Time'.encode('utf-16-be') in F['text_result.bin'])
open(os.environ.get('RACE_QUEST', os.devnull), 'wb').write(bytes(quest[0x30:])); zone = next(p for p in reversed(A.got) if cmd(p) == '020F'); open(os.environ.get('RACE_ZONE', os.devnull), 'wb').write(bytes(zone[0x34:]))
A.loaded(); time.sleep(1); fence = lambda p: [v for t, f, v in p.flags if f == FENCE]
if HOW != 'single':
    ok('one of two is here: they are told to wait, the fence stays shut', news(A)[:1] == [('waiting', 0, 0)] and not fence(A) and not A.results(0), (news(A), fence(A)))
    if HOW == 'leaver': b.close(); time.sleep(6); ok('the other never comes: it starts without them', fence(A) == [0] and len(A.results(0)) == 1, (fence(A), len(A.results(0)))); P = [A]
    else: B.start(pick=False); B.loaded()
time.sleep(3)
for p in P: ok('%s: the fence opens, the trial starts once' % p.name, fence(p)[-1:] == [0] and len(p.results(0)) == 1, (fence(p), [q[0x2C:0x34].hex() for q in p.results(0)]))
begin = time.time()
for n, p in enumerate(P): p.on(n)
SP = {A: 700., B: 560.}; S0 = {p: 0. for p in P}
if HOW == 'cut':
    s = run(P, S0, SP, 12); b.close(); time.sleep(.5); s = run([A], {A: s[A]}, SP, 60, stop=lambda: any(k == 'FINISH' for k, *_ in news(A))); time.sleep(8)
    ok('B is cut off, A finishes and has the result', any(k == 'FINISH' for k, *_ in news(A)) and len(A.results(1)) == 1, news(A))
else:
    need = lambda: all(any(k == 'FINISH' for k, *_ in news(p)) for p in P); run(P, S0, SP, 100, stop=need); time.sleep(9)
    for p in P:
        n = news(p, begin); v = SP[p]; line = lambda x: x / v; L = CUM[1] * .78; want = []      # by the speed: the three sections' lengths
        sec = [k for k in n if k[0] in ('section', 'faster', 'slower')]; ok('%s: %d sections timed' % (p.name, 3 * LAPS), len(sec) == 3 * LAPS, n)
        one = LAP / v; stood = begin - p.begun; got = [sum(x[1] for x in sec[3 * l:3 * l + 3]) for l in range(LAPS)]; ok('%s: the laps are as long as they were ridden (%.1f s): %s' % (p.name, one, got), all(abs(g - one - (stood if i == 0 else 0)) < 3.5 for i, g in enumerate(got)), sec)
        ok('%s: the last lap is called, the finish told' % p.name, [k for k, *_ in n].count('FINAL LAP') == (LAPS > 1) and [k for k, *_ in n].count('FINISH') == 1, n)
        r = p.results(1); ok('%s: one result' % p.name, len(r) == 1, len(r))
        if r: secs, party, ind, rank = struct.unpack('<I', r[0][0x30:0x34])[0], *struct.unpack('<II', r[0][0x38:0x40]), r[0][0x34]; pts = max(0, min(1000, 1000 - max(0, secs - FULL) * 10)); ok('%s: %d s, %d points, rank %s' % (p.name, secs, party, 'CBAS'[rank]), abs(secs - LAPS * one - stood) < 5 and party == ind == pts and rank == (0 if pts <= 399 else 1 if pts <= 699 else 2 if pts <= 999 else 3), r[0][0x2C:0x60].hex())
    if len(P) == 2:
        ok('both hear the places, 1 for A, 2 for B', [k[2] for k in news(A) if k[0] == 'place'] == [1, 2] == [k[2] for k in news(B) if k[0] == 'place'], (news(A), news(B))); ok('B hears how far behind they are, the race is over for both', any(k[0] == 'behind' for k in news(B)) and not any(k[0] == 'behind' for k in news(A)) and all(news(p)[-1][0] == 'over' for p in P), news(B))
q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', lobby['quest']); q[0x30:0x36] = struct.pack('<HHH', lobby['zone'], lobby['map'], 0); A.got.clear(); A.send(q); time.sleep(3); at = [struct.unpack('<II', p[0x30:0x38]) for p in A.got if cmd(p) == '0205']; ok('out through the cave: the Dagora Branch', at == [(lobby['zone'], lobby['map'])] and not A.gone, at)
print('PASS' if not bad else 'FAIL', HOW, bad, flush=True); os._exit(bool(bad))
