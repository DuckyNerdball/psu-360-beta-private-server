"""Fake players in a random dungeon (server/Data/Dungeons.cs; added 2026-12-30). Dev tool, never shipped.
accounts <accounts folder> <disc codes, |>: writes the accounts the test plays with (level 200): A holds discs with these codes, one more from before the codes (a number only) and one number handed in long ago; C has the first code handed in.
play <host> <the server's PSU_TEST_DUNGEONS folder> [rank]: A and B party up in Clad 6. A hands the first disc in; both read what is in it and find its line. A starts it, B comes along. They go through every block: what the file of the block holds must be the
description's creatures (the server writes each dungeon it draws into that folder) and the same for both; every fight, key, fence and door; the boss's gate, or the last fight where the boss is an ordinary creature. On the way: C starts the same code alone at the same time and has a dungeon of its own;
B falls, goes back to the lobby and comes back into the same run through the line at the counter; B's connection breaks, B signs in again, is invited again and comes in late. Discs that boxes leave are picked up and read. At the end the
result, the control room, and that nothing of the runs is left on the server's tables (server.log). usage as above, with PSU_LOGIN_PORT, PSU_GAME_PORT, PSU_LOG = the server's log"""
import base64, json, os, re, socket, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl                                                              # noqa: E402
sheet = lambda n: json.load(open(os.path.join(HERE, '..', 'sheets', n + '.json'), encoding='utf-8'))
D = sheet('infinity_discs'); RANKS = ['C', 'B', 'A', 'S', 'S2']
WEAPON = ('01030b02', 'Mugunburga')      # strong enough for the hardest bosses' defence
XUIDS = {'A': 'feedfacecafed0a1', 'B': 'feedfacecafed0b2', 'C': 'feedfacecafed0c3'}

if sys.argv[1] == 'accounts':
    folder, codes = sys.argv[2], sys.argv[3].split('|')
    for n, xuid in XUIDS.items():
        a = json.load(open(os.environ['PSU_TESTER'], encoding='utf-8')); c = a['Characters'][0]; a['Xuid'] = xuid; a.pop('LastLogin', 0); c.pop('Created', 0); name = 'DUNGEON' + n
        c['Block'] = base64.b64encode(name.encode('utf-16-le').ljust(0x40, b'\0') + base64.b64decode(c['Block'])[0x40:]).decode()
        c.update(Name=name, Level=200, Exp=84000000, ClassPoints=[0] * 14)
        weapon = {'Id': 0x5100, 'Code': int(WEAPON[0], 16), 'Count': 1, 'Type': 1, 'Name': WEAPON[1], 'Equipped': 1, 'Grind': 10}; c['Items'] = [weapon]
        if n == 'C': a['DiscMissions'] = codes[:1]
        if n == 'A':
            item = int(D['item'], 16); a['DiscCodes'] = [0]
            c['Items'] = [weapon] + [{'Id': 0x5000 + i, 'Code': item, 'Count': 1, 'Type': item >> 24, 'Name': D['item_name'], 'Disc': 1, 'DiscCode': k} for i, k in enumerate(codes + [''])]
        json.dump(a, open(os.path.join(folder, xuid + '.json'), 'w', encoding='utf-8'))
    sys.exit(0)

HOST, FOLDER = sys.argv[2], sys.argv[3]; RANK = sys.argv[4] if len(sys.argv) > 4 else 'C'
FULL = os.environ.get('PSU_SHORT') != '1'      # short: one party of one, straight through
PLACE = next(z for z in sheet('zones')['rows'] if z['id'] == D['door']['place'])
MAIN = next(d for d in sheet('doors')['rows'] if d['counter'] == D['at_counter'])
MENU = [r['id'] for r in sheet('counter_menu')['rows']].index(D['menu']) + 1
GATES = {r['id']: r for r in sheet('bosses')['rows']}
ROW_OF = {r['id']: r['row'] for r in sheet('enemies')['rows']}
bad = []


def check(what, ok, more=''):
    print('ok  ' if ok else 'BAD ', what, more if not ok else '')
    if not ok: bad.append(what)


def packet(cat, sub, size, chan=2):
    p = bytearray(size); p[0:4] = struct.pack('<I', size); p[4], p[5], p[6] = cat, sub, chan
    return p


