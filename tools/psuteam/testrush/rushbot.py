"""Twelve players do everything at once, for minutes (added 2026-12-27): nobody may be thrown out, the server may warn of nothing, and no item may be doubled or lost.
usage: rushbot.py <exe folder> <account json> <first port> <rows file> <seconds> [json]; run.sh starts it. The server is this script's own (practice database PSUCopyRush<port>, dropped at the end; json: without MongoDB).
A game here is one thread that reads and answers what the server sends, as the real one does while it loads, and one that acts without waiting for any answer. Every 10 to 25 seconds a player is somewhere else: in the colony
(walking, dropping, picking up, putting on, linking arts, parties, the mag and a story partner by card, chat), at GRM's shop, in the shop room of one of three owners (who put out, take back, change prices), with two others in
a mission (blows, kills, what falls), or signs off and in again. Each player starts with six sabers of their own number: at the end each of them must exist exactly once, wherever it is."""
import base64, collections, copy, glob, json, os, random, re, shutil, socket, struct, subprocess, sys, threading, time
EXE, SRC, PORT, ROWS, SECONDS = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], float(sys.argv[5]); MONGO = 'json' not in sys.argv[6:]; HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = HERE + '/../..'; sys.path.insert(0, TOOLS); import mission_drops
D = os.path.join(os.environ['PSU_RUN_W'], 'rush%d' % PORT).replace('\\', '/'); DB = 'PSUCopyRush%d' % PORT; N, SABER, PHOTON, OWNERS, TEAMS = 12, 0x01090000, 0x07010000, (0, 1, 2), ((6, 7, 8), (9, 10, 11)); R = random.Random(PORT); PACE = float(os.environ.get('PACE', .1))      # 1: about as busy as real players' games, .1: ten times that
sheet = lambda n: json.load(open(TOOLS + '/../sheets/%s.json' % n, encoding='utf-8'))['rows']; ART = {r['name']: int(r['code'], 16) for r in sheet('photon_arts')}
MISSION = json.load(open(ROWS, encoding='utf-8'))['lists']['Missions'][0]; QUEST = MISSION['quest']; COUNTER = MISSION['counter']; MOVED = {c['counter']: c.get('moved_to') for c in sheet('counters')}; HOME = COUNTER if MOVED.get(COUNTER) is None else MOVED[COUNTER]
DOOR = next(d for d in sheet('doors') if d['counter'] == HOME); ZONE = next(z for z in sheet('zones') if z['id'] == DOOR['place']); FOES = [0x401 + i for i in range(40)]
FORM = next(e['form'] for e in sheet('mag_evolution') if e.get('partner')) if any('form' in e for e in sheet('mag_evolution')) else 0
def drop():
    m = mission_drops.Mongo('127.0.0.1', 49709); [m.cmd(x['name'], {'dropDatabase': 1}) for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == DB or x['name'].startswith(DB + '-')]
def packet(cat, sub, size, *at):      # at: (place, struct format, values...)
    p = bytearray(size); p[0:4] = struct.pack('<I', size); p[4], p[5], p[6] = cat, sub, 2
    for a in at: struct.pack_into('<' + a[1], p, a[0], *a[2:])
    return p
