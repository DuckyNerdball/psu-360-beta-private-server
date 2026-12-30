"""Two in one party with the beta's vehicles, on a practice server (added 2026-12-28; server/Servers/LobbyVehicles.cs). A gets on, drives, gets off, B asks for the same seat, for a second one, drives another's, comes back into the block
while A rides, A's line is cut while riding, an empty vehicle goes back, and B leaves the mission on a vehicle. What the bots send is laid out as the game's own code writes it (tools/vehicle_test.py runs that), and what they
get is kept for the same test. Dev tool, never shipped. The mission is tools/vehicle_test_mission.py's; the database is a throwaway one, its vehicles go back after 2 s here instead of 60.
usage: python -X utf8 tools/vehiclebot.py <account json> <host> <mongo port> <database> "<mission>" [off: vehicles_count 0] [out: B leaves by the last door, not by giving up] [keep:<file>.json]"""
import json, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mission_drops import Mongo      # noqa: E402
import nbl      # noqa: E402
SRC, HOST, PORT, DB, NAME = sys.argv[1:6]; OPTS = sys.argv[6:]; OFF = 'off' in OPTS; KEEP = next((a[5:] for a in sys.argv if a.startswith('keep:')), None)
mg = Mongo('127.0.0.1', int(PORT)); M = next(m for m in mg.find(DB + '-Missions', 'Missions') if m['_id'] == NAME); spots = mg.find(DB + '-Missions', NAME + ' - Blocks')[0]['vehicles']
KIND = ['bike', 'lunga', 'tank', 'floater', 'airboard'].index(spots[0]['kind']); RETURNS = spots[0]['returns']; MAP = int(mg.find(DB + '-Missions', NAME + ' - Blocks')[0]['map'][8:12])
rows_of = lambda f: json.load(open(os.path.join(HERE, '..', 'sheets', f + '.json'), encoding='utf-8'))['rows']
moved = {c['counter']: c.get('moved_to') for c in rows_of('counters')}; number = M['counter'] if moved.get(M['counter']) is None else moved[M['counter']]
door = next(d for d in rows_of('doors') if d['counter'] == number); lobby = next(z for z in rows_of('zones') if z['id'] == door['place'])
sys.argv = [sys.argv[0], SRC, HOST]
bot = open(os.path.join(HERE, 'partybot.py'), encoding='utf-8').read(); bot = bot[:bot.index('to_counter(a)\nto_counter(b)')]
for x, y in (('QUEST = 1000000', "QUEST = M['quest']"), ("'<HHHI', 3, 4, 6, 0)", "'<HHHI', lobby['zone'], lobby['map'], door['entry'], number)")):
    assert x in bot, x
    bot = bot.replace(x, y)
import base64, socket      # noqa: E401, E402
exec(bot)
bad = []; kept = {}
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:500])); bad.extend([] if good else [what])


class Player:
    """The connection, read by a thread of its own from the block on, so nothing gets lost between two checks."""
    def __init__(s, g, name): s.g, s.name, s.got, s.gone = g, name, [], False
    def start(s):
        def first(want):
            while True:
                p = recv_packet(s.g); s.got.append(p)
                if cmd(p) == '022D': s.g.sendall(packet(2, 0x2E, 60))
                if cmd(p) == want: return p
        s.g.settimeout(15); to_counter(s.g); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); s.g.sendall(q)
        if first('0C02')[0x2C]: raise SystemExit('the counter refused the mission')
        s.walk(first)
        threading.Thread(target=s.read, daemon=True).start()
    def walk(s, first):
        q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', QUEST); q[0x30:0x36] = struct.pack('<HHH', 0xFFFF, 0xFFFF, 0xFFFF); s.g.sendall(q); first('0236')
    def loaded(s): s.g.sendall(packet(8, 0x14, 44)); s.g.sendall(packet(8, 8, 48)); time.sleep(.5)
    def read(s):
        s.g.settimeout(None)
        try:
            while True:
                p = recv_packet(s.g); s.got.append(p)
                if cmd(p) == '022D': s.g.sendall(packet(2, 0x2E, 60))
        except (OSError, SystemExit): s.gone = True
    def new(s, wait=.6):
        """the vehicle messages since the last look"""
        time.sleep(wait); l, s.got = s.got, [p for p in s.got if False]; return [p for p in l if p[4] == 0x12 and 7 <= p[5] <= 0x10 and p[5] not in (0xD, 0xE)]
    def say(s, sub, size, *fields):
        q = packet(0xF, sub, size); [struct.pack_into('<' + f, q, o, v) for o, f, v in fields]; s.g.sendall(q)
    def ride(s, me, v, off=0, seat=0): s.say(2, 0x38, (0x2C, 'I', me), (0x30, 'I', v), (0x34, 'B', seat), (0x35, 'B', off))
    def drive(s, v, x, y, z, turn=0x4000, speed=5.0, state=2): s.say(3, 0x54, (0x2C, 'I', v), (0x30, 'f', x), (0x34, 'f', y), (0x38, 'f', z), (0x3C, 'f', speed), (0x4A, 'H', turn), (0x50, 'B', state))