def files(b):
    head, count, body = struct.unpack('>III', b[8:20]); at, out = (head + 0x7FF) & ~0x7FF, {}
    for i in range(count):
        e = 0x30 + i * 0x60; a, z = struct.unpack('>II', b[e + 0x30:e + 0x38])
        out[b[e + 0x10:e + 0x30].split(b'\0')[0].decode()] = b[at + a:at + a + z]
    return out


def lines(t):
    n = (struct.unpack('<I', t[12:16])[0] - 12) // 4
    return [t[struct.unpack('<I', t[12 + 4 * i:16 + 4 * i])[0]:].decode('utf-16-le', 'ignore').split('\0')[0] for i in range(n)]


def enemies_in(zone_file):
    """The groups of a 020F's enemy file: [[[(row, count) ...] a wave] a group]."""
    a = nbl.part(bytes(zone_file[52:])); f = next((x for x in a['files'] if x['name'].startswith('enemy')), None)
    if f is None: return []
    d = bytes(a['body'][f['pos']:f['pos'] + f['size']]); p = lambda o: struct.unpack('>I', d[o:o + 4])[0] - f['pos']
    root = struct.unpack('>I', d[8:12])[0]; gp, n = p(root), struct.unpack('>I', d[root + 4:root + 8])[0]; out = []
    for i in range(n):
        at, count = p(gp + 0x18 * i + 0x10), struct.unpack('>H', d[gp + 0x18 * i + 0x14:gp + 0x18 * i + 0x16])[0]
        out.append([[(struct.unpack('>H', d[p(at + 8 * w) + 0x24 * e:][:2])[0], struct.unpack('>H', d[p(at + 8 * w) + 0x24 * e + 0x10:][:2])[0]) for e in range(struct.unpack('>H', d[at + 8 * w + 4:at + 8 * w + 6])[0])] for w in range(count)])
    return out