def exact(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c: raise OSError('the server closed the connection')
        b += c
    return b
def message(s):
    built = None
    while True:
        head = exact(s, 8); p = head + exact(s, struct.unpack('<I', head[:4])[0] - 8)
        if p[4] != 0x0B: return bytes(p)
        total, at = struct.unpack('<II', p[8:16])
        if at == 0: built, have = bytearray(total), 0
        built[at:at + len(p) - 16] = p[16:]; have += len(p) - 16
        if have >= total: return bytes(built)
U = lambda p, a: struct.unpack_from('<I', p, a)[0]; did = collections.Counter(); out = []; login_turn = threading.Lock(); misses = []; slow = []; took = []; TRIP = {'021B', '021C', '0236', '0815', '0814', '0808', '0304', '0503', '1304', '1326', '0811', '0807', '0C0E', '0230', '020F', '0A06', '1015', '0C02', '0C01'}; floor = {}      # floor: item id -> the 0x20 bytes everybody saw
def room_id(x):
    h = 2166136261
    for ch in x + ':0': h = (h ^ ord(ch)) * 16777619 & 0xFFFFFFFF
    return h
class Game:
    def __init__(s, n): s.n, s.name, s.xuid = n, 'RUSH%02d' % n, 'feedfacecafe%04x' % (0xA000 + n); s.r = random.Random(R.random()); s.past = collections.deque(maxlen=400); s.g = None; s.on = s.together = False; s.clear()
    def clear(s): s.bag, s.place, s.loaded, s.mission, s.member, s.lid, s.invites, s.shop, s.stock, s.dead, s.inroom, s.at_home, s.own_room, s.counter, s.entered = {}, '', threading.Event(), False, False, 0, [], None, 0, None, False, False, False, False, 0
    def send(s, q):
        s.past.append((time.time(), '>', '%02X%02X' % (q[4], q[5])))
        try: s.g.sendall(q)
        except OSError as e: s.lost(e)
    def lost(s, e):
        if s.on: s.on = False; out.append((time.strftime('%H:%M:%S'), s.name, s.scene, str(e)))
    def sign_in(s):
        with login_turn:
            s.clear(); s.scene = 'signing in'; l = socket.create_connection(('127.0.0.1', PORT + 2), 9); l.settimeout(60); message(l); l.sendall(packet(2, 0x19, 100, (0x2C, '17s', ('X' + s.xuid).encode()))); s.gid, key = struct.unpack_from('<II', message(l), 0x2C); l.close()
            s.g = socket.create_connection(('127.0.0.1', PORT + 3), 9); s.g.settimeout(60); message(s.g); s.g.sendall(packet(2, 0x0D, 60, (0x2C, 'II', s.gid, key))); message(s.g); s.g.settimeout(None)
        s.on = True; threading.Thread(target=s.read, args=(s.g,), daemon=True).start(); q = packet(2, 0x0B, 52); q[49] = 1; s.send(q); s.there(20, 'signing in')
    def sign_off(s): s.on = False; s.g.close()
    def read(s, g):
        try:
            while True: s.heard(message(g))
        except OSError as e:
            if g is s.g: s.lost(e)
    def heard(s, p):
        c = '%02X%02X' % (p[4], p[5]); s.past.append((time.time(), '<', c))
        if c == '022D': s.send(packet(2, 0x2E, 60))
        elif c == '021B': s.loaded.clear(); s.mission = s.counter = False; s.send(packet(2, 0x1C, 44))
        elif c == '0236':
            if s.mission: s.entered = time.time()
            s.send(packet(8, 8, 48) if s.mission and s.member else packet(8, 0x14 if s.mission else 0x15, 44)); s.room_up(); s.loaded.set()
        elif c == '1015': s.member = True; s.mission = True
        elif c == '0200': s.lid = struct.unpack_from('<H', p, 8)[0]
        elif c == '0A0A': n = p[0x2C]; s.bag = {U(p, 0x170 + i * 0x24 + 4): [i, struct.unpack_from('>I', p, 0x170 + i * 0x24 + 8)[0], U(p, 0x170 + i * 0x24 + 12)] for i in range(min(n, 60))}
        elif c == '0A02': floor[U(p, 0x74)] = bytes(p[0x74:0x94])
        elif c == '0105' and p[0x35] == 0x10: floor[U(p, 0x84)] = bytes(p[0x84:0xA4])
        elif c == '0106' and len(p) >= 0x5C: 
            if U(p, 0x2C) == s.gid and not p[0x37]: i, code, k = struct.unpack_from('<I', p, 0x3C)[0], struct.unpack_from('>I', p, 0x40)[0], U(p, 0x44); s.bag.setdefault(i, [len(s.bag), code, k])
        elif c == '010A' and p[0x34] == 2 and not p[0x35] & 1: s.bag[U(p, 0x3C)] = [len(s.bag), 0x03010100, 1]
        elif c == '100A' and len(p) >= 0x7C: s.invites.append((bytes(p[0x2C:0x3C]), bytes(p[0x3C:0x7C])))
        elif c == '1323': s.shop = bytes(p[0x2C:])
        elif c == '130A' and len(p) > 0x1E78: s.stock = U(p, 0x1E74); s.own = bytes(p[0x34:])
        elif c == '0E07' and s.lid and U(p, 0x48) == s.lid and U(p, 0x6C) == 0: s.dead = time.time()
    def room_up(s):      # a room's own questions, then that it has loaded (1328)
        if not s.inroom: return
        s.inroom = False
        for k in (0x1A, 0x19, 0x1E): s.send(packet(0x13, 0x0D, 68, (0x2C, '4I', s.gid, k, 0, 0)))
        s.send(packet(0x13, 0x28, 48))
    def there(s, wait=20, asked='?'):
        t0 = time.time(); ok = s.loaded.wait(wait); took.append((round(time.time() - t0, 1), asked)); time.sleep(.2)
        if s.on and (not ok or time.time() - t0 > 2.7): did['loads that never came'] += not ok; (slow if ok else misses).append((t0, s.name, s.g.getsockname()[1], s.scene, asked, wait, [(round(t - t0, 2), d, c) for t, d, c in list(s.past) if t > t0 - .5 and c in TRIP]))
        return ok
    def nap(s, a=.01, b=.12): time.sleep(s.r.uniform(a, b) * PACE)
    # ---- what a player does
    def some(s, *codes):
        have = [(i, [k] + v[1:]) for k, (i, v) in enumerate(list(s.bag.items())) if not codes or v[1] in codes]; return s.r.choice(have) if have else (0, [0, 0, 0])
    def act(s, slot, what, item, a=0, b=0): s.send(packet(1, 5, 60, (0x34, '4B', slot & 0xFF, what, a, b), (0x38, 'I', item)))
    def put_down(s, *what):
        i, (slot, code, n) = s.some(*(what or (SABER, PHOTON, 0x01140000)))
        if not i or not s.at_home and code == SABER: return      # in the colony, where somebody finds it: another floor goes with its place
        s.bag.pop(i, None); s.send(packet(1, 5, 80, (0x2C, 'I', s.gid), (0x34, 'BB', slot, 5), (0x38, 'II', i, n), (0x40, '3f', s.r.uniform(-20, 20), 0, 5))); did['put down'] += 1
    def pick_up(s, all_=False):
        for b in (list(floor.values()) if all_ else [s.r.choice(list(floor.values()))] if floor else []): s.send(packet(1, 6, 92, (0x35, 'B', 6), (0x3C, '32s', b))); did['picked up (asked)'] += 1
    def wear(s): i, (slot, code, n) = s.some(SABER, 0x01180000, 0x01140000, 0x02010000); s.act(slot, s.r.choice((1, 1, 2)), i); did['put on or off'] += 1
    def link(s): i, (slot, code, n) = s.some(SABER, 0x01180000, 0x01140000); s.act(slot, 3, i, s.r.randrange(6), s.r.randrange(4)); did['arts linked'] += 1
    def step(s): s.send(packet(5, 3, 0x70, (0x2C, 'I', s.gid), (0x44, '3f', s.r.uniform(-60, 60), 0, s.r.uniform(-30, 60)))); did['steps'] += 1
    def swing(s): s.send(packet(1, 2, 92, (0x2C, 'I', s.gid), (0x34, 'B', s.r.choice((2, 3))), (0x3C, '3f', 0, 0, 0))); s.send(packet(1, 4, 56, (0x2C, 'I', s.gid), (0x34, 'I', s.r.randrange(2)))); did['swings'] += 1
    def chat(s): t = 'hello %d' % s.r.randrange(99); q = packet(3, 4, 0x60 + 2 * len(t)); q[0x3F] = len(t); q[0x44:0x44 + 2 * len(t)] = t.encode('utf-16-le'); s.send(q); did['chat'] += 1
    def say(s, t): q = packet(3, 4, 0x60 + 2 * len(t)); q[0x3F] = len(t); q[0x44:0x44 + 2 * len(t)] = t.encode('utf-16-le'); s.send(q)
    def invite(s, gid=None): o = s.r.choice(games); s.send(packet(0x10, 0x0A, 0x70, (0x2C, 'I', gid or o.gid))); did['invites'] += 1
    def answer(s):
        while s.invites: a, b = s.invites.pop(0); q = packet(0x10, 0x0C, 0x80); q[0x2C:0x3C] = a; q[0x3C] = 1 if s.r.random() < .8 else 2; q[0x40:0x80] = b; s.send(q); did['answers to an invite'] += 1
    def leave_party(s): s.send(packet(0x10, 2, 0x2C)); did['left a party'] += 1
    def partner(s): s.send(packet(0x10, 0x1B, 112, (0x2C, 'I', s.r.choice((0x7D000019, MAGCARD | s.gid & 0xFFFFFF))))); did['partner and mag cards'] += 1
    def used(s, i):
        v = s.bag.get(i)
        if v: v[2] -= 1; v[2] <= 0 and s.bag.pop(i, None)
    def eat(s): i, (slot, code, n) = s.some(0x03010000, 0x03010100); i and s.used(i); s.act(slot, 8, i); did['used an item'] += 1
    def ask(s): s.send(s.r.choice((packet(0x17, 1, 48), packet(0x17, 5, 48), packet(0x17, 9, 48), packet(0x15, 6, 48), packet(0x17, 0x0D, 60, (0x2C, 'I', s.r.choice(games).gid))))); did['lists asked'] += 1
    def start(s): s.loaded.wait(5); s.loaded.clear(); s.at_home = s.own_room = False      # a game that is still loading asks for nothing
    def go(s, text):      # to the colony by way of the own room: from the colony itself there is no trip
        for t in ('/room', text):
            if t == '/room' and s.own_room: continue      # there is no trip from it to itself either
            s.start(); s.inroom = t == '/room'; s.say(t); ok = s.there(10, t); s.at_home, s.own_room = ok and t == '/colony', ok and t == '/room'
    # ---- where they are, for a while
    def city(s, end):
        s.go('/colony'); acts = [s.put_down] * 3 + [s.pick_up] * 5 + [s.wear] * 3 + [s.link] * 3 + [s.step] * 4 + [s.swing] * 3 + [s.chat, s.invite, s.leave_party, s.partner, s.partner, s.eat, s.ask]
        while time.time() < end and s.on: s.answer(); s.r.choice(acts)(); s.nap()
    def shopping(s, end):
        s.go('/colony')
        for at in ((192, 34.7, -520), (4.4, 116.9, -891.5), (-2.8, 226.4, -1289.9), (-482, 280, -1052), (-487, 5.5, 2), (-572, 0, -245)): 
            s.start(); s.send(packet(5, 3, 0x70, (0x2C, 'I', s.gid), (0x44, '3f', *at)))
            if not s.there(6, 'walk to %d %d' % (at[0], at[2])): return s.city(end)
        s.send(packet(0x1A, 1, 0x40, (0x30, 'I', 3))); s.send(packet(1, 0x0A, 0x3C, (0x34, 'B', 1), (0x38, 'I', 3))); time.sleep(.3); did['shops entered'] += 1
        while time.time() < end and s.on:
            s.answer(); k = s.r.random()
            if k < .5: s.send(packet(1, 0x0A, 0x3C, (0x34, '4B', 2, 0, 1, 1), (0x38, 'I', 1))); did['bought'] += 1
            elif k < .8:
                i, v = s.some(0x03010100)
                if i: s.bag.pop(i, None); s.send(packet(1, 0x0A, 0x3C, (0x34, '4B', 4, 0, 1, 0), (0x38, 'I', i))); did['sold'] += 1
            else: s.r.choice((s.wear, s.link, s.eat, s.partner, s.invite))()
            s.nap()
    def rooms(s, end):
        host = s if s.n in OWNERS else games[s.r.choice(OWNERS)]; s.start(); s.inroom = True; s.send(packet(0x13, 4, 56, (0x2C, 'I', s.gid if host is s else 0x40000000 | room_id(host.xuid) & 0x1FFFFFFF)))
        if not s.there(8, 'own room' if host is s else 'room of ' + host.name): return s.city(end)
        s.own_room = host is s; did['rooms entered'] += 1; act = lambda kind, a=0, b=0: s.send(packet(0x13, 0x0D, 68, (0x2C, '4I', s.gid, kind, a, b))); item = lambda kind, n=0, price=0, many=0, block=bytes(32): s.send(packet(0x13, 0x0F, 104, (0x2C, 'IHHIII', s.gid, kind, n & 0xFFFF, price, many, 0), (0x44, 'I', U(block, 0)), (0x48, '32s', block)))
        while time.time() < end and s.on:
            k = s.r.random()
            if host is s:
                if k < .3:      # into the storage
                    i, (slot, code, n) = s.some(SABER, PHOTON)
                    if i: s.bag.pop(i, None); item(0, n, block=struct.pack('<I', i) + struct.pack('>I', code) + struct.pack('<I', n) + bytes(20)); did['stored'] += 1
                act(0x0C, 0, 2); act(0x0C, 0, 3); time.sleep(.1); did['shop lists'] += 1
                if k < .6 and s.stock: item(0x11, s.r.randrange(s.stock), s.r.randrange(1, 500), 1); did['put out for sale'] += 1
                elif k < .7: act(0x11, s.r.randrange(32)); did['taken back'] += 1
                elif k < .75: act(0x10); did['till emptied'] += 1
            else:
                act(0x0C, 0, 2); time.sleep(.1); b = s.shop; places = [i for i in range(32) if b and U(b, 0x144 + i * 32) != 0xFFFFFFFF]
                if places: i = s.r.choice(places); item(0x14, i, U(b, 0x544 + i * 4), 1, b[0x144 + i * 32:0x164 + i * 32]); did['asked to buy from a player'] += 1
            s.nap(.05, .3)
    def fight(s, end):
        team = next((t for t in TEAMS if s.n in t), None)
        if team is None: return s.city(end)
        s.go('/colony'); s.leave_party(); s.together = True; wait = time.time() + 12      # the three begin at one time
        while s.on and time.time() < wait and not all(games[n].together for n in team): time.sleep(.05)
        s.invites.clear(); time.sleep(.5); s.together = False; lead = s.n == team[0]
        if lead:
            for n in team[1:]: s.send(packet(0x10, 0x0A, 0x70, (0x2C, 'I', games[n].gid)))
        wait = time.time() + 1.5
        while time.time() < wait:
            if not lead and s.invites:      # their own leader's only
                a, b = s.invites.pop(0)
                if U(a, 4) == games[team[0]].gid: q = packet(0x10, 0x0C, 0x80); q[0x2C:0x3C] = a; q[0x3C] = 1; q[0x40:0x80] = b; s.send(q)
            time.sleep(.05)
        came = time.time(); s.start(); s.send(packet(8, 0x11, 60, (0x2C, 'B', 1), (0x2E, 'HHHI', ZONE['zone'], ZONE['map'], DOOR['entry'], DOOR['counter']))); s.counter = s.there(20, 'the counter'); s.send(packet(0xC, 5, 48)); time.sleep(1); s.member = not lead
        if lead: s.start(); s.send(packet(0xC, 1, 48, (0x2C, 'I', QUEST))); time.sleep(1); s.mission = True; s.send(packet(8, 7, 60, (0x2C, 'IHHH', QUEST, 0xFFFF, 0xFFFF, 0xFFFF))); s.there(20, 'into the mission')
        wait = time.time() + 9      # a member is taken in some seconds after the leader
        while s.on and s.entered < came and time.time() < wait: time.sleep(.05)
        if s.entered < came: did['not taken into a mission'] += 1      # in another party by then: they stand at the counter, whose window is left by 0812 only
        did['missions'] += lead
        while time.time() < end and s.on and s.entered >= came:
            s.answer(); k = s.r.random(); i, (slot, code, n) = s.some(SABER)
            if k < .7: s.send(packet(0xE, 0, 136, (0x2C, 'I', 1), (0x44, 'III', s.lid, s.r.choice(FOES), i), (0x54, '4B3f', 1, 1, 0, 0, 0, 0, 30), (0x64, '4B3f', 1, 1, 0, 0, 0, 0, 0))); did['blows'] += 1
            elif k < .8: s.pick_up()
            else: s.r.choice((s.wear, s.link, s.swing, s.eat, lambda: s.put_down(PHOTON), s.partner))()      # no saber: a mission's floor goes with the mission
            s.nap(.01, .06)
        if s.on: s.start(); s.mission = False; s.send(packet(0xC, 0x0E, 44) if s.entered >= came else packet(8, 0x12, 44)); s.counter = False; s.there(10, 'out of the mission' if s.entered >= came else 'away from the counter'); s.leave_party()
    def play(s, end, plan):
        while time.time() < end and s.on:
            now = time.time(); name = plan(s); s.scene = name; did['scene ' + name] += 1
            if name == 'relog':
                s.sign_off(); s.nap(0, .4); s.sign_in(); continue
            getattr(s, name)(min(end, now + s.r.uniform(10, 25)))
        s.scene = 'over'
# ---- the accounts
MAGCARD = int(re.search(r'CardGidBase = (0x[0-9A-Fa-f]+)', open(TOOLS + '/../server/Generated/MagActs.g.cs', encoding='utf-8').read())[1], 16) if os.path.exists(TOOLS + '/../server/Generated/MagActs.g.cs') else 0x7E000000
shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/accounts'); os.makedirs(D + '/game/dev'); shutil.copy(os.environ['ITEMS'], D + '/game/dev/Imported Items.json'); drop(); base = json.load(open(SRC, encoding='utf-8')); games = [Game(n) for n in range(N)]; marks = set()
for g in games:
    a = copy.deepcopy(base); a['Xuid'] = g.xuid; a['Characters'] = a['Characters'][:1]; a['SaveNumber'] = int(time.time() * 1000); c = a['Characters'][0]; b = bytearray(base64.b64decode(c['Block'])); b[:0x40] = g.name.encode('utf-16-le').ljust(0x40, b'\0'); i = [0x1100 + g.n * 0x40]
    def thing(code, name, count=1, **k): i[0] += 1; return dict({'Id': i[0], 'Code': code, 'Count': count, 'Type': code >> 24, 'Equipped': 0, 'PpUsed': 0, 'Name': name, 'Technics': []}, **k)
    items = [thing(SABER, 'Saber', Grind=1, GrindLimit=10, CritAtp=1 + g.n * 6 + k) for k in range(6)]; marks |= {x['CritAtp'] for x in items}; items[0]['Equipped'] = 1
    items += [thing(0x01180000, 'Rod', Technics=[ART['Foie'], ART['Resta']]), thing(0x01140000, 'Handgun'), thing(0x02010000, 'Carline'), thing(PHOTON, 'Photon', 40), thing(0x03010000, 'Monomate', 10)]
    c.update(Name=g.name, Block=base64.b64encode(bytes(b)).decode(), Items=items, Meseta=5000000, Slot=0, RoomShop=g.n in OWNERS, RoomAoti=g.n in OWNERS, RoomId=room_id(g.xuid), MagForm=FORM, MagStats=[500, 500, 500, 4000, 90], MagDue=True, StoryCards=[25], Arts=[{'Code': ART[x], 'Name': x, 'Level': 1, 'Exp': 0} for x in ('Foie', 'Resta', 'Giresta', 'Rising Strike', 'Tornado Break', 'Barta') if x in ART])
    json.dump(a, open(D + '/accounts/%s.json' % g.xuid, 'w', encoding='utf-8'))
for f in glob.glob(D + '/accounts/*.json'): t = open(f, encoding='utf-8').read(); open(f, 'w', encoding='utf-8').write(re.sub(r'"/Date\((-?\d+)\)/"', r'"\\/Date(\1)\\/"', t))
if MONGO:
    m = mission_drops.Mongo('127.0.0.1', 49709); r = json.load(open(ROWS, encoding='utf-8')); [m.insert(DB + '-Missions', k, v) for k, v in r['lists'].items() if v]; [m.insert(DB + '-Boxes', k, v) for k, v in r['boxes'].items() if v and any(k == x['_id'] for x in r['lists']['Missions'])]
open(D + '/server.ini', 'w').write('sheets_dir = ' + os.environ.get('PSU_SHEETS', '') + '\n' + 'mongo_uri =%s\nmongo_db = %s\nmax_players = 12\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\nplanet_select = 0\n' % (' mongodb://127.0.0.1:49709' if MONGO else '', DB, D, PORT, PORT + 1, PORT + 2, PORT + 3))
env = dict(os.environ, MELTY_NET_DIR=D, PSU_TEST_MISSIONS=ROWS); env.pop('PSU_MONGO', None); server = subprocess.Popen([EXE + '/PSUPrivateServer.exe', '--server'], env=env, cwd=D, stdout=open(D + '/stdout.txt', 'wb'), stderr=subprocess.STDOUT); import atexit; atexit.register(server.kill)
for k in range(900):
    try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); break
    except OSError: time.sleep(.2)