u32 = lambda p, o: struct.unpack('<I', p[o:o + 4])[0]; NO = 0xFFFFFFFF; hexes = lambda l: [p[0x2C:].hex() for p in l]
def row(b): return dict(zip(('id', 'who', 'at', 'speed', 'turn', 'map', 'kind', 'state', 'flags', 'hp', 'shots'), (struct.unpack('<I', b[:4])[0], struct.unpack('<4I', b[4:0x14]), struct.unpack('<3f', b[0x14:0x20]), struct.unpack('<3f', b[0x20:0x2C]),
                        struct.unpack('<3H', b[0x2C:0x32]), struct.unpack('<H', b[0x32:0x34])[0], b[0x34], b[0x35], b[0x36], *struct.unpack('<HH', b[0x38:0x3C]))))
def standing(i): s = spots[i]; return dict(id=0xEF0 + i, who=(NO,) * 4, at=(s['x'], s['y'], s['z']), speed=(0, 0, 0), turn=(0, round(s['facing'] * 65536 / 360), 0), map=MAP, kind=KIND, state=0, flags=1, hp=100, shots=10)
def rides(who, v, off=0, no=0, seat=0): return struct.pack('<IIBBBBHH', who, v, seat, off, no, 0, 100, 0).hex()
A, B = Player(a, 'A'), Player(b, 'B'); LA, LB = 0, 1
A.start(); B.start()
quest = next(p for p in reversed(A.got) if cmd(p) == '020E'); q = nbl.part(bytes(quest[0x30:])); f = next(x for x in q['files'] if x['name'] == 'quest.ynr'); d = q['body'][f['pos']:f['pos'] + f['size']]; be = lambda o: struct.unpack('>I', d[o:o + 4])[0]
zone = be(be(8) + 0xC) - f['pos']; zone = zone if 0 <= zone < len(d) else be(be(8) + 0xC); flags = be(zone + 0xC)
ok('the mission file %s' % ('loads no vehicle' if OFF else 'loads this kind of vehicle (zone +C %X)' % flags), flags == 0x104 | (0 if OFF else [1, 2, 8, 0x10, 0x20][KIND]), hex(flags))
A.loaded(); B.loaded(); n = A.new(), B.new()
if OFF:
    ok('no table of vehicles', not n[0] and not n[1], hexes(n[0])); A.ride(LA, 0xEF0); n = A.new(); ok('nobody gets on', hexes(n) == [struct.pack('<IIBBBBHH', LA, 0xEF0, 0, 0, 1, 0, 0, 0).hex()], hexes(n)); print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
for who, l in (('A', n[0]), ('B', n[1])):
    t = [p for p in l if cmd(p) == '1207']; R = [row(t[0][0x2C + 0x3C * i:][:0x3C]) for i in range(6)] if t else []
    ok('%s gets one table, every vehicle in its place' % who, len(t) == 1 and len(l) == 1 and R[:len(spots)] == [standing(i) for i in range(len(spots))] and all(r['id'] == NO for r in R[len(spots):]), R[:1])