class Player:
    def __init__(self, who):
        self.name, self.seen, self.more, self.mark = 'DUNGEON' + who, [], {}, 0
        self.s = socket.create_connection((HOST, int(os.environ.get('PSU_LOGIN_PORT', 12020))), 5); self.read()
        q = packet(2, 0x19, 100); q[0x2C:0x2C + 17] = ('X' + XUIDS[who]).encode(); self.s.sendall(q)
        self.gid, key = struct.unpack('<II', self.read()[0x2C:0x34]); self.s.close()
        self.s = socket.create_connection((HOST, int(os.environ.get('PSU_GAME_PORT', 12061))), 5); self.s.settimeout(15); self.read()
        q = packet(2, 0x0D, 60); q[0x2C:0x34] = struct.pack('<II', self.gid, key); self.s.sendall(q); self.read()
        self.s.sendall(packet(2, 0x0B, 52)); self.until('021B'); self.enter()
        self.s.sendall(packet(2, 0x1D, 48)); p = self.until('021E')
        places = {p[0x38 + i * 0x34:0x58 + i * 0x34].decode('utf-16-le').split('\0')[0]: struct.unpack('<I', p[0x30 + i * 0x34:0x34 + i * 0x34])[0] for i in range(struct.unpack('<I', p[0x2C:0x30])[0])}
        q = packet(2, 0x1F, 52); q[0x2C:0x34] = struct.pack('<II', places['Clad 6'], 0); self.s.sendall(q); self.until('021B'); self.enter()

    def exact(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c: raise SystemExit(self.name + ': connection closed')
            b += c
        return b

    def read(self):
        built = None
        while True:
            h = self.exact(8); p = h + self.exact(struct.unpack('<I', h[:4])[0] - 8)
            if p[4] == 0x0B:
                total, at = struct.unpack('<II', p[8:16])
                if at == 0: built, have = bytearray(total), 0
                built[at:at + len(p) - 16] = p[16:]; have += len(p) - 16
                if have < total: continue
                p = bytes(built)
            c = '%02X%02X' % (p[4], p[5])
            if c == '022D': self.s.sendall(packet(2, 0x2E, 60))
            self.seen.append((c, p)); return p

    def until(self, want):
        while True:
            p = self.read()
            if self.seen[-1][0] == want: return p

    def quiet(self, wait=0.4):
        at = len(self.seen); self.s.settimeout(wait)
        try:
            while True: self.read()
        except socket.timeout: pass
        self.s.settimeout(15)
        return self.seen[at:]

    def enter(self): self.s.sendall(packet(2, 0x1C, 44)); self.until('0236')

    def counter(self, number, entry):
        q = packet(8, 0x11, 60); q[0x2C] = 1; q[0x2E:0x38] = struct.pack('<HHHI', PLACE['zone'], PLACE['map'], entry, number); self.s.sendall(q); self.until('0236')
        return self.asked(number)

    def asked(self, number, menu=0):
        """[(mission, [(quest, title, words)])] of a counter's list."""
        q = packet(0xC, 5, 48); q[0x2C:0x30] = struct.pack('<I', menu << 16 | number); self.s.sendall(q)
        p = self.until('0C06'); n, size = struct.unpack('<H', p[0x2E:0x30])[0], struct.unpack('<I', p[0x30:0x34])[0]
        b = p[0x34 + ((n + 3) & ~3):0x34 + ((n + 3) & ~3) + size]; f = files(b); d, words = f['table.rel'], lines(f['text.bin']); root = struct.unpack('>I', d[8:12])[0]
        gp, qp, ng, nq = struct.unpack('>IIHH', d[root + 8:root + 20]); out, at = [], 0
        for i in range(ng):
            first, many, name = struct.unpack('>HHH', d[gp + i * 0x20:gp + i * 0x20 + 6]); here = struct.unpack('>4H', d[gp + i * 0x20 + 0x18:gp + i * 0x20 + 0x20])[3]
            if here: continue
            rows = []
            for k in range(first, first + many): rows.append((struct.unpack('>I', d[qp + 4 * k:qp + 4 * k + 4])[0],) + tuple(lines(files(f['%04d.nbl' % at])['text.bin'])[:4])); at += 1
            out.append((words[name], rows))
        return out

    def opened(self): self.counter(D['at_counter'], MAIN['entry']); return {n: r for n, r in self.asked(D['at_counter'], MENU) if is_code(n)}
    def codes(self): return self.counter(D['counter'], D['door']['entry'])
    def out(self): self.s.sendall(packet(8, 0x12, 44)); self.until('0236')
    def pick(self, quest): q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', quest); self.s.sendall(q); return self.until('0C02')[0x2C]
    def mission(self): p = [p for c, p in self.seen if c == '1015'][-1]; return struct.unpack('<I', p[0x2C:0x30])[0], lines(files(p[p.find(b'NMLB'):])['text.bin'])[0]

    # ---- in the dungeon
    def go(self, quest, zone, map_id, entry):
        self.mark = len(self.seen); q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', quest, zone, map_id, entry); self.s.sendall(q); self.until('0236'); return self.zone()
    def zone(self): return next(p for c, p in reversed(self.seen) if c == '020F')
    def loaded(self): self.s.sendall(packet(8, 0x14, 44)); self.until('1202')
    def place(self): p = next(p for c, p in reversed(self.seen) if c == '0205'); return struct.unpack('<II', p[0x30:0x38])
    def walk(self, x, y, z): q = packet(5, 3, 0x70); q[0x2C:0x30] = struct.pack('<I', self.gid); q[0x44:0x50] = struct.pack('<fff', x, y, z); self.s.sendall(q); self.quiet(0.12)
    def on(self, flag):
        v = [struct.unpack('<I', p[0x30:0x34])[0] for c, p in self.seen[self.mark:] if c == '1205' and struct.unpack('<I', p[0x2C:0x30])[0] == flag]
        return bool(v) and v[-1] == 0
    def hit(self, target, by=0, number=0):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', by, target, number); q[0x64:0x70] = struct.pack('<fff', 160, 0, 1000); self.s.sendall(q)
        p = self.until('0E07'); return struct.unpack('<I', p[0x64:0x68])[0], struct.unpack('<I', p[0x30:0x34])[0]
    def beat(self, target, most=6000):
        for n in range(most):
            if self.hit(target)[0] & 0x20000: return n + 1
        return 0


is_code = lambda name: name.startswith(D['title'].split('{0}')[0]) and name.endswith(D['title'].split('{0}')[1])
said = lambda got: ' / '.join(p[0x44:].decode('utf-16-le', 'ignore').split('\0')[0] for c, p in got if c == '0304')
part = lambda key, block: [r for r in DESC.get(key) or [] if r.get('block', 1) == block]


def describe(quest):
    """The dungeon the server drew for this run."""
    global DESC, BLOCKS
    DESC = json.load(open(os.path.join(FOLDER, '%d.json' % quest), encoding='utf-8')); BLOCKS = sorted(DESC['blocks'], key=lambda b: b['block'])
    like = DESC['extra']['boss'].get('like')
    if like: BLOCKS[-1]['boss'] = next(g for g, r in GATES.items() if r['place'] == like)


out_there = lambda zone, block: [e['_id'] for e in part('enemies', block) if bytes(0x18) + struct.pack('>f', e['wake']) + bytes(0x38) + struct.pack('>f', e['walk']) in zone]      # the groups that still wake for somebody (one that is done has no reach)
map_of = lambda b: int(b['map'][8:12])


def join(a, b):
    q = packet(0x10, 0x0A, 0x70); q[0x2C:0x30] = struct.pack('<I', b.gid); a.s.sendall(q); i = b.until('100A')
    q = packet(0x10, 0x0C, 0x80); q[0x2C:0x3C] = i[0x2C:0x3C]; q[0x3C] = 1; q[0x40:0x80] = i[0x3C:0x7C]; b.s.sendall(q); a.until('1005'); b.until('1005'); a.quiet(); b.quiet()


def waves_of(e):
    """A group as its enemy file must have it."""
    w = e.get('waves') or [{'enemies': e['enemies']}]
    if e.get('waveSequencing') and not e.get('waves'): w = [{'enemies': [x]} for x in e['enemies']]
    return [[(ROW_OF[x['enemy']], x.get('count', 1)) for x in v['enemies']] for v in w]


def fight_boss(p, r):
    """As the game's gate and boss report themselves (roomplaybot.py); hits until one of them is its death."""
    name = bytes([2, 4, 0, 0, 0x64, 0, r['boss'], 0xFF, 0xFF, 0xFF, 0, 0])
    def say(sub, size, tail=b''): q = packet(0x11, sub, size); q[0x2C:0x38] = name; q[0x38:0x38 + len(tail)] = tail; p.s.sendall(q)
    say(5, 0x44, struct.pack('<3f', *r['pos'])); say(0x12, 0x38); p.until('1113'); say(2, 0x40, struct.pack('<IHH', 0, 1, 0)); say(6, 0x38); p.quiet(1.0)
    for n in range(1, 30001):
        at = len(p.seen)
        if p.hit(r['hit_ids'][0] + 2)[0] & 0x20000 or any(c in ('1109', '110A', '110B') and q[0x48] == 3 for c, q in p.seen[at:]): return n
    return 0


ENEMY, LEVELS = {r['id']: r for r in sheet('enemies')['rows']}, {r['level']: r for r in sheet('enemy_levels')['rows']}
BONUS = {r['kind']: r['steps'] for r in D['bonuses']}


def numbers(p, kind, target):
    """The health of the first creature: its level's, times its own rate, times the rank's percent and the code's; a boosted one has more."""
    rank = DESC['mission']['ranks'][0]; lv = LEVELS[rank['enemyLevel']]; more = {b['kind']: b['percent'] for b in DESC['code']['bonuses']}; f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]
    q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', 0, target, 0); q[0x64:0x70] = struct.pack('<fff', 160, 0, 1000); p.s.sendall(q)
    a = p.until('0E07'); had = sum(struct.unpack('<I', a[at:at + 4])[0] for at in (0x34, 0x6C)); one = max(1, int(f32(lv['hp'] * f32(ENEMY[kind]['hp_rate'])))) if rank['enemyLevel'] > 1 else ENEMY[kind]['hp']
    if struct.unpack('<I', a[0x6C:0x70])[0] == 0: print('     the first creature fell at one blow: its health is not measured here'); return
    full = [max(1, int(one * b + 1e-6)) * (rank['hpPercent'] * (100 + more.get('hp', 0)) // 100) // 100 for b in (1, 2.5, 3)]
    check('a %s of level %d has %d HP: x %d %% by rank, %+d %% by the code%s' % (kind, rank['enemyLevel'], had, rank['hpPercent'], more.get('hp', 0), '' if had == full[0] else ', boosted'), had in full, full)


def play(p, bi, others=()):
    """Everything of one block that the player p can fight, break and open."""
    b = BLOCKS[bi]; n = b['block']; zone = p.zone(); got = enemies_in(zone)
    groups = [] if b.get('boss') else sorted(part('enemies', n), key=lambda e: e['_id']); want = [waves_of(e) for e in groups]
    check('block %d (%s): the creatures of the description, %d groups' % (n, b['map'], len(want)), got == want, (got, want))
    at, base = [], 0
    for waves in got:
        at.append(base); base += 30 if (sum(c for w in waves for _, c in w) if len(waves) > 1 else max(sum(c for _, c in w) for w in waves)) > 9 else 10
    taken = set(); left, keys, broke = list(range(len(groups))), [k for k in DESC['mission'].get('keys') or [] if k.get('block', 1) == n], 0
    boxes = part('boxes', n)
    if not b.get('boss'):
        for k, x in enumerate(boxes):
            if not x.get('waitsFlag'): broke += p.beat(0x400 + base + k, 12) > 0
    p.quiet(0.3)
    for turn in range(60):
        did = False
        for i in list(left):
            r = groups[i]
            if r.get('waitsFlag') and not p.on(r['waitsFlag']): continue
            if n == 1 and r['_id'].endswith('fight-1') and p.name == 'DUNGEONA': numbers(p, r['enemies'][0]['enemy'], 0x400 + at[i] + 1)
            for e in range(sum(c for w in got[i] for _, c in w)):
                if not p.beat(0x400 + at[i] + e + 1): raise SystemExit('block %d: creature %d of %s would not go down' % (n, e + 1, r['_id']))
            p.quiet(0.25); left.remove(i); did = True
            for o in others: o.quiet(0.05)
            if r.get('raisesFlag'): check('block %d: %s raises its flag %d' % (n, r['_id'], r['raisesFlag']), p.on(r['raisesFlag'])) if not p.on(r['raisesFlag']) else None
        for k in list(keys):
            if k.get('appears', 'fight') == 'fight' and any(groups[i]['_id'] == k.get('fight') for i in left): continue
            p.walk(k['x'], k['y'], k['z']); keys.remove(k); did = True
        for f in DESC['mission'].get('fences') or []:
            if f.get('block', 1) == n and f.get('terminal') and not f.get('afterFight'): p.walk(*(f['terminal'][c] for c in 'xyz'))
        for d in part('doors', n):
            if d['kind'] == 'door': p.walk(d['x'], d['y'], d['z'])
        for d in [d for d in part('doors', n) if d['kind'] == 'warp' and d['_id'] not in taken and (not d.get('waitsFlag') or p.on(d['waitsFlag']))]:      # a pad that is out: stepped on, it may let the next fight out
            p.walk(d['x'], d['y'], d['z']); q = packet(0xF, 0xA, 112); q[0x68:0x6B] = struct.pack('<HB', 14, 0); p.s.sendall(q); p.quiet(0.3); taken.add(d['_id']); did = True
        if not did: break
    check('block %d: every fight came out' % n, not left, [groups[i]['_id'] for i in left])
    if b.get('boss'):
        r = GATES[b['boss']['from'] if isinstance(b['boss'], dict) else b['boss']]
        way = struct.pack('>5H', r['intro_event'], r['event'], r['flag_start'], r['flag_defeat'], r['flag_end'])
        check('block %d: the gate of %s stands in the zone file' % (n, r['id']), way in zone)
        rounds = fight_boss(p, r); check('block %d: the boss falls (%d hits)' % (n, rounds), rounds > 0); t0 = time.time()
        while time.time() - t0 < 25 and not any(c == '0C09' for c, _ in p.seen): p.quiet(0.5)
    last = bi == len(BLOCKS) - 1; clear = any(c == '0C09' for c, _ in p.seen)
    check('block %d: %s' % (n, 'the mission is cleared' if last else 'not cleared yet'), clear == last)
    if last and boxes:
        p.quiet(0.5); first = 0x400 + base if not b.get('boss') else None
        falls = [p.beat(0x400 + base + k, 12) for k in range(len(boxes))]
        print('     boxes after the fight that break:', sum(1 for f in falls if f), 'of', len(boxes))
    return zone


def fall_and_back(p):
    """Falls, picks 'go back to the lobby', and comes back into the same run through the line at the counter."""
    lid = struct.unpack('<H', next(q for c, q in reversed(p.seen) if c == '0236')[8:10])[0]; rows = 0      # its attacks in turn: not each of a creature's hurts
    while rows < 4000 and not p.hit(lid, 0x401, rows % 8)[0] & 0x20000: rows += 1
    if rows < 4000: print('    ', p.name, 'is down after', rows + 1, 'blows')
    else: print('     NOTE: this level can not beat', p.name, 'down: only the way back and in again is tried')
    p.quiet(0.2); at = len(p.seen)
    for kind in (7, 8): q = packet(1, 0x10, 60); q[0x2C:0x30] = struct.pack('<I', p.gid); q[0x34] = kind; p.s.sendall(q)
    p.until('021B'); p.enter(); check('%s is back in the control room' % p.name, p.place() == (PLACE['zone'], PLACE['map']), p.place())


if os.environ.get('PSU_MANY'):      # started again and again and never gone into: each frees the one before, nothing piles up
    a = Player('C'); n = int(os.environ['PSU_MANY']); got = a.opened(); quests = []
    for i in range(n):
        lines_ = [r[RANKS.index(RANK)] for r in got.values()]; ok = a.pick(lines_[i % len(lines_)][0]) == 0; a.quiet(0.05); quests.append(a.mission()[0] if ok else None)
    check('%d starts, %d different numbers' % (n, len(set(quests))), None not in quests and len({q // 10 for q in quests}) == n, quests[:5]); a.out()
    a.s.close(); time.sleep(float(os.environ.get('PSU_TEST_DUNGEON_FREE', 2000)) / 1000 + 3); log = open(os.environ['PSU_LOG'], encoding='utf-8', errors='replace').read()
    print('     at most on the tables at once:', max(int(x) for x in re.findall(r'; (\d+) on the tables', log))); left = re.findall(r'off the tables, (\d+) left', log); check('all %d are off the tables' % len(left), len(left) == n and left[-1] == '0', left[-3:])
    print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))

a = Player('A')
if FULL:
    b = Player('B'); join(a, b); a.quiet()
rows = a.codes(); print('     the Code counter:')
for n, r in rows:
    for x in r: print('       ', n, '|', ' | '.join(repr(t) for t in x[1:]))
discs = [r for n, rs in rows for r in rs if r[1].startswith('Disc: ')]
check('three discs in the bag, each with its content; the one handed in long ago has a code now', len(discs) == 3 and any(n == 'Missions open now' for n, _ in rows), len(discs))
others = b.quiet() if FULL else []
check('the counter hears "not met" and stays open', a.pick(discs[0][0]) != 0)
mine = a.quiet(); print('     A reads:', said(mine))
if FULL: print('     B reads:', said(b.quiet()))
rest = [r for n, rs in a.asked(D['counter']) for r in rs]
check('one disc less, its mission open', len([r for r in rest if r[1].startswith('Disc: ')]) == 2)
a.out()
have = a.opened(); print('     A finds', {k: [x[1] for x in v] for k, v in have.items()})
name = next(k for k, v in have.items() if v[0][4] == discs[0][4]); line = have[name][RANKS.index(RANK)]
print('     the line of rank %s:' % RANK, line)
if FULL:
    theirs = b.opened(); check('B finds the same lines', theirs == have, theirs)
at = len(a.seen); check('A starts it', a.pick(line[0]) == 0); a.quiet(); print('     A reads:', said(a.seen[at:]))
quest, title = a.mission(); describe(quest); first_hp = None; print('     drawn:', [b['map'] for b in BLOCKS], 'level', DESC['extra']['level'], 'boss', DESC['mission']['location'], len(DESC['enemies']), 'groups')
check('the run is "%s", a quest of its own' % title, title.startswith(DESC['title']) and quest != line[0] and quest % 10 == RANKS.index(RANK), quest)
if FULL:
    b.quiet(1.0); check('B is given the same run', b.mission() == (quest, title), b.mission())
    c = Player('C'); alone = c.opened(); theirline = next(v for v in alone.values() if v[0][2] == line[2] and v[0][4] == line[4])[RANKS.index(RANK)]
    check('C starts the same code alone', c.pick(theirline[0]) == 0); c.quiet(); cq = c.mission()[0]; check('and has a dungeon of its own', cq != quest and cq // 10 != quest // 10, (cq, quest))
za = a.go(quest, 0xFFFF, 0xFFFF, 0xFFFF); a.loaded()
if FULL:
    b.until('0236'); b.loaded(); check('B was taken in with A, into the same block', b.place() == a.place() and enemies_in(b.zone()) == enemies_in(za))
    c.go(cq, 0xFFFF, 0xFFFF, 0xFFFF); c.loaded()
for bi in range(len(BLOCKS)):
    if bi:
        a.go(quest, bi, map_of(BLOCKS[bi]), 0); a.loaded()
        if FULL: b.go(quest, bi, map_of(BLOCKS[bi]), 0); b.loaded(); check('B came through the door: the same block', b.place() == a.place() and enemies_in(b.zone()) == enemies_in(a.zone()))
    if FULL and bi == 0:
        fall_and_back(b); b.opened(); b.until('0236'); b.loaded()
        check('B, back at the counter, is taken into the same run', b.mission()[0] == quest and b.place() == (0, map_of(BLOCKS[0])), (b.mission(), b.place()))
    if not FULL and bi == 1:
        fall_and_back(a); again = a.opened(); row = next(x for v in again.values() for x in v if x[0] == line[0])
        check('A, back at the counter, picks the line again and has the same run', a.pick(row[0]) == 0 and a.mission()[0] == quest, a.mission())
        a.go(quest, 0xFFFF, 0xFFFF, 0xFFFF); a.loaded(); check('block 1 as it was left', out_there(a.zone(), 1) == [], out_there(a.zone(), 1)); a.go(quest, 1, map_of(BLOCKS[1]), 0); a.loaded()
    if FULL and bi == 1:
        b.s.close(); time.sleep(1.5); a.quiet(); b = Player('B'); join(a, b); late = b.opened(); b.quiet(2.5)
        check('B signs in again, is invited and gets the run at the counter', b.mission()[0] == quest, b.mission())
        b.until('0236') if b.place() != (0, map_of(BLOCKS[0])) else None; b.loaded(); check('B comes in late, block 1, its fights done', b.place() == (0, map_of(BLOCKS[0])) and len(out_there(za, 1)) > 0 and out_there(b.zone(), 1) == [], (b.place(), out_there(za, 1), out_there(b.zone(), 1)))
        b.go(quest, 1, map_of(BLOCKS[1]), 0); b.loaded()
    play(a, bi, [b, c] if FULL else [])
if FULL: check('C is still in the first block of their own, nothing of it done', not any(x == '0C09' for x, _ in c.seen) and enemies_in(c.zone()) != [])
end = [p for x, p in a.seen if x == '0C09'][-1][0x34:]
rating, count, party, own = end[0], end[2], *struct.unpack('<II', end[4:12])
fell = struct.unpack('<III', end[0x10:0x1C])[1]; boost = DESC['code']['boost']; more = {b['kind']: b['percent'] for b in DESC['code']['bonuses']}; ri = RANKS.index(RANK); by, k = min(4, (boost - 1) // 10), min(8, (fell - 1) // 10)
pay = int([2, 4, 7, 9, 12][ri] * [490, 550, 600, 640, 670][by] * [.3, .5, .7, .9, 1.1, 1.3, 1.6, 1.9, 2.2][k] + 1e-6) * (100 + more.get('meseta', 0)) // 100; points = int([.8, 1.4, 2, 3.4, 4.5][ri] * [12, 14, 16, 18, 20][by] * [.3, .5, .7, .9, 1.1, 1.3, 1.5, 1.7, 1.9][k] + 1e-6) * (100 + more.get('points', 0)) // 100
got = struct.unpack('<I', end[0x8C:0x90])[0], struct.unpack('<H', end[0x5F6:0x5F8])[0]
check('the end as on the PSP: S, one line, %d of %d creatures, %d Meseta, %d type points' % (fell, struct.unpack('<I', end[0x10:0x14])[0], pay, points), rating == 3 and count == 1 and got == (pay, points), (rating, count, got))
print('     the end:', 'CBAS'[rating], own, 'of', party, 'lines', [struct.unpack('<III', end[0x10 + i * 16:0x1C + i * 16]) for i in range(count)], 'points', struct.unpack('<H', end[0x5F6:0x5F8])[0], 'Meseta', struct.unpack('<I', end[0x8C:0x90])[0]); print('     A reads:', said(a.seen[a.mark:])[-400:])
lying = [q for x, q in a.seen[a.mark:] if x == '0A02']; names = [q[0x2E:0x5C].decode('utf-16-le', 'ignore').split('\0')[0] for q in lying]; print('     lying there:', names)
discs = [q for q, n in zip(lying, names) if n == D['item_name']]
for q in discs:
    w = packet(1, 6, 92); w[0x35] = 6; w[0x3C:0x5C] = q[0x74:0x94]; at = len(a.seen); a.s.sendall(w); a.until('0106'); a.quiet(0.4); print('     A reads:', said(a.seen[at:]))
a.go(PLACE.get('quest', 0), PLACE['zone'], PLACE['map'], 0); check('A is back in the control room', a.place() == (PLACE['zone'], PLACE['map']), a.place())
held = len([r for n, rs in a.codes() for r in rs if r[1].startswith('Disc: ')]); a.out(); check('the %d discs found lie in the bag beside the two' % len(discs), held == 2 + len(discs), held)
if FULL:
    b.quiet(); b.go(PLACE.get('quest', 0), PLACE['zone'], PLACE['map'], 0); check('and B', b.place() == (PLACE['zone'], PLACE['map'])); c.s.close()
    # a disc from hand to hand: put down by A, picked up by B, handed in by B, each time with its own code
    words = lambda r: r[2:3] + r[4:5]; mine = [words(r) for n, rs in a.codes() for r in rs if r[1].startswith('Disc: ')]; a.out(); b.quiet(1.0); at = len(b.seen)
    q = packet(1, 5, 80); q[0x35], q[0x37] = 5, D and int(D['item'][:2], 16); q[0x38:0x4C] = struct.pack('<II3f', 0x5001, 1, 560.0, 0.0, 790.0); a.s.sendall(q); a.quiet(0.6); b.quiet(0.6)
    lies = [p for x, p in b.seen[at:] if x == '0A02']; check('A puts a disc down, B sees it', len(lies) == 1, [x for x, _ in b.seen[at:]])
    w = packet(1, 6, 92); w[0x35] = 6; w[0x3C:0x5C] = lies[-1][0x74:0x94]; at = len(b.seen); b.s.sendall(w); b.until('0106'); b.quiet(0.5); print('     B reads:', said(b.seen[at:]))
    rows = b.codes(); got = [r for n, rs in rows for r in rs if r[1].startswith('Disc: ')]; check('it is the same disc in B\'s bag, word for word', len(got) == 1 and words(got[0]) in mine, (got, mine))
    b.pick(got[0][0]); b.quiet(); after = [r for n, rs in b.asked(D['counter']) for r in rs]; check('B hands it in', any(words(r) == words(got[0]) for r in after if not r[1].startswith('Disc: ')) and not any(r[1].startswith('Disc: ') for r in after), after); b.out()
    b.s.close(); time.sleep(3); b = Player('B'); have = b.opened(); check('and has it after a new login', any(v[0][4] == got[0][4] and v[0][2] == got[0][2] for v in have.values()), list(have)); b.out()
time.sleep(float(os.environ.get('PSU_TEST_DUNGEON_FREE', 2000)) / 1000 + 2)
log = open(os.environ['PSU_LOG'], encoding='utf-8', errors='replace').read(); print('    ', '\n     '.join(x[-230:] for x in re.findall(r'.*dungeon \d.*', log)))
check('nothing of the runs is left on the tables', ', 0 left' in (re.findall(r'off the tables.*', log) or [''])[-1])
print('PASS' if not bad else 'FAIL', bad)
sys.exit(bool(bad))
