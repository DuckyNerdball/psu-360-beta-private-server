"""The spaceport gates and their planet select screen, played by three practice players (added 2026-12-27; sheets/planet_select.json). run.sh starts it.
travelbot.py accounts <tester json> <folder>: their characters, each in front of a gate; travelbot.py on | off <server.log> <accounts folder>.
on: each gate, every choice, Go back, the same trip asked twice, a choice that isn't there, a party whose members pick for themselves, somebody who leaves the game at the screen. off: the exits as before."""
import base64, copy, json, os, socket, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../..'); import nbl
SHEETS = os.path.dirname(os.path.abspath(__file__)) + '/../../../sheets/'; sheet = lambda n: json.load(open(SHEETS + n + '.json', encoding='utf-8'))
T = sheet('planet_select'); MAPS = {r['id']: r for r in sheet('zones')['rows']}; EXITS = {r['id']: r for r in sheet('exits')['rows']}; PORT = T['spaceport']; GATES = {g['id']: g for g in T['gates']}
XUID = lambda n: 'feedfacecafe07%02d' % n; NAMES = ['ANNA', 'BERT', 'CARL']
if sys.argv[1] == 'accounts':
    c = json.load(open(sys.argv[2], encoding='utf-8'))['Characters'][0]
    for n, g in enumerate(('colony-parum', 'colony-parum', 'colony-parum')):
        b = bytearray(base64.b64decode(c['Block'])); b[:0x40] = NAMES[n].encode('utf-16-le').ljust(0x40, b'\0'); x = dict(copy.deepcopy(c), Name=NAMES[n], Block=base64.b64encode(bytes(b)).decode(), Map='colony-4', LastFieldMap='colony-4')
        open('%s/%s.json' % (sys.argv[3], XUID(n)), 'w').write(json.dumps({'Xuid': XUID(n), 'Gamertag': NAMES[n], 'Characters': [x]}).replace('/Date(', '\\/Date(').replace(')/"', ')\\/"'))
    raise SystemExit