kept['table'] = n[0][0].hex() if n[0] else ''
A.ride(LA, 0xEF0); n = A.new(), B.new(); ok('A gets on: both hear it', hexes(n[0]) == hexes(n[1]) == [rides(LA, 0xEF0)], (hexes(n[0]), hexes(n[1]))); kept['on'] = n[0][0].hex()
B.ride(LB, 0xEF0); n = A.new(), B.new(); ok('B is told no, and only B', not n[0] and hexes(n[1]) == [rides(LB, 0xEF0, no=1)], (hexes(n[0]), hexes(n[1]))); kept['no'] = n[1][0].hex() if n[1] else ''
A.ride(LA, 0xEF1); n = A.new(), B.new(); ok('nobody sits on two', not n[1] and hexes(n[0]) == [rides(LA, 0xEF1, no=1)], hexes(n[0]))
B.ride(LA, 0xEF1); ok('nor gets on for somebody else', not A.new() + B.new())
B.ride(LB, 0xEF1, seat=1); n = B.new(); ok('one seat, no second', hexes(n) == [struct.pack('<IIBBBBHH', LB, 0xEF1, 1, 0, 1, 0, 0, 0).hex()], hexes(n))
B.ride(LB, 0xEF1); n = A.new(), B.new(); ok('B gets on the next one', hexes(n[0]) == hexes(n[1]) == [rides(LB, 0xEF1)], hexes(n[1]))
X, Y, Z = spots[0]['x'], spots[0]['y'], spots[0]['z']; way = [(X + 12.0 * i, Y + .5, Z + i) for i in range(1, 11)]
for p in way: A.drive(0xEF0, *p); time.sleep(.05)
n = A.new(), B.new(); want = [(struct.pack('>I', 0xEF0) + struct.pack('<6f3H', *p, 5.0, 0, 0, 0, 0x4000, 0) + struct.pack('<HHBB', 100, 10, 2, 0)).hex() for p in way]
ok('A drives: every step to both, the number the way the game reads it', hexes(n[0]) == hexes(n[1]) == want, (hexes(n[0])[:1], want[:1])); kept['moves'] = [p.hex() for p in n[1]]
B.drive(0xEF0, 0, 0, 0); B.drive(0xEF3, 0, 0, 0); A.drive(0xEF0, float('nan'), 0, 0); A.drive(0xEF0, 1e9, 0, 0); A.say(3, 0x40, (0x2C, 'I', 0xEF0)); ok('nobody drives another\'s, or nowhere', not A.new() + B.new())
A.say(7, 0x34, (0x2C, 'I', 0xEF0), (0x30, 'B', 4), (0x31, 'B', 8), (0x32, 'H', 0x901)); n = A.new(), B.new(); ok('its own marks go on', hexes(n[0]) == hexes(n[1]) == [struct.pack('<IBBH', 0xEF0, 4, 8, 0x901).hex()], hexes(n[0]))
A.say(7, 0x34, (0x2C, 'I', 0xEF0), (0x30, 'B', 2)); ok('but not the server\'s', not A.new() + B.new())
# B's game loads the block again
B.ride(LB, 0xEF1, 1); A.new(), B.new(); B.loaded(); n = B.new(2); t = [p for p in n if cmd(p) == '1207']; r = row(t[0][0x2C:][:0x3C]) if t else {}
ok('who comes in sees A on it, where it is', bool(t) and r['who'] == (LA, NO, NO, NO) and [round(v, 2) for v in r['at']] == [round(v, 2) for v in way[-1]], r); ok('and is told a moment later who sits there', hexes([p for p in n if cmd(p) != '1207']) == [rides(LA, 0xEF0)], hexes(n)[1:]); kept['late'] = [p.hex() for p in n]
A.ride(LA, 0xEF0, 1); A.drive(0xEF0, X + 130, Y, Z); n = A.new(), B.new(); ok('A gets off; the last of its way is still A\'s to say', [cmd(p) for p in n[1]] == ['120A', '120B'] and hexes(n[1])[0] == rides(LA, 0xEF0, 1), [cmd(p) for p in n[1]]); kept['off'] = n[0][0].hex()
if RETURNS <= 5:
    n = B.new(RETURNS + 2.5); ok('nobody on it: it goes back', [cmd(p) for p in n] == ['1209', '1208'] and row(n[1][0x2C:]) == standing(0), [cmd(p) for p in n]); kept['back'] = [p.hex() for p in n]; A.new()
A.ride(LA, 0xEF2); A.drive(0xEF2, X, Y, Z - 200); A.say(4, 0x34, (0x2C, 'I', LA), (0x30, 'I', 0xEF2)); n = A.new(), B.new(); ok('thrown off: the seat is free for all', [cmd(p) for p in n[1]] == ['120A', '120B', '120C'] and hexes(n[1])[2] == struct.pack('<III', LA, 0xEF2, 0).hex(), hexes(n[1])); kept['thrown'] = n[1][2].hex() if len(n[1]) > 2 else ''
A.ride(LA, 0xEF3); A.drive(0xEF3, X + 300, Y, Z); A.new(), B.new(); A.g.close(); n = B.new(4); l = [p for p in n if u32(p, 0x2C) in (0xEF3,) or cmd(p) == '120C']
ok('A\'s line is cut: the seat is free, the vehicle back in its place', [cmd(p) for p in l] == ['120C', '1209', '1208'] and row(l[2][0x2C:]) == standing(3), [cmd(p) for p in n])
B.ride(LB, 0xEF3); n = B.new(); ok('and B can have it', hexes(n) == [rides(LB, 0xEF3)], hexes(n)); B.drive(0xEF3, -440, 0, -640); B.new()
if 'out' in OPTS:      # still on it through the mission's last door, to where the mission ends
    home = next(z for z in rows_of('zones') if z['id'] == M['finishTo']); q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', home['quest']); q[0x30:0x36] = struct.pack('<HHH', home['zone'], home['map'], 0); B.got.clear(); B.g.sendall(q); time.sleep(4)
    at = [struct.unpack('<II', p[0x30:0x38]) for p in B.got if cmd(p) == '0205']; ok('B rides out by the last door and is in ' + home['name'], at == [(home['zone'], home['map'])] and '0236' in [cmd(p) for p in B.got], (at, [cmd(p) for p in B.got][-12:]))
    B.loaded(); ok('the line holds', not B.gone); print('PASS' if not bad else 'FAIL', NAME, bad); sys.exit(bool(bad))
q = packet(0xC, 0xE, 44); B.g.sendall(q); time.sleep(3); there = [cmd(p) for p in B.got]; ok('B gives the mission up while riding and is in the city', '0236' in there or '021B' in there or '020F' in there, there[-12:]); ok('the line holds', not B.gone)
if KEEP: json.dump(kept, open(KEEP, 'w'))
print('PASS' if not bad else 'FAIL', NAME, bad); sys.exit(bool(bad))
