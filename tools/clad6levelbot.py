"""Clad 6 only from level 100 (added 2026-12-29; zones.json min_level, the user: "locking PSPI's location for clad 6 behind level 100 ... It will not show it in the my room until you reach level 100"). Two on a practice server started
with PSU_TEST_LEVEL="LOWBOT:99,100": LOWBOT (99) sees Clad 6 neither in a lobby's nor in its room's list and ends in the Colony when its game asks for it all the same; HIGHBOT (100) sees it and goes there. Then a party: HIGHBOT takes a mission
at the control room's console, LOWBOT, at a counter in the Colony, may not follow. Then LOWBOT saved in Clad 6 from before logs in: the Colony. usage: python -X utf8 tools/clad6levelbot.py <account json> <host>; PSU_LOGIN_PORT, PSU_GAME_PORT, PSU_TEST_ACCOUNTS; with the word login: the last part, after a second start of the same server"""
import json, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); src = lambda n: open(os.path.join(HERE, n), encoding='utf-8').read(); bad = []
def ok(what, good, more=''): print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:400])); bad.extend([] if good else [what])
P = {'__name__': 'p', '__file__': os.path.join(HERE, 'x.py')}; t = src('partybot.py'); exec(t[:t.index("a, a_gid = login('feedfacecafe0a01'")], P); P['QUEST'] = 1000000; exec(t[t.index('def to_counter(g):'):t.index('def walk_in(g):')], P)
packet, until, cmd, enter = P['packet'], P['until'], P['cmd'], P['enter']; rows = lambda n: json.load(open(os.path.join(HERE, '..', 'sheets', n + '.json'), encoding='utf-8'))['rows']; CLAD = next(z for z in rows('zones') if z['id'] == 'clad-6'); COLONY = next(z for z in rows('zones') if z['id'] == 'colony-1')
print('Clad 6 from level', CLAD['min_level'])
IS = lambda at, z: at == (z['zone'], z['map'])
def places(g):
    g.sendall(packet(2, 0x1D, 48)); p = until(g, '021E'); n = struct.unpack('<I', p[0x2C:0x30])[0]
    return {p[0x38 + i * 0x34:0x58 + i * 0x34].decode('utf-16-le').split('\0')[0]: struct.unpack('<I', p[0x30 + i * 0x34:0x34 + i * 0x34])[0] for i in range(n)}
def go(g, uni):
    """to a place of the list: the zone and map its game is told"""
    q = packet(2, 0x1F, 52); q[0x2C:0x34] = struct.pack('<II', uni, 0); g.sendall(q); until(g, '021B'); g.sendall(packet(2, 0x1C, 44)); at = None
    while True:
        p = P['recv_packet'](g)
        if cmd(p) == '022D': g.sendall(packet(2, 0x2E, 60))
        if cmd(p) == '0205': at = struct.unpack('<II', p[0x30:0x38])
        if cmd(p) == '0236': return at
if 'login' in sys.argv[3:]:      # the second start of the same server folder: LOWBOT's save says Clad 6
    import socket
    s = socket.create_connection((P['HOST'], int(os.environ['PSU_LOGIN_PORT'])), 5); P['recv_packet'](s); q = packet(2, 0x19, 100); q[0x2C:0x2C + 17] = b'Xfeedfacecafe0c99'; s.sendall(q); gid, key = struct.unpack('<II', P['recv_packet'](s)[0x2C:0x34]); s.close()
    g = socket.create_connection((P['HOST'], int(os.environ['PSU_GAME_PORT'])), 5); g.settimeout(5); P['recv_packet'](g); q = packet(2, 0x0D, 60); q[0x2C:0x34] = struct.pack('<II', gid, key); g.sendall(q); P['recv_packet'](g); q = packet(2, 0x0B, 52); q[49] = 1; g.sendall(q); until(g, '021B'); g.sendall(packet(2, 0x1C, 44)); at = None
    while True:
        p = P['recv_packet'](g)
        if cmd(p) == '022D': g.sendall(packet(2, 0x2E, 60))
        if cmd(p) == '0205': at = struct.unpack('<II', p[0x30:0x38])
        if cmd(p) == '0236': break
    ok('99, saved in Clad 6, logs in: the Colony', at is not None and not IS(at, CLAD), at); print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