time.sleep(1); [g.sign_in() for g in games]; print('twelve are in'); sys.stdout.flush()
if 'broken' in sys.argv:      # messages cut short: one the player can do without is left out, one that a window waits for ends the connection, as before
    g = games[0]; g.scene = 'broken'; time.sleep(1)
    for c in ('0101', '0102', '0104', '0107', '010F', '050F', '0503', '0514', '0E00', '0402', '0403', '0404', '0F0A', '1101', '1102', '1103', '1105', '1106', '1107', '1112', '0304', '0109', '0D07', '131A', '1319', '1007', '1506'):
        for size in (12, 0x2C, 0x30, 0x34): g.send(packet(int(c[:2], 16), int(c[2:], 16), size))
        g.send(packet(int(c[:2], 16), int(c[2:], 16), 0x60, (0x2C, '13I', *[0xFFFFFFFF] * 13))); time.sleep(.1)
    time.sleep(2); still = g.on; g.go('/colony'); moved = g.at_home; h = games[1]; h.scene = 'broken'; h.send(packet(1, 0x0A, 12)); time.sleep(6); L = open(D + '/server.log', encoding='utf-8', errors='replace').read(); n = len(re.findall(r'left out, they play on', L))
    print('%s 135 messages cut short: the player is still in and goes to the colony (%s, %s), %d left out and noted' % ('ok  ' if still and moved else 'BAD ', still, moved, n)); print('%s a shop message cut short ends that connection (%s), the other eleven play on (%s)' % ('ok  ' if not h.on and sum(x.on for x in games) == 11 else 'BAD ', not h.on, sum(x.on for x in games)))
    print('\n'.join(sorted({l[13:230] for l in L.splitlines() if 'left out, they play on' in l or 'failed at' in l})[:12])); server.kill(); server.wait(); shutil.rmtree(D, ignore_errors=True); drop(); os._exit(0)