MODE, LOG, ACCOUNTS = sys.argv[1:4]; OUT = os.environ.get('OUT'); checks = []
def ok(what, good, more=''): checks.append(bool(good)); print(('ok   ' if good else 'FAIL ') + what + ('' if good else ': %r' % (more,)))
def exact(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c: raise SystemExit('connection closed')
        b += c
    return b
def rd(s):
    h = exact(s, 8); p = h + exact(s, struct.unpack('<I', h[:4])[0] - 8)
    if (p[4], p[5]) == (0xB, 3):      # a large packet in pieces: how long it is, where the piece belongs
        whole = struct.unpack('<I', p[8:12])[0]; b = p[16:]
        while len(b) < whole: h = exact(s, 8); q = h + exact(s, struct.unpack('<I', h[:4])[0] - 8); b += q[16:]
        return b[:whole]
    return p
cmd = lambda p: '%02X%02X' % (p[4], p[5])
def packet(cat, sub, size, chan=2): p = bytearray(size); p[0:4] = struct.pack('<I', size); p[4], p[5], p[6] = cat, sub, chan; return p
class Player:
    def __init__(P, n): P.n = n; P.login()
    def login(P):
        s = socket.create_connection(('127.0.0.1', int(os.environ['PSU_LOGIN_PORT'])), 5); rd(s); q = packet(2, 0x19, 100); q[0x2C:0x3D] = ('X' + XUID(P.n)).encode(); s.sendall(q); P.gid, key = struct.unpack('<II', rd(s)[0x2C:0x34]); s.close()
        P.g = g = socket.create_connection(('127.0.0.1', int(os.environ['PSU_GAME_PORT'])), 5); g.settimeout(12); rd(g); q = packet(2, 0x0D, 60); q[0x2C:0x34] = struct.pack('<II', P.gid, key); g.sendall(q); rd(g)
        q = packet(2, 0x0B, 52); q[49] = 1; g.sendall(q); P.until('0201', '010D', '0A0A'); P.ready()
    def until(P, *want):
        P.got = getattr(P, 'got', [])
        while True:
            p = rd(P.g); P.got.append(p)
            if cmd(p) == '022D': P.g.sendall(packet(2, 0x2E, 60))
            if cmd(p) in want: return p
    def place(P):      # everything the load screen waits for, up to 0236
        P.got = []; P.until('0236'); f = {cmd(p): p for p in P.got}; P.f = f; load = f['0205']; P.at = struct.unpack('<III', load[0x30:0x3C]); P.quest = quest(f['020E']) if '020E' in f else P.quest; return (P.quest,) + P.at[:2]
    def ready(P): P.g.sendall(packet(2, 0x1C, 44)); return P.place()
    def ask(P, q, zone, map_, entry): p = packet(8, 7, 60); p[0x2C:0x36] = struct.pack('<IHHH', q, zone, map_, entry); P.g.sendall(p)
    def walk(P, x, y, z): q = packet(5, 3, 100); q[0x2C:0x30] = struct.pack('<I', P.gid); q[0x44:0x50] = struct.pack('<3f', x, y, z); P.g.sendall(q)
    def quiet(P, t=.6):
        P.got = []; P.g.settimeout(t)
        try:
            while True: P.got.append(rd(P.g))
        except socket.timeout: pass
        P.g.settimeout(12); return [cmd(p) for p in P.got]
    def gate(P, g): P.walk(*GATES[g]['pos']); P.ask(PORT['quest'], PORT['zone'], PORT['map'], 0); return P.place()
def files(p, at): a = nbl.part(p[at:]); return a, {f['name']: f for f in a['files']}
def quest(p): a, f = files(p, 0x30); b = a['body'][f['quest.ynr']['pos']:]; r = struct.unpack_from('>I', b, 8)[0]; return struct.unpack_from('>I', b, r + 8 if r < len(b) else r + 8 - f['quest.ynr']['pos'])[0]
def arrival(p):      # the first object of the zone file: the entrance the player appears at
    a, f = files(p, 0x34); s = f['set_r0.rel']; B = a['body']; o = s['pos']; u = lambda x: struct.unpack_from('>I', B, x)[0]; rel = lambda v: v if o and v >= o else v + o; at = rel(u(rel(u(rel(u(rel(u(o + 8)) + 4)) + 4)) + 0x24)); return tuple(round(v, 1) for v in struct.unpack_from('>3f', B, at + 0x14)), round(struct.unpack_from('>f', B, at + 0x24)[0], 1)
key = lambda m: (MAPS[m]['quest'], MAPS[m]['zone'], MAPS[m]['map']); SPACE = (PORT['quest'], PORT['zone'], PORT['map']); BACK, FIRST = 100, 101
front = lambda g: (tuple(GATES[g]['back']), GATES[g]['back_dir']); spot = lambda m: (tuple(MAPS[m]['spawn']), MAPS[m]['dir']); entry = lambda s: FIRST + [r['id'] for r in T['rows']].index(s)
saved = lambda n: json.load(open('%s/%s.json' % (ACCOUNTS, XUID(n)), encoding='utf-8'))['Characters'][0]
A = Player(0); os.environ.get('SHOW') and print([(cmd(p), len(p)) for p in A.got])
if OUT and MODE == 'on': open(OUT + '/colony4.zone', 'wb').write(A.f['020F'][0x34:]); open(OUT + '/colony4.quest', 'wb').write(A.f['020E'][0x30:])
ok('ANNA stands on the Colony\'s 4th floor', (A.quest,) + A.at[:2] == key('colony-4'), (A.quest, A.at))
if MODE == 'off':
    for g, x in (('colony-parum', 'parum-door'), ('parum', 'parum-back'), ('colony-neudaiz', 'neudaiz-door'), ('neudaiz', 'neudaiz-back'), ('colony-moatoob', 'moatoob-door'), ('moatoob', 'moatoob-back')):
        e = EXITS[x]; A.walk(*e['at']); A.until('021B'); w = A.ready(); a = arrival(A.f['020F']); ok('off: %s leads straight to %s, as before' % (x, e['to']), w == key(e['to']) and a == (tuple(e['arrive']), e['dir']), (w, a))
    A.ask(PORT['quest'], 0, 900, 0); ok('off: nobody gets to the spaceport', '020F' not in A.quiet(1), A.got)
else:
    for g in GATES.values():
        if g['place'] != 'colony-4':
            s = next(r['id'] for r in T['rows'] if r['to'] == g['place'] and r['gate'] == g['id']); A.gate('colony-' + g['id']); A.ask(*key(g['place']), entry(s)); w = A.place(); ok('to %s through the screen, in front of its spaceport' % g['place'], w == key(g['place']) and arrival(A.f['020F']) == front(g['id']), (w, arrival(A.f['020F'])))
        e = EXITS[g['exit']]; A.walk(*e['at']); c = A.quiet(.5); ok('%s: walking up to it moves nobody by itself any more' % g['id'], '021B' not in c, c)
        w = A.gate(g['id']); ok('%s: the PPT Spaceport loads, alone' % g['id'], w == SPACE and '0233' not in [cmd(p) for p in A.got] and 'script.bin' in files(A.f['020F'], 0x34)[1], (w, [cmd(p) for p in A.got]))
        if OUT: open('%s/port-%s.zone' % (OUT, g['id']), 'wb').write(A.f['020F'][0x34:]); open(OUT + '/port.quest', 'wb').write(A.f['020E'][0x30:])
        A.ask(*SPACE, 0); c = A.quiet(.5); ok('   asked for once more, as the game does for a partner: nothing comes twice', '020F' not in c, c)
        A.ask(*key(g['place']), BACK); w = A.place(); ok('   Return: in front of the gate again', w == key(g['place']) and arrival(A.f['020F']) == front(g['id']), (w, arrival(A.f['020F']))); c = A.quiet(.4); ok('   and there they stay', '020F' not in c and '021B' not in c, c)
        w = A.gate(g['id']); A.ask(9999, 7, 7, 7); w2 = A.place(); ok('   the gate works again at once; a choice that isn\'t there leads back too', w == SPACE and w2 == key(g['place']), (w, w2))
        if g['place'] != 'colony-4': A.gate(g['id']); A.ask(*key('colony-4'), entry('colony-4')); w = A.place(); own = 'colony-' + g['id']; ok('   the Colony\'s 4th floor from there: in front of the %s gate' % g['id'], w == key('colony-4') and arrival(A.f['020F']) == front(own), (w, arrival(A.f['020F'])))
    bad = []
    for r in T['rows']:
        A.gate('colony-neudaiz') ; A.ask(*key(r['to']), entry(r['id'])); w = A.place(); a = arrival(A.f['020F']); want = front('colony-neudaiz' if r['gate'] == 'from' else r['gate']) if r['gate'] else spot(r['to'])
        if MAPS[r['to']]['kind'] == 'room': w = key(r['to']) if A.at[1] in {m['map'] for m in MAPS.values() if m['kind'] == 'room'} else w; a = want
        if w != key(r['to']) or a != want: bad.append((r['id'], w, a, want))
        if r['id'] not in ('colony-1', 'colony-4'): t = packet(3, 4, 0x54); s_ = '/colony\0'.encode('utf-16-le'); t[0x3F] = 8; t[0x44:0x54] = s_; A.g.sendall(t); A.until('021B'); A.ready()
        # back up to the gate: the fourth floor's screen spot is the only one that matters to the server
        if (A.quest,) + A.at[:2] != key('colony-4'): A.walk(200, 40, -530); A.until('021B'); A.ready(); [(A.walk(*EXITS[x]['at']), A.until('021B'), A.ready()) for x in ('stairs-up-3f', 'stairs-up-4f') if x in EXITS]
        if (A.quest,) + A.at[:2] != key('colony-4'): raise SystemExit('the way up to the 4th floor is not known: %r' % ((A.quest,) + A.at[:2],))
    ok('all %d places of the second window, each at its own arrival point' % len(T['rows']), not bad, bad)
    B, C = Player(1), Player(2); [P.quiet(.3) for P in (A, B, C)]
    for M in (B, C):
        q = packet(0x10, 0x0A, 0x70); q[0x2C:0x30] = struct.pack('<I', M.gid); A.g.sendall(q); inv = M.until('100A'); a = packet(0x10, 0x0C, 0x80); a[0x2C:0x3C] = inv[0x2C:0x3C]; a[0x3C] = 1; a[0x40:0x80] = inv[0x3C:0x7C]; M.g.sendall(a); time.sleep(.2)
    [P.quiet(.4) for P in (A, B, C)]; w = A.gate('colony-parum'); c = B.quiet(.6), C.quiet(.1); ok('a party of three: the leader goes to the screen, nobody is pulled along', w == SPACE and not any('020F' in x or '021B' in x for x in c), c)
    w = B.gate('colony-moatoob'); ok('   a member at the screen at the same time, alone too', w == SPACE and '0233' not in [cmd(p) for p in B.got], w); A.quiet(.2)
    A.ask(*key('parum-1'), entry('parum-1')); B.ask(*key('dagora-1'), entry('moatoob-1')); w = A.place(), B.place(); ok('   each lands where they picked', w == (key('parum-1'), key('dagora-1')), w)
    c = C.quiet(.4); ok('   the third still stands on the 4th floor and the party is whole', '020F' not in c and '1006' not in c and '100F' not in c, c)
    log = open(LOG, encoding='utf-8', errors='replace').read(); C.gate('colony-neudaiz'); C.g.close(); time.sleep(4); s = saved(2); ok('somebody leaves the game at the screen: saved in front of the gate', s['LastFieldMap'] == 'colony-4' and s['Map'] != PORT['id'], (s['LastFieldMap'], s['Map']))
    C = Player(2); a = arrival(C.f['020F']); ok('   and comes back there', (C.quest,) + C.at[:2] == key('colony-4') and a == front('colony-neudaiz'), (C.quest, C.at, a))
    c = [x for x in C.quiet(.3)]; C.gate('colony-neudaiz'); C.ask(*key('neudaiz-1'), entry('neudaiz-1')); ok('   and the gate works for them', C.place() == key('neudaiz-1'), C.at)
print('PASS' if all(checks) else 'FAIL', sum(checks), 'of', len(checks)); sys.exit(0 if all(checks) else 1)
