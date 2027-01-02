"""The weekly job from end to end (added 2026-12-30; sheets/weekly_jobs.json): fake players on a practice server of its own, which this starts, stops and starts again. Emun Ohka's script is run word by word as the game's
interpreter does, her questions go to the server, and boxes are broken in two of the saved missions by the hits a game sends.
  hired, turned down first; the chat bubble's flag for each player by itself; rocks count and nothing else does, in two missions, over a restart, for the one who breaks them in a party; lines at 25, 50, 75 and 100; a full bag;
  the pay; a second try in the same week; the next week again; unfinished work gone, pay earned before Monday waiting; the ???+10 on C and S weapons at the grind menu; not dropped, not sold.
usage: python -X utf8 tools/weeklybot.py <account json holding a character> <PSUPrivateServer.exe> <missions json: lists and boxes, as PSU_TEST_MISSIONS> <empty folder for the server> <first port> [the game's DATA folder]"""
import atexit, base64, json, os, re, shutil, socket, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, quest_list_patch      # noqa: E401, E402
SRC, EXE, FILE, HOME, PORT = sys.argv[1:5] + [int(sys.argv[5])]; DATA = sys.argv[6] if len(sys.argv) > 6 else None
sheet = lambda n: json.load(open(os.path.join(HERE, '..', 'sheets', n + '.json'), encoding='utf-8'))
LIST = quest_list_patch.values(); JOBS = sheet('weekly_jobs'); JOB = JOBS['rows'][0]; GOAL, FLAG = JOB['goal'], JOBS['chat_mark']['flag']; PAY = int(JOB['pay_item'], 16)
HER = next(n for n in sheet('talk_npcs')['rows'] if n['id'] == JOB['npc']); SAID = dict(HER['counter_lines']); PLACE = next(z for z in sheet('zones')['rows'] if z['id'] == HER['place'])
DOORS = sheet('doors')['rows']; ZONES = {z['id']: z for z in sheet('zones')['rows']}
doc = json.load(open(FILE, encoding='utf-8')); MISSIONS = {m['_id']: m for m in doc['lists']['Missions']}; ROCKY = ('gareki', 'robozan', 'landmarkobj')
LOG, SAVES = os.path.join(HOME, 'server.log'), os.path.join(HOME, 'accounts'); bad = 0
cmd = lambda p: '%02X%02X' % (p[4], p[5])


def ok(what, good, more=''):
    global bad; bad += not good; print(('ok   ' if good else 'FAIL ') + what, more if more != '' and not good else '', flush=True)


# ---- the server

class Server:
    def __init__(self, weeks=0):
        env = dict(os.environ, MELTY_NET_DIR=HOME, PSU_TEST_MISSIONS=FILE, PSU_TEST_WEEKS=str(weeks), PSU_TEST_LEVEL='100'); env.pop('PSU_MONGO', None)
        self.p = subprocess.Popen([EXE, '--server'], cwd=HOME, env=env, stdout=open(os.path.join(HOME, 'out.log'), 'ab'), stderr=subprocess.STDOUT); atexit.register(self.p.kill)
        for _ in range(240):
            try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); return
            except OSError: time.sleep(.5)
        raise SystemExit('the server did not start')

    def stop(self, wait=5):      # the last saves are on their way for some seconds
        time.sleep(wait); self.p.kill(); self.p.wait(); time.sleep(.5)


def save_of(who): return os.path.join(SAVES, who.xuid + '.json')
def read(who):
    for _ in range(40):
        try: return json.load(open(save_of(who), encoding='utf-8'))
        except (OSError, ValueError): time.sleep(.2)
    raise SystemExit('no save of ' + who.name)
def person(a, who): return next(c for c in a['Characters'] if c['Name'] == who.name)
def edit(who, change): a = read(who); change(person(a, who)); open(save_of(who), 'w', encoding='utf-8').write(json.dumps(a).replace('"/Date(', '"\\/Date(').replace(')/"', ')\\/"'))      # only while the server is off; the days as the server writes them
def job(who): return next((j for j in person(read(who), who).get('Jobs', []) if j['Job'] == JOB['id']), None)


# ---- a player

def packet(cat, sub, size, chan=2): p = bytearray(size); p[0:4] = struct.pack('<I', size); p[4], p[5], p[6] = cat, sub, chan; return p