end = time.time() + SECONDS; began = time.time()
def plan(s):
    cycle = int((time.time() - began) // 25)
    if any(s.n in t for t in TEAMS) and cycle % 2 == 0: return 'fight'
    return s.r.choice(('city', 'rooms', 'rooms', 'rooms', 'relog') if s.n in OWNERS else ('city', 'city', 'shopping', 'rooms', 'rooms', 'relog'))
ts = [threading.Thread(target=g.play, args=(end, plan), daemon=True) for g in games]; [t.start() for t in ts]; [t.join(SECONDS + 90) for t in ts]
json.dump(misses + slow, open(D + '/misses.json', 'w')); print(', '.join('%s %d' % x for x in sorted(did.items()))); ended = server.poll() is not None
# ---- everything off the floor of the colony, then count
def tidy(g):
    if not g.on: g.sign_in()
    g.scene = 'tidying up'; g.go('/colony'); time.sleep(1.5)
floor.clear(); [tidy(g) for g in games[:4]]
for g in games[:4]: g.pick_up(True); time.sleep(1.5)
time.sleep(3); [g.sign_off() for g in games if g.g]; time.sleep(9)
log = ''.join(open(f, encoding='utf-8', errors='replace').read() for f in glob.glob(D + '/logs/*.log') + [D + '/server.log']); server.kill(); server.wait()
warns = collections.Counter(re.sub(r'[0-9a-f]{12,}|127\.0\.0\.1:\d+|RUSH\d\d|\d+(\.\d+)?', '#', l[13:])[:420] for l in log.splitlines() if ' WARN ' in l and 'holds copies of the bag: equip slot' not in l);      # that one is this script's own count of a bag, which a real game has right
found = collections.Counter(); where = collections.Counter()
for g in games:
    c = json.load(open(D + '/accounts/%s.json' % g.xuid, encoding='utf-8-sig'))['Characters'][0]; lists = [('bag', c['Items']), ('aside', c.get('Aside') or [])]
    if not MONGO: lists += [('storage', c['MagStored']), ('shop', [x['Item'] for x in (c.get('Shop') or {'Out': []})['Out'] if x])]
    for w, l in lists:
        for x in l:
            if x['Code'] == SABER and x.get('CritAtp'): found[x['CritAtp']] += 1; where[w] += 1
if MONGO:
    m = mission_drops.Mongo('127.0.0.1', 49709)
    for g in games:
        for d in m.cmd(DB + '-Mags', {'find': g.name, 'batchSize': 100})['cursor']['firstBatch']:
            for w, l in (('storage', d.get('storage') or []), ('shop', (d.get('shop') or {}).get('items') or []), ('sold, on the way', [x['item'] for x in (d.get('shop') or {}).get('sales') or []])):
                for x in l:
                    if x.get('critAtp'): found[x['critAtp']] += 1; where[w] += 1
down = {struct.unpack_from('<I', b, 0)[0] for b in floor.values() if struct.unpack_from('>I', b, 4)[0] == SABER}; twice = [k for k, n in found.items() if n > 1]; gone = sorted(marks - set(found)); bad = 0
def check(ok, what): global bad; bad += not ok; print(('ok   ' if ok else 'BAD  ') + what)
check(not ended, 'the server stood it'); check(not out, 'nobody was thrown out in %d s (%d: %s)' % (SECONDS, len(out), out[:6])); check(not warns, 'the server warned of nothing: %s' % ''.join('\n      %d x %s' % (n, w) for w, n in warns.most_common(8)))
check(not misses, 'every place asked for came: %d loads, the slowest %s%s' % (len(took), sorted(took)[-3:], ''.join('\n      %s in %s asked for %s, waited %d s, %s: %s' % (m[1], m[3], m[4], m[5], 'THE TRIP BEGAN AND NEVER ENDED' if any(x[2] == '021B' and x[0] > 0 for x in m[6]) else 'no trip began', ' '.join(x[1] + x[2] for x in m[6])[-160:]) for m in misses[:8])))
check(not twice, 'no saber exists twice (%s)' % twice[:8]); print('     of %d sabers %d are there: %s; not found %s' % (len(marks), len(found), dict(where), gone[:12])); check(not gone, 'and none is lost')
print('PASS' if not bad else 'FAIL'); sys.stdout.flush(); os.environ.get('KEEP') or shutil.rmtree(D, ignore_errors=True); drop(); os._exit(bad > 0)