low, low_id = P['login']('feedfacecafe0c99', 'LOWBOT'); high, high_id = P['login']('feedfacecafe0c00', 'HIGHBOT'); l, h = places(low), places(high)
ok('99 in a lobby: Clad 6 is not in the list, the rest is', 'Clad 6' not in l and len(l) == len(h) - 1, (l, h)); ok('100 in a lobby: it is', h.get('Clad 6') == 0x1B, h)
room = next(v for k, v in l.items() if 'oom' in k); at = go(low, room); lr = places(low); go(high, room); hr = places(high)
ok('99 in the own room: not in the list', 'Clad 6' not in lr and len(lr) >= 1, lr); ok('100 in the own room: it is', 'Clad 6' in hr, hr)
at = go(low, 0x1B); ok('99 asks for it all the same: the Colony', at is not None and not IS(at, CLAD), at); lc = places(low); ok('and stands in a lobby whose list works', 'Clad 6' not in lc and len(lc) >= 1, lc)
at = go(high, 0x1B); ok('100 goes there', IS(at, CLAD), at)
# the party: invited by number, as from a Partner Card
P['drain'](low, .5); P['drain'](high, .5); P['invite'](high, low_id); inv = until(low, '100A'); P['answer'](low, inv, True); until(high, '1005'); until(low, '1005'); print('     they are a party, HIGHBOT leads')
C = {'__name__': 'c', '__file__': os.path.join(HERE, 'x.py')}; t = src('controlroombot.py'); keep = sys.argv; sys.argv = [keep[0], keep[1], keep[2]]
part = t[:t.index("account = json.load(open(sys.argv[1]")] + t[t.index('def enter():'):t.index('enter()\ng.sendall(packet(2, 0x1D, 48))')] + t[t.index('def press_pad(r):'):t.index("back = struct.pack('<3f', *DOOR['back'])")]
C['g'], C['gid'] = high, high_id; exec(part, C); sys.argv = keep; C['press_pad'](next(r for r in C['PADS'] if r['id'] == 'clad-6-pad-control-room')); C['step'](C['DOOR']['pos'][0] - 10, 0.1, C['DOOR']['pos'][2] - 15)
listed = C['whole_list'](); started = None
for name, quests in listed:
    for quest in quests:
        q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', quest); high.sendall(q)
        if C['until'](high, '0C02')['0C02'][0x2C] == 0: started = name; break
    if started: break
ok('the leader starts a mission in the control room', bool(started), [n for n, _ in listed][:5]); print('    ', started)
P['drain'](low, .5); mark = os.path.getsize(os.path.join(os.environ['MELTY_NET_DIR'], 'server.log')); P['to_counter'](low); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', 1000000); low.sendall(q); p = until(low, '0C02')
got = P['drain'](low, 2); text = open(os.path.join(os.environ['MELTY_NET_DIR'], 'server.log'), encoding='utf-8', errors='replace').read()[mark:]
ok('99 at a counter may not follow into it', p[0x2C] != 0 and 'may not follow' in text and 'was taken into' not in text and '1015' not in got, (p[0x2C], got))
low.close(); high.close(); time.sleep(1.5)
# saved in Clad 6 before it had a level
folder = os.environ['PSU_TEST_ACCOUNTS']; hit = 0
for r, _, fs in os.walk(folder):
    for f in fs:
        if f.endswith('.json'):
            d = json.load(open(os.path.join(r, f), encoding='utf-8'))
            for c in d.get('Characters') or []:
                if c.get('Name') == 'LOWBOT': c['Map'] = c['LastFieldMap'] = 'clad-6'; hit += 1; open(os.path.join(r, f), 'w', encoding='utf-8').write(json.dumps(d).replace('/Date(', '\\/Date(').replace(')/"', ')\\/"'))      # dates as the server writes them
print('     saves with LOWBOT put into Clad 6:', hit); print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