class Player:
    def __init__(self, name, xuid): self.name, self.xuid, self.s = name, xuid, None

    def exact(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c: raise SystemExit(self.name + ': connection closed')
            b += c
        return b

    def recv(self):
        built, have = None, 0
        while True:
            head = self.exact(8); p = head + self.exact(struct.unpack('<I', head[:4])[0] - 8)
            if p[4] != 0x0B: break
            total, at = struct.unpack('<II', p[8:16])
            if at == 0: built, have = bytearray(total), 0
            built[at:at + len(p) - 16] = p[16:]; have += len(p) - 16
            if have >= total: p = bytes(built); break
        c = cmd(p); self.seen.append(p)
        if c == '022D': self.s.sendall(packet(2, 0x2E, 60))
        if c == '1205': flag, off = struct.unpack('<II', p[0x2C:0x34]); (self.flags.discard if off else self.flags.add)(flag); self.flips.append((flag, not off))
        if c == '0304' or c[:2] == '03': self.chat.append(bytes(p[0x2C:]).decode('utf-16-le', 'ignore'))
        if c == '020F': self.zone = bytes(p)
        if c == '0D04' and p[0x3C] == LIST['kind']: self.lists.append((time.time(), bytes(p[0x48:])))      # the list of active quests (quest_list.json)
        if c == '0228': self.news.append((time.time(), struct.unpack('<II', p[0x2C:0x34]), bytes(p[0x34:]).decode('utf-16-le').split('\0')[0]))
        return p

    def until(self, want):
        while True:
            p = self.recv()
            if cmd(p) == want: return p

    def quiet(self, wait=.4):
        self.s.settimeout(wait)
        try:
            while True: self.recv()
        except socket.timeout: pass
        finally: self.s.settimeout(20)

    def login(self, create=False):
        self.seen, self.flags, self.flips, self.chat, self.zone, self.lid = [], set(), [], [], None, None; self.lists, self.news = [], []
        self.s = s = socket.create_connection(('127.0.0.1', PORT + 2), 5); s.settimeout(20); self.recv(); q = packet(2, 0x19, 100); q[0x2C:0x3D] = ('X' + self.xuid).encode(); s.sendall(q)
        self.gid, key = struct.unpack('<II', self.recv()[0x2C:0x34]); s.close(); self.s = s = socket.create_connection(('127.0.0.1', PORT + 3), 5); s.settimeout(20); self.recv()
        q = packet(2, 0x0D, 60); q[0x2C:0x34] = struct.pack('<II', self.gid, key); s.sendall(q); self.recv()
        if create:
            block = bytearray(base64.b64decode(json.load(open(SRC, encoding='utf-8'))['Characters'][0]['Block'])); block[:0x40] = self.name.encode('utf-16-le').ljust(0x40, b'\0'); q = packet(0x0D, 2, 324); q[0x30:0x144] = block; s.sendall(q)
        q = packet(2, 0x0B, 52); q[49] = 0 if create else 1; s.sendall(q); self.until('0A0A') if create else [self.recv(), self.recv()]; s.sendall(packet(2, 0x1C, 44)); self.loaded(); return self

    def loaded(self, mission=False):
        self.flags.clear(); self.lid = struct.unpack('<H', self.until('0236')[8:10])[0]; self.s.sendall(packet(8, 0x14 if mission else 0x15, 44)); self.until('1202' if mission else '0A06'); self.quiet(.3)

    def leave(self): self.s.close(); time.sleep(.7)

    def warp(self, quest, zone, mp, entry, mission=False): q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', quest, zone, mp, entry); self.s.sendall(q); self.loaded(mission)

    # -- her script

    def script(self):
        a = nbl.part(self.zone[self.zone.find(b'NMLB'):]); F = {f['name']: bytes(a['body'][f['pos']:f['pos'] + f['size']]) for f in a['files']}; sb = F['script.bin']; size, packed = struct.unpack('>II', sb[:8]); t = nbl.prs(sb[0x1C:0x1C + packed], size)
        rs, ns = struct.unpack('>II', t[4:12]); names = [t[0xC + rs + 32 * i:0xC + rs + 32 * i + 32].split(b'\0')[0].decode() for i in range(ns // 32)]; out, r = {}, 0
        while True:
            at = 0xC + r; nxt, = struct.unpack('>I', t[at:at + 4]); n, _, links = struct.unpack('>III', t[at + 0x24:at + 0x30]); k = struct.unpack('>%dI' % (links * 2), t[at + 0x30 + n:at + 0x30 + n + links * 8])
            out[t[at + 4:at + 0x24].split(b'\0')[0].decode()] = (list(struct.unpack('>%dI' % (n // 4), t[at + 0x30:at + 0x30 + n])), {k[i + 1]: names[k[i]] for i in range(0, len(k), 2)})
            if not nxt: break
            r = nxt
        b = F['text.bin']; n = (struct.unpack_from('<I', b, 12)[0] - 12) // 4; return out, [b[o:].decode('utf-16-le', 'ignore').split('\0')[0] for o in struct.unpack_from('<%dI' % n, b, 12)]

    def ask(self, number, value):
        p = packet(0x0D, 4, 72); p[0x2C:0x3C] = b'work'.ljust(16, b'\0'); p[0x3C], p[0x3D] = 3, 2; p[0x40:0x42] = struct.pack('<H', number); p[0x44:0x48] = struct.pack('<i', value); self.s.sendall(p)
        while True:
            a = self.until('0D04')
            if a[0x3C] == 3: return struct.unpack('<i', a[0x44:0x48])[0]

    def talk(self, *picks):
        """Her talk as the game runs it: what she says and asks. picks: the choices, None = B."""
        code, links = self.S['EVENT.coli_unit%04d_npc%03d' % (PLACE['map'], HER['talk'])]; T = self.T; st, i, said, picks, pad = [], 0, [], list(picks), 0; sg = lambda v: v - (1 << 32) if v >> 31 else v
        while True:
            x = code[i]; i += 1
            if x == 0:
                assert not st and pad == 0 and not picks, ('left on the stack %s, the pad %d, choices %s' % (st, pad, picks)); self.quiet(.3); return said
            if x == 2: st.append(sg(code[i])); i += 1
            elif x == 3: st.append(struct.unpack('>f', struct.pack('>I', code[i]))[0]); i += 1
            elif x == 0x1B: st.pop()
            elif x == 0x1D: st.append(st[-2])
            elif x == 0x12: b, a = st.pop(), st.pop(); st.append(int(a == b))
            elif x == 0x56: pass
            elif x == 0x2C: i += 1 + sg(code[i])
            elif x == 0x2D: i += 1 + (sg(code[i]) if st.pop() == 0 else 0)
            elif x == 0x60: assert links[i] == 'q.work.partyworknum_set', links[i]; i += 1; v = st.pop(); st.append(self.ask(st.pop(), v))
            elif x == 0x61:
                k = code[i]; i += 1
                if k == 158: pad += 1
                elif k == 159: pad -= 1
                elif k == 343: assert st.pop() == HER['talk']
                elif k == 102:      # mes.fukidasi_npc (822F10F8): who, height, width, then the text with its counts (822ED348)
                    assert st.pop() == HER['talk']; h, w = st.pop(), st.pop(); t, ns, nf, ni = T[st.pop()], st.pop(), st.pop(), st.pop(); assert ns == nf == 0; nums = [st.pop() for _ in range(ni)]
                    t = re.sub('[\uF600-\uF60F]', lambda m: str(nums[ord(m.group(0)) - 0xF600]), t); assert '{' not in t and len(t.split('\n')) <= 3 and all(len(l) <= 34 for l in t.split('\n')), t; said.append(t)
                elif k == 121:
                    assert st.pop() == 0; n, q = st.pop(), T[st.pop()]; c = [T[st.pop()] for _ in range(n)]; want = picks.pop(0) if picks else None; assert want is None or want in c, '%r is not in %s' % (want, c); said.append('? ' + q); self.choices = c; st.append(-1 if want is None else c.index(want))
                else: raise SystemExit('syscall %d' % k)
            else: raise SystemExit('word %x' % x)

    # -- in a mission

    def counter(self, name):
        m = MISSIONS[name]; d = next(d for d in DOORS if d['counter'] == m['counter']); z = ZONES[d['place']]; q = packet(8, 0x11, 60); q[0x2C] = 1; q[0x2E:0x38] = struct.pack('<HHHI', z['zone'], z['map'], d['entry'], m['counter']); self.s.sendall(q); self.until('0236'); self.s.sendall(packet(8, 0x15, 44)); self.s.sendall(packet(0xC, 5, 48)); self.until('0C06')

    def start(self, name):
        q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', MISSIONS[name]['quest']); self.s.sendall(q); assert self.until('0C02')[0x2C] == 0, 'the counter refused ' + name; self.block(name, 1)

    def block(self, name, n):
        b = next(b for b in doc['lists'][name + ' - Blocks'] if b['block'] == n); self.warp(MISSIONS[name]['quest'], *((0xFFFF,) * 3 if n == 1 else (n - 1, int(b['map'][8:12]), 0)), mission=True)

    def hit(self, target):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', self.lid or 0, target, 0); q[0x64:0x70] = struct.pack('<fff', 160, 0, 1000); self.s.sendall(q); return struct.unpack('<I', self.until('0E07')[0x64:0x68])[0]

    def smash(self, ids): return [i for i in ids if self.hit(i) & 0x20000]

    # -- the bag

    def bag(self): time.sleep(4); return person(read(self), self)['Items']
    def grinders(self): return sum(i['Count'] for i in self.bag() if i['Code'] & 0xFFFFFFFF == PAY)


def said(got, *keys):
    want = [p.replace('{all}', str(GOAL)) for k in keys for p in SAID[k]]
    return [re.sub(r'\d+', '#', x) for x in got] == [re.sub(r'\{\w+\}|\d+', '#', x) for x in want]


OFFER, YES, NO = 'Do you have work for me?', SAID['job-ask'][1], SAID['job-ask'][2]
def ask_her(p, *more): t = p.talk(OFFER, *more); return t[2:]      # without the greeting and the window
def here(p):
    """To Emun Ohka's city: a player who logs in is where they were last."""
    p.login(); at = struct.unpack('<III', next(x for x in p.seen if cmd(x) == '0205')[0x30:0x3C])
    if at[:2] != (PLACE['zone'], PLACE['map']): raise SystemExit('%s is in zone %d map %d' % (p.name, *at[:2]))
    p.S, p.T = p.script(); return p


def play(p, name, stop=10 ** 9):
    """Everything breakable of a mission, block by block; how many rocks it had by the maps' own files."""
    p.counter(name); p.start(name); n = 0
    for b in sorted(doc['lists'][name + ' - Blocks'], key=lambda b: b['block']):
        if b['block'] > 1: p.block(name, b['block'])
        mine = [x for x in doc['boxes'][name] if x['block'] == b['block']]; low = 0x400; broke = p.smash(range(low, low + 0x100)); n += sum(any(k in NAMES[b['map']].get(str(100 + int(x['model'])), '') for k in ROCKY) for x in mine)
        if n >= stop: break
    p.quiet(.5); return n


def out(p): p.quiet(); p.s.sendall(packet(0xC, 0x0E, 44)); p.until('0236'); p.s.sendall(packet(8, 0x15, 44)); p.quiet(.6); return p


# -- the list of active quests, against what the patch's own tool lays out

QUEST = next(q for q in quest_list_patch.sheet()['quests'] if q['id'] == JOB['id'])
def is_list(p, n=None, done=False, slides=False):
    lines = [] if n is None and not done else [(QUEST['done'], '', True), (QUEST['next'], '', True)] if done else [(QUEST['words'], '%d/%d' % (n, GOAL), False)]
    return bool(p.lists) and p.lists[-1][1] == quest_list_patch.message(lines, slides)
def says(p, text): b = text.encode('utf-16-le'); q = packet(3, 4, 0x44 + len(b) + 4 + 0x40); q[0x3F] = len(text) + 1; q[0x44:0x44 + len(b)] = b; p.s.sendall(q); p.quiet(.6)


# ---- the story

NAMES = json.load(open(os.environ.get('PSU_MAP_ROWS', 'E:/psu-work/psuteam/out/maprows.json')))
if os.path.exists(HOME): shutil.rmtree(HOME)
os.makedirs(HOME); game = os.path.join(HOME, 'game')
if DATA:      # the maps' own files, so that the server goes by the objects' names; without them it goes by the numbers
    scene = os.path.join(game, 'content', '0000000000000000', '534507E9', '00080000', '273E47091D5AA1211C9D63C11D5BC4FCC0DE7D7553', 'DATA', 'Scene'); os.makedirs(scene)
    for m in {b['map'] for k, v in doc['lists'].items() if k.endswith(' - Blocks') for b in v}: shutil.copy2(next(os.path.join(DATA, s, m + '.nbl') for s in ('Scene', 'Scene2') if os.path.exists(os.path.join(DATA, s, m + '.nbl'))), scene)
else: os.makedirs(game)
open(os.path.join(HOME, 'server.ini'), 'w').write('sheets_dir =\nrare_mission_percent = 0\nmongo_uri =\ngame_dir = %s\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\n' % (game.replace('\\', '/'), PORT, PORT + 1, PORT + 2, PORT + 3))
A, B = Player('WEEKLYA', 'feedfacecafeec01'), Player('WEEKLYB', 'feedfacecafeec02'); FIRST, SECOND = 'Mine Defense (Free)', 'Citadel of Sand 2'
S = Server(); A.login(True); A.leave(); B.login(True); B.leave(); S.stop()
for p in (A, B): edit(p, lambda c: c.update(Map=PLACE['id'], LastFieldMap=PLACE['id'], X=0, Y=0, Z=0, ClassPending=False))
S = Server(); here(A); here(B)
ok('her zone file fits', len(A.zone) < 92160, len(A.zone)); print('     the zone is %d bytes' % len(A.zone)); time.sleep(2.2); A.quiet(); B.quiet()
ok('the chat bubble is on for both, who never talked to her', FLAG in A.flags and FLAG in B.flags, (A.flags, B.flags))
ok('no quest yet: an empty list, sent once', is_list(A) and len(A.lists) == 1 and not A.news)
t = A.talk('What counts as a rock?', 'Where are many rocks?', 'What is a ???+10?', 'Leave')
ok('her greeting and what she tells a new player', t[0] == HER['greeting'] and [x for x in t if x[:2] != '? '][1:] == SAID['say-rocks'] + SAID['say-tips'] + SAID['say-grinder'], t)
B.quiet(); ok('the bubble went for the one who talked, not for the other', FLAG not in A.flags and FLAG in B.flags and (FLAG, False) not in B.flips)
t = ask_her(A, NO); ok('she offers the job, a no is a no', said([x for x in t if x[:2] != '? '], 'job-offer', 'job-no') and t[-2] == '? ' + SAID['job-ask'][0], t); ok('B at the window is no yes', said([x for x in ask_her(A, None) if x[:2] != '? '], 'job-offer', 'job-no'))
t = ask_her(A, YES); ok('hired', said([x for x in t if x[:2] != '? '], 'job-offer', 'job-hired'), t)
ok('nothing yet while she speaks', len(A.lists) == 1 and not A.news); told = time.time(); A.quiet(LIST['announce_seconds'] + 1.5)
ok("SEGA's announcement says it", [x[1:] for x in A.news] == [((LIST['announce_kind'], 2), QUEST['accepted'])], A.news)
ok('and when it is gone the list comes in from the right: 0/%d' % GOAL, len(A.lists) == 2 and is_list(A, 0, slides=True) and A.lists[-1][0] - A.news[-1][0] >= LIST['announce_seconds'] - .1, len(A.lists))
says(A, '/quests'); ok('/quests hides it', is_list(A)); says(A, '/quests'); ok('and shows it again', is_list(A, 0, slides=True)); A.lists.clear()
t = ask_her(A); ok('none broken yet', said(t, 'job-working') and '0 of %d' % GOAL in t[0].replace('\n', ' ') and str(GOAL) + ' more' in t[0], t)
ok('a second yes sent by hand changes nothing', A.ask(0xE2, 17) == -1); ok('no such job, no such question: no answer', (A.ask(0xE2, 32), A.ask(0xE2, 16 + 9), A.ask(0xE2, -5)) == (-1, -1, -1))
A.leave(); here(A); time.sleep(2.2); A.quiet(); ok('back again: no bubble any more', FLAG not in A.flags); B.leave(); here(B); time.sleep(2.2); B.quiet(); ok('for the other it stands there still', FLAG in B.flags)
ok('the list stands there after a login, without coming in', is_list(A, 0) and len(A.lists) == 1); A.lists.clear()
B.leave(); n = play(A, FIRST); print('     %s: %d rocks among %d boxes' % (FIRST, n, len(doc['boxes'][FIRST])))
time.sleep(4); ok('its rocks count, its other boxes and creatures do not', job(A)['Broken'] == n, (job(A), n)); total = n
loads = sum(cmd(x) == '1202' for x in A.seen); ok('the list counts every rock at once, and is sent no more than that: %d for %d rocks and %d blocks' % (len(A.lists), n, loads), is_list(A, n) and n <= len(A.lists) <= n + loads + 2)
n2 = play(out(A), SECOND); print('     %s: %d rocks among %d boxes' % (SECOND, n2, len(doc['boxes'][SECOND]))); total += n2; time.sleep(4); ok('a second mission goes on counting', job(A)['Broken'] == total, (job(A), total))
ok('a line in the chat at 25', any('25 of %d' % GOAL in x for x in A.chat) and not any('24 of' in x or '26 of' in x for x in A.chat)); A.leave(); S.stop()
S = Server(); p = here(A) if person(read(A), A)['LastFieldMap'] == PLACE['id'] else None
if p is None: S.stop(1); edit(A, lambda c: c.update(Map=PLACE['id'], LastFieldMap=PLACE['id'], X=0, Y=0, Z=0)); S = Server(); here(A)
t = ask_her(A); ok('after a restart she knows the count', said(t, 'job-working') and '%d of' % total in t[0].replace('\n', ' ') and '%d more' % (GOAL - total) in t[0], t)
while total < GOAL: total += play(A, SECOND if total + n2 >= GOAL or total % 2 else FIRST); out(A)
time.sleep(4); j = job(A); ok('the list says that it is done and where to go', is_list(A, done=True)); ok('it stops at %d and the pay waits' % GOAL, j['Broken'] == GOAL and j['Owed'] == j['Week'] > 0, j)
ok('lines at %s, and where to go' % JOB['tell_at'], all(any('%d of %d' % (k, GOAL) in x for x in A.chat) for k in JOB['tell_at'] if k > n + n2) and any(JOB['done_line'] in x for x in A.chat), [x for x in A.chat if 'Emun' in x]); A.leave(); S.stop()
keep = {}
def fill(c): keep['items'] = json.loads(json.dumps(c['Items'])); one = next(i for i in c['Items'] if i['Code'] >> 24 == 1); c['Items'] += [dict(one, Id=0x7000 + k, Equipped=0) for k in range(60 - len(c['Items']))]; c.update(Map=PLACE['id'], LastFieldMap=PLACE['id'], X=0, Y=0, Z=0)
edit(A, fill); S = Server(); here(A); t = ask_her(A); ok('a full bag: the pay stays with her', said(t, 'job-full') and A.grinders() == 0 and job(A)['Owed'] > 0, t); A.leave(); S.stop()
S_RANK, C_RANK = '01130602', next(r['item'] for r in sheet('item_details')['rows'] if r['item'].startswith('01') and bytes.fromhex(r['tail'])[6] == 1); S_RANK = next(r['item'] for r in sheet('item_details')['rows'] if r['item'].startswith('01') and bytes.fromhex(r['tail'])[6] == 4)
def empty(c): c['Items'] = keep['items'] + [dict(next(i for i in keep['items'] if i['Code'] >> 24 == 1), Id=0x7100 + k, Equipped=0, Code=int(code, 16), Name=code, Grind=g) for k, (code, g) in enumerate(((C_RANK, 0), (S_RANK, 0), (S_RANK, 9)))]
edit(A, empty); S = Server(); here(A); t = ask_her(A); ok('paid: the list goes', is_list(A)); ok('with room in it: paid, with what she says of the grinder', said(t, 'job-done') and A.grinders() == 1 and job(A)['Owed'] == 0, t)
t = ask_her(A); ok('a second try in the same week: come back on Monday', said(t, 'job-rest') and A.grinders() == 1, t); ok('a yes sent by hand does not start it again', A.ask(0xE2, 17) == -1)
# the grinder in the hand of a player: the grind menu's question, by the places in the bag
bag = A.bag(); at = lambda f: next(i for i, x in enumerate(bag) if f(x)); g = at(lambda x: x['Code'] & 0xFFFFFFFF == PAY)
def chance(k): q = packet(0x0A, 9, 0x30); q[0x2C], q[0x2D] = 1, g; q[0x2E:0x30] = struct.pack('<H', at(lambda x: x['Id'] == 0x7100 + k)); A.s.sendall(q); return struct.unpack('<H', A.until('0A09')[0x2E:0x30])[0]
ok('it grinds rank C and rank S from +0 for sure, +9 to +10 at 90 in 100', [chance(k) for k in range(3)] == [10000, 10000, 9000], [chance(k) for k in range(3)])
q = packet(1, 5, 76); q[0x34], q[0x35], q[0x37] = g, 5, 0x0F; q[0x38:0x3C] = struct.pack('<I', bag[g]['Id']); q[0x3C:0x4C] = struct.pack('<Ifff', 1, 0, 0, 0); A.seen.clear(); A.s.sendall(q); A.quiet(1)
if any(cmd(x) == '021B' for x in A.seen): A.s.sendall(packet(2, 0x1C, 44)); A.loaded()      # the bag as it was, by loading the place again
ok('it can not be dropped', A.grinders() == 1 and not any(cmd(x) == '0105' and x[0x35] == 0x10 for x in A.seen))
q = packet(1, 5, 60); q[0x34], q[0x35], q[0x37] = g, 8, at(lambda x: x['Id'] == 0x7101); q[0x38:0x3C] = struct.pack('<I', bag[g]['Id']); A.s.sendall(q); A.quiet(1); b = A.bag()
ok('ground: the S weapon is +1, the grinder used up', next(x for x in b if x['Id'] == 0x7101)['Grind'] == 1 and not any(x['Code'] & 0xFFFFFFFF == PAY for x in b)); A.leave(); S.stop()
S = Server(1); here(A); time.sleep(2.2); A.quiet(); ok('the next week: no list until she hires', is_list(A)); ok('the next week: %s bubble' % ('no' if JOB['mark'] == 'first_talk' else 'a'), (FLAG in A.flags) == (JOB['mark'] == 'each_week'))
t = ask_her(A, YES); ok('the next week she hires again', said([x for x in t if x[:2] != '? '], 'job-offer', 'job-hired'), t); A.leave(); here(B); ask_her(B, YES)
# a party in one copy: each their own rocks
here(A); q = packet(0x10, 0x0A, 0x70); q[0x2C:0x30] = struct.pack('<I', B.gid); A.s.sendall(q); i = B.until('100A'); q = packet(0x10, 0x0C, 0x80); q[0x2C:0x3C] = i[0x2C:0x3C]; q[0x3C] = 1; q[0x40:0x80] = i[0x3C:0x7C]; B.s.sendall(q); A.until('1005'); A.quiet(); B.quiet()
A.counter(FIRST); B.counter(FIRST); A.start(FIRST); B.lid = struct.unpack('<H', B.until('0236')[8:10])[0]; B.s.sendall(packet(8, 8, 48)); B.until('1202'); B.quiet(); A.quiet()
x = A.smash(range(0x400, 0x500, 2)); y = B.smash(range(0x401, 0x500, 2)); A.quiet(); B.quiet(); time.sleep(4); a, b = job(A)['Broken'], job(B)['Broken']; one = sum(int(z['model']) == 9 for z in doc['boxes'][FIRST] if z['block'] == 1)
ok('a party: every rock counts once, for who broke it', a + b == one and a and b, (a, b, one, A.lid, B.lid)); A.leave(); B.leave(); S.stop()
S = Server(2)
for p in (A, B): S.stop(1); edit(p, lambda c: c.update(Map=PLACE['id'], LastFieldMap=PLACE['id'], X=0, Y=0, Z=0)); S = Server(2)
here(A); ok("unfinished work is gone from the list with its week", is_list(A)); t = ask_her(A, YES); ok("unfinished work is gone with its week, and she hires anew", said([x for x in t if x[:2] != '? '], 'job-offer', 'job-hired') and '0 of' in ask_her(A)[0].replace('\n', ' '), t); A.leave(); S.stop()
def nearly(c): next(j for j in c['Jobs'] if j['Job'] == JOB['id'])['Broken'] = GOAL - 1
edit(A, nearly); S = Server(2); here(A); play(A, FIRST, 1); A.leave(); time.sleep(4); ok('done in the last hour of a week', job(A)['Owed'] > 0, job(A)); S.stop()
edit(A, lambda c: c.update(Map=PLACE['id'], LastFieldMap=PLACE['id'], X=0, Y=0, Z=0)); S = Server(4); here(A); t = ask_her(A); ok('two weeks later the pay is still there, and she says there is new work', said(t, 'job-done', 'job-late') and A.grinders() == 1, t)
t = ask_her(A, YES); ok('and gives it', said([x for x in t if x[:2] != '? '], 'job-offer', 'job-hired'), t); A.leave(); S.stop()
log = open(LOG, encoding='utf-8', errors='replace').read(); w = [l for l in log.splitlines() if ' WARN ' in l or ' ERR' in l or 'xception' in l]; ok('no fault in the log', not [l for l in w if 'talk' in l or 'weekly' in l or 'xception' in l], w[:5])
print('FAILED: %d' % bad if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
