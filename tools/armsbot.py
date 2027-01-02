"""Gawik Vopa's Desert Arms Shop from end to end (added 2026-12-30; sheets/arms_shop.json): a fake player on a practice server of its own, which this starts, stops and starts again. His script is run word by word as the
game's interpreter does, his questions go to the server, and the bag is counted before and after, in the save and as the game itself would have it from the packets it gets.
  every page read and measured; every trade once, over restarts; and every way to cheat or to lose something: a thing short, a worn weapon, several of one, one on the palette, a full bag, two quick Yes, a Yes for another trade or
  without a look, another place, a line cut in the middle, the one special weapon an account, a weapon that can't get better, an old save; the bound parts not dropped.
usage: python -X utf8 tools/armsbot.py <account json holding a character> <PSUPrivateServer.exe> <empty folder for the server> <first port, 49000 up>"""
import atexit, base64, collections, copy, json, os, re, shutil, socket, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl      # noqa: E402
SRC, EXE, HOME, PORT = sys.argv[1:4] + [int(sys.argv[4])]
sheet = lambda n: json.load(open(os.path.join(HERE, '..', 'sheets', n + '.json'), encoding='utf-8'))
ARMS = sheet('arms_shop'); TRADES = {r['id']: r for r in ARMS['rows']}; TALK = ARMS['talk']; GROUPS = dict(ARMS['groups']); ASK = 0xE3
PEOPLE = [r for r in sheet('lobby_objects')['rows'] if r['id'] in ARMS['persons']]; PLACES = {z['id']: z for z in sheet('zones')['rows']}
SHOW, HAVE, STATE, TRADE = 2, 3, 4, 10; CLOSED, READY, MISSING, WORN, FULL, ONCE, BEST, CHANGED, DONE, DONE_ELEMENT = -1, 1, 2, 3, 4, 5, 6, 7, 8, 9
q = lambda what, which=0: which * 64 + what
LOG, SAVES = os.path.join(HOME, 'server.log'), os.path.join(HOME, 'accounts'); bad = 0; LOGS = []      # every start begins a new log
cmd = lambda p: '%02X%02X' % (p[4], p[5]); flat = lambda s: s.replace('\n', ' ')
label = lambda t: t['name'] + (' x%d' % t['count'] if t['count'] > 1 else '')
# how wide the game's font draws ' ' to '~', and its system window (tools/casinobot.py: 828F7F04, 822F1BB0)
WIDE = bytes.fromhex('0607080b0b090c060707080b0608060' '70b0b0b0b0b0b0b0b0b0b07070b0b0b0b0e0b0b0c0d0b0a0d0d05070b0a0f0c0d0b0d0c0b0a0c0b0f0b0a0b0707070b0807' '0a0a090a0a050a0a05050905' '0e0a0a0a0a0609060a090d08090907060708')
wide = lambda line: sum((WIDE[ord(c) - 32] if 32 <= ord(c) < 127 else 16) + 2 for c in line)


def ok(what, good, more=''):
    global bad; bad += not good; print(('ok   ' if good else 'FAIL ') + what, more if more != '' and not good else '', flush=True)


class Server:
    def __init__(self, **more):
        env = dict(os.environ, MELTY_NET_DIR=HOME, **more); env.pop('PSU_MONGO', None)
        self.p = subprocess.Popen([EXE, '--server'], cwd=HOME, env=env, stdout=open(os.path.join(HOME, 'out.log'), 'ab'), stderr=subprocess.STDOUT); atexit.register(self.p.kill)
        for _ in range(240):
            try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); return
            except OSError: time.sleep(.5)
        raise SystemExit('the server did not start')

    def stop(self, wait=5): time.sleep(wait); self.p.kill(); self.p.wait(); time.sleep(.5); LOGS.append(open(LOG, encoding='utf-8', errors='replace').read())      # the last saves are on their way for some seconds


def packet(cat, sub, size, chan=2): p = bytearray(size); p[0:4] = struct.pack('<I', size); p[4], p[5], p[6] = cat, sub, chan; return p


class Player:
    def __init__(self, name, xuid): self.name, self.xuid, self.s = name, xuid, None

    def file(self): return os.path.join(SAVES, self.xuid + '.json')
    def account(self):
        for _ in range(40):
            try: return json.load(open(self.file(), encoding='utf-8'))
            except (OSError, ValueError): time.sleep(.2)
        raise SystemExit('no save of ' + self.name)
    def me(self, a=None): return next(c for c in (a or self.account())['Characters'] if c['Name'] == self.name)
    def edit(self, change, all_of_it=None):      # only while the server is off
        a = self.account(); change(self.me(a)); all_of_it and all_of_it(a); open(self.file(), 'w', encoding='utf-8').write(json.dumps(a).replace('"/Date(', '"\\/Date(').replace(')/"', ')\\/"'))
    def bag(self): time.sleep(4); return self.me()['Items']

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
        if c == '020F': self.zone = bytes(p)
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
        self.seen, self.zone = [], None
        self.s = s = socket.create_connection(('127.0.0.1', PORT + 2), 5); s.settimeout(20); self.recv(); p = packet(2, 0x19, 100); p[0x2C:0x3D] = ('X' + self.xuid).encode(); s.sendall(p)
        self.gid, key = struct.unpack('<II', self.recv()[0x2C:0x34]); s.close(); self.s = s = socket.create_connection(('127.0.0.1', PORT + 3), 5); s.settimeout(20); self.recv()
        p = packet(2, 0x0D, 60); p[0x2C:0x34] = struct.pack('<II', self.gid, key); s.sendall(p); self.recv()
        if create:
            block = bytearray(base64.b64decode(json.load(open(SRC, encoding='utf-8'))['Characters'][0]['Block'])); block[:0x40] = self.name.encode('utf-16-le').ljust(0x40, b'\0'); p = packet(0x0D, 2, 324); p[0x30:0x144] = block; s.sendall(p)
        p = packet(2, 0x0B, 52); p[49] = 0 if create else 1; s.sendall(p); self.until('0A0A') if create else [self.recv(), self.recv()]; s.sendall(packet(2, 0x1C, 44)); self.loaded(); return self

    def loaded(self): self.until('0236'); self.s.sendall(packet(8, 0x15, 44)); self.until('0A06'); self.quiet(.3)
    def leave(self): self.s.close(); time.sleep(.7)

    def script(self):
        a = nbl.part(self.zone[self.zone.find(b'NMLB'):]); F = {f['name']: bytes(a['body'][f['pos']:f['pos'] + f['size']]) for f in a['files']}; sb = F['script.bin']; size, packed = struct.unpack('>II', sb[:8]); t = nbl.prs(sb[0x1C:0x1C + packed], size)
        rs, ns = struct.unpack('>II', t[4:12]); names = [t[0xC + rs + 32 * i:0xC + rs + 32 * i + 32].split(b'\0')[0].decode() for i in range(ns // 32)]; out, r = {}, 0
        while True:
            at = 0xC + r; nxt, = struct.unpack('>I', t[at:at + 4]); n, _, links = struct.unpack('>III', t[at + 0x24:at + 0x30]); k = struct.unpack('>%dI' % (links * 2), t[at + 0x30 + n:at + 0x30 + n + links * 8])
            out[t[at + 4:at + 0x24].split(b'\0')[0].decode()] = (list(struct.unpack('>%dI' % (n // 4), t[at + 0x30:at + 0x30 + n])), {k[i + 1]: names[k[i]] for i in range(0, len(k), 2)})
            if not nxt: break
            r = nxt
        b = F['text.bin']; n = (struct.unpack_from('<I', b, 12)[0] - 12) // 4; return out, [b[o:].decode('utf-16-le', 'ignore').split('\0')[0] for o in struct.unpack_from('<%dI' % n, b, 12)]

    def send_ask(self, value): p = packet(0x0D, 4, 72); p[0x2C:0x3C] = b'work'.ljust(16, b'\0'); p[0x3C], p[0x3D] = 3, 2; p[0x40:0x42] = struct.pack('<H', ASK); p[0x44:0x48] = struct.pack('<i', value); self.s.sendall(p)
    def ask(self, value): self.send_ask(value); return struct.unpack('<i', self.until('0D04')[0x44:0x48])[0]

    def talk(self, *picks, then=None):
        """His talk as the game runs it: what he says and shows. picks: the choices, None = B. then: done once, before the last pick is given."""
        z = PLACES[self.at]; who = next(r for r in PEOPLE if r['place'] == self.at)['talk']; code, links = self.S['EVENT.coli_unit%04d_npc%03d' % (z['map'], who)]; T = self.T; st, i, said, picks, pad = [], 0, [], list(picks), 0; sg = lambda v: v - (1 << 32) if v >> 31 else v
        while True:
            x = code[i]; i += 1
            if x == 0:
                assert not st and pad == 0 and not picks, ('left on the stack %s, the pad %d, choices %s, said %s' % (st, pad, picks, said[-4:])); self.quiet(.3); return said
            if x == 2: st.append(sg(code[i])); i += 1
            elif x == 3: st.append(struct.unpack('>f', struct.pack('>I', code[i]))[0]); i += 1
            elif x == 4: b, a = st.pop(), st.pop(); st.append(a + b)
            elif x == 0x1B: st.pop()
            elif x == 0x1D: st.append(st[-2])
            elif x == 0x12: b, a = st.pop(), st.pop(); st.append(int(a == b))
            elif x == 0x56: pass
            elif x == 0x2C: i += 1 + sg(code[i])
            elif x == 0x2D: i += 1 + (sg(code[i]) if st.pop() == 0 else 0)
            elif x == 0x60: assert links[i] == 'q.work.partyworknum_set', links[i]; i += 1; v = st.pop(); assert st.pop() == ASK; st.append(self.ask(v))
            elif x == 0x61:
                k = code[i]; i += 1
                if k == 158: pad += 1
                elif k == 159: pad -= 1
                elif k == 343: assert st.pop() == who
                elif k == 102:      # a bubble: SEGA's words, no numbers
                    assert st.pop() == who; h, w = st.pop(), st.pop(); assert (w, h) == (.5, .25); t = T[st.pop()]; assert (st.pop(), st.pop(), st.pop()) == (0, 0, 0); said.append(t)
                elif k == 111:      # mes.system_win: the text, how many texts, floats, numbers, then the texts and the numbers, the first on top
                    t, ns, nf, ni = T[st.pop()], st.pop(), st.pop(), st.pop(); assert nf == 0; words = [T[st.pop()] for _ in range(ns)]; nums = [st.pop() for _ in range(ni)]
                    t = re.sub('[\uF620-\uF62F]', lambda m: words[ord(m.group(0)) - 0xF620], t); t = re.sub('[\uF600-\uF60F]', lambda m: str(nums[ord(m.group(0)) - 0xF600]), t)
                    assert len(t.split('\n')) <= 3 and all(wide(l) <= 324 for l in t.split('\n')) and not re.search('[\uE000-\uF8FF]', t), 'does not fit the window: %r %s' % (t, [wide(l) for l in t.split('\n')]); said.append(t)
                elif k == 121:
                    assert st.pop() == 0; n, ask = st.pop(), T[st.pop()]; c = [T[st.pop()] for _ in range(n)]; assert n <= 8
                    if then and len(picks) == 1: then(); then = None
                    want = picks.pop(0) if picks else None; assert want is None or want in c, '%r is not in %s' % (want, c); said.append('? ' + ask + ' | ' + ' | '.join(c)); st.append(-1 if want is None else c.index(want))
                else: raise SystemExit('syscall %d' % k)
            else: raise SystemExit('word %x' % x)


GOODS = {r['item']: r for r in sheet('item_details')['rows']}
def thing(code, count=1, **k): return dict(BLANK, Id=0x7000 + next(NUMBERS), Code=int(code, 16), Name=NAMES.get(code, code), Count=count, Type=int(code[:2], 16), Equipped=0, Grind=0, Element=0, ElementPercent=0, OffPalette=1, **{}) | k
NUMBERS = iter(range(10 ** 6)); NAMES = dict({r['item']: r['name'] for r in sheet('item_catalog')['rows']}, **{r['item'].lower(): r['name'] for r in json.load(open('E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json', encoding='utf-8'))})
def needs(*ids): return [thing(c, n) for i in ids for c, _, n in TRADES[i]['needs']]
def merged(items):      # materials on one stack each, as a bag has them
    out = []
    for i in items:
        o = next((x for x in out if x['Code'] == i['Code'] and i['Type'] == 7), None)
        if o: o['Count'] += i['Count']
        else: out.append(i)
    return out
count = lambda bag: collections.Counter({c: n for c, n in sum((collections.Counter({i['Code'] & 0xFFFFFFFF: i['Count']}) for i in bag), collections.Counter()).items() if n})
def paid(ids, sign=1):
    c = collections.Counter()
    for i in ids:
        t = TRADES[i]
        for code, _, n in t['needs']: c[int(code, 16)] -= n
        c[int(t['item'], 16)] += t['count']
    return c
def moved(a, b): d = collections.Counter(b); d.subtract(a); return {k: v for k, v in d.items() if v}
def want(ids): return {k: v for k, v in paid(ids).items() if v}
def told(packets, bag):
    """The bag as the game has it after these packets: 010A kind 3 takes some off, 0106 action 0B puts in."""
    g = {i['Id']: [i['Code'] & 0xFFFFFFFF, i['Count']] for i in bag}
    for p in packets:
        if cmd(p) == '010A' and p[0x34] == 3:
            i = struct.unpack('<I', p[0x38:0x3C])[0]; g[i][1] -= p[0x36]; assert g[i][1] >= 0
            if not g[i][1]: del g[i]
        if cmd(p) == '0106' and p[0x35] == 0x0B: i, = struct.unpack('<I', p[0x3C:0x40]); code, = struct.unpack('>I', p[0x40:0x44]); n, = struct.unpack('<I', p[0x44:0x48]); g.setdefault(i, [code, 0])[1] += n
    return {k: tuple(v) for k, v in g.items()}
held = lambda bag: {i['Id']: (i['Code'] & 0xFFFFFFFF, i['Count']) for i in bag}


def with_bag(items, place='dagora-pub', **c):
    """The server off, the player's bag these things (beside what they wear), in the pub; the server on again."""
    global S
    S.stop(1); A.edit(lambda x: x.update(dict(dict(Items=worn + merged(items), Map=place, LastFieldMap=place, X=0, Y=0, Z=0, ClassPending=False, Aside=[]), **c))); S = Server(**MORE); here(A, place); return A.me()['Items']


def here(p, place='dagora-pub'):
    p.login(); at = struct.unpack('<III', next(x for x in p.seen if cmd(x) == '0205')[0x30:0x3C]); z = PLACES[place]
    if at[:2] != (z['zone'], z['map']): raise SystemExit('%s is in zone %d map %d' % (p.name, *at[:2]))
    p.at = place; p.S, p.T = p.script(); return p


def deal(t, *end, **k): return A.talk(TALK['shop'], GROUPS[t['group']], label(t), *end, **k)
YES, NO = 'Yes, trade them', 'No'; LEAVE = ('Back', 'Back', TALK['cancel'])


# ---- the story

if os.path.exists(HOME): shutil.rmtree(HOME)
os.makedirs(os.path.join(HOME, 'game', 'dev')); MORE = {}
IMPORTED = 'E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json'; shutil.copy2(IMPORTED, os.path.join(HOME, 'game', 'dev'))      # most of the parts are items of the host's own list: a server without it sets them aside
open(os.path.join(HOME, 'server.ini'), 'w').write('sheets_dir =\nrare_mission_percent = 0\nmongo_uri =\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\n' % (HOME.replace('\\', '/'), PORT, PORT + 1, PORT + 2, PORT + 3))
A = Player('GAWIKA', 'feedfacecafeed01'); S = Server(); A.login(True); A.leave(); S.stop(); first = A.me(); worn = [i for i in first['Items'] if i['Equipped']]; BLANK = dict(first['Items'][0], Technics=[], PpUsed=0, Disc=0, ArtLevel=0, GrindLimit=0, CritAtp=0, CritElement=0)
print('     worn:', [i['Name'] for i in worn], '| fields:', len(BLANK)); S = Server()
A.edit(lambda c: None, lambda a: a.pop('OnceTraded', None))      # an old save: no such field
bag = with_bag([])
t = A.talk(TALK['talk'], TALK['cancel']); print('     the zone is %d bytes' % len(A.zone)); ok('his zone file fits', len(A.zone) < 92160)
ok("SEGA's conversation, whole: greeting, Shop / Talk / Cancel, his talk, the goodbye", t[0] in (TALK['greet_man'], TALK['greet_woman']) and t[1].endswith(' | '.join((TALK['shop'], TALK['talk'], TALK['cancel']))) and t[2] == TALK['story'] and t[-1] == TALK['bye'], t); print('     greeted:', flat(t[0].split('\uf812')[0]))
ok('B at his first window is a goodbye as well', A.talk(None)[-1] == TALK['bye']); t = A.talk(TALK['shop'], 'How does it work?', 'Back', TALK['cancel']); ok('he explains how it works', sum(not x.startswith('? ') for x in t) == 6, t)
t = A.talk(TALK['shop'], None, None); ok('B goes back a window at a time', [x.split(' | ')[0] for x in t if x[:2] == '? '] == ['? Desert Arms Shop', '? What do you want to see?', '? Desert Arms Shop'], t)
for g, name in ARMS['groups']:      # with an empty bag: every page of every trade, and where to find each thing
    for r in [r for r in ARMS['rows'] if r['group'] == g]:
        t = deal(r, 'Where do I find it?', *LEAVE); pages = [x for x in t if x[:2] != '? '][1:-1]; n = len(r['needs']); need = [x for x in pages if ' You have:' in x]
        ok('%s: what it is, what it needs, what is there, where to find it' % label(r), pages[0] == r['gives'] and all('0 of %d %s' % (k, nm) in '\n'.join(need) for _, nm, k in r['needs']) and pages[-n:] == [ARMS['find'][nm] for _, nm, _ in r['needs']] and "don't have it all" in flat(pages[-n - 1]), pages)
time.sleep(4); ok('nothing moved by looking', count(A.me()['Items']) == count(bag), moved(count(bag), count(A.me()['Items']))); A.leave(); with_bag([], 'dagora-pub-2'); ok('upstairs he keeps the same shop', A.talk(TALK['talk'], TALK['cancel'])[2] == TALK['story'] and deal(TRADES['falclaw'], 'Back', *LEAVE)[-1] == TALK['bye']); A.leave()

# every trade once
extra = lambda: [thing('07010000', 5), thing('03010000', 3)]
for some in (['chainsawd', 'neiclaw', 'twin-neiclaws', 'falclaw', 'guld-milla', 'song-for-death', 'dallgunrod'], ['chain-edge', 'flowens-soul', 'jouuns-soul', 'ore-board', 'grinder-bases', 'edel-fucil']):
    start = with_bag(needs(*some) + extra()); lines = {}
    for i in some:
        old = count(A.me()['Items']) if False else None; t = lines[i] = deal(TRADES[i], YES, *LEAVE); ok('%s: a deal' % label(TRADES[i]), any("It's a deal" in x and 'You got: ' + label(TRADES[i]) in x for x in t), t)
    got = A.bag(); ok('counted: exactly what these %d trades take and give' % len(some), moved(count(start), count(got)) == want(some), (moved(count(start), count(got)), want(some)))
    ok('the game has the same bag from the packets', told(A.seen, start) == held(got), (told(A.seen, start), held(got))); ok('everything else is as it was', all(x in got for x in start if x['Id'] in {i['Id'] for i in worn} or x['Name'] in ('Photon', 'Monomate')))
    A.leave(); S.stop(); S = Server(**MORE); here(A); again = A.me()['Items']; ok('the same after a restart', held(again) == held(got)); A.leave()
    if 'falclaw' in some:
        new = {i['Name']: i for i in got if i['Type'] == 1 and i['Id'] not in {x['Id'] for x in start}}
        ok('elements: any for Chainsawd and Falclaw, fire for both Neiclaws, none for the rest', all(1 <= new[n]['Element'] <= 6 for n in ('Chainsawd', 'Falclaw')) and new['Neiclaw']['Element'] == new['Twin Neiclaws']['Element'] == 1 and all(not new[n]['Element'] for n in ('Guld & Milla', 'Song for Death', 'Dallgunrod')), {k: (v['Element'], v['ElementPercent']) for k, v in new.items()})
        ok('the new weapons are +0 and off the palette', all(v['Grind'] == 0 and v['OffPalette'] for v in new.values())); said_new = next(x for x in lines['falclaw'] if "It's a deal" in x); ok('he says what it became', said_new.endswith(' %d %%' % new['Falclaw']['ElementPercent']), said_new)
        print('\n     ONE TRADE AS IT APPEARS\n' + '\n     --\n'.join('       ' + x.replace('\uf812', '\n').replace('\n', '\n       ') for x in lines['neiclaw'][:14]) + '\n')
once = A.account(); ok('the account has had its special weapon', once.get('OnceTraded') == ['edel'], once.get('OnceTraded'))
start = with_bag(needs('edel-arrow', 'grinder-bases')); t = deal(TRADES['edel-arrow'], *LEAVE); ok('no second one, not even the other', any('One for each account' in flat(x) for x in t) and count(A.bag()) == count(start), t)
t = deal(TRADES['ore-board'], YES, *LEAVE); ok('the other goods for the same things still go', any("It's a deal" in x for x in t))
A.leave(); S.stop(); A.edit(lambda c: None, lambda a: a.update(OnceTraded=[])); S = Server(); start = with_bag(needs('edel-arrow')); t = deal(TRADES['edel-arrow'], YES, *LEAVE); ok('Edel Arrow: a deal', moved(count(start), count(A.bag())) == want(['edel-arrow'])); A.leave()

# to lose or to cheat
def same(start, what, more=''): ok(what, held(A.bag()) == held(start), (moved(count(start), count(A.me()['Items'])), more))
N, F, C = TRADES['neiclaw'], TRADES['falclaw'], TRADES['chainsawd']; W = N['item']
start = with_bag([i for i in needs('song-for-death') if i['Code'] != 0x07075200] + [thing('07075200', 98)]); t = deal(TRADES['song-for-death'], None, *LEAVE); ok('one seed short', any('98 of 99 Note Seed' in x for x in t) and any("don't have it all" in flat(x) for x in t)); ok('a Yes sent by hand', A.ask(q(TRADE)) == CHANGED); same(start, 'nothing gone'); A.leave()
start = with_bag([thing(W, Equipped=1)] + needs('neiclaw')[1:]); t = deal(N, *LEAVE); ok('a worn weapon: he says so', any('You have it equipped' in x for x in t), t); A.ask(q(STATE)); ok('and a Yes by hand is refused', A.ask(q(TRADE)) in (CHANGED, WORN)); same(start, 'nothing gone'); A.leave()
weak, strong, close = thing(F['item'], Grind=3, Element=2, ElementPercent=20), thing(F['item'], Grind=0, Element=1, ElementPercent=60), thing(F['item'], Element=3, ElementPercent=10)
pal = bytearray(base64.b64decode(first['Palette'])) if first.get('Palette') else bytearray(0x48); pal = pal if len(pal) >= 0x48 else pal.ljust(0x48, b'\0'); pal[4:8] = struct.pack('<I', close['Id']); close['OffPalette'] = 0
start = with_bag([strong, close, weak] + needs('falclaw')[1:], Palette=base64.b64encode(bytes(pal)).decode()); t = deal(F, NO, *LEAVE); ok('several: he shows the very one, what is lost, and how to keep it', any('Falclaw +3\nIce 20 %' in x for x in t) and any('It is ground' in x for x in t) and any('You have 2 more' in x for x in t) and any('No? Then keep' in x for x in t), t); same(start, 'a No takes nothing')
t = deal(F, YES, *LEAVE); got = A.bag(); ok('he took the one he showed, not the strong one nor the one on the palette', {i['Id'] for i in start} - {i['Id'] for i in got} >= {weak['Id']} and {strong['Id'], close['Id']} <= {i['Id'] for i in got}); A.leave()
start = with_bag([thing(C['item'], Grind=0, Element=4, ElementPercent=75)] + needs('chainsawd')[1:]); deal(C, YES, *LEAVE); g = next(i for i in A.bag() if i['Code'] == int(C['item'], 16)); ok('stronger, and never past the most', g['ElementPercent'] == ARMS['better_most'], g['ElementPercent']); A.leave()
MORE = {'PSU_TEST_ARMS_ROLL': '20'}; start = with_bag([thing(C['item'], Element=4, ElementPercent=30)] + needs('chainsawd')[1:] + needs('falclaw')[1:] + [thing(F['item'], Element=2, ElementPercent=60)]); deal(C, YES, *LEAVE); deal(F, YES, *LEAVE); g = {i['Name']: i for i in A.bag()}; MORE = {}
ok('bad luck: Chainsawd is 10 above the old one all the same, Falclaw is not (SEGA\'s way)', (g['Chainsawd']['ElementPercent'], g['Falclaw']['ElementPercent']) == (40, 20), (g['Chainsawd']['ElementPercent'], g['Falclaw']['ElementPercent'])); A.leave()
start = with_bag([thing(C['item'], Element=4, ElementPercent=80)] + needs('chainsawd')[1:]); t = deal(C, *LEAVE); ok('one that can not get better is not taken', any('strong as it gets' in x for x in t), t); same(start, 'nothing gone'); A.leave()
G = TRADES['grinder-bases']; start = with_bag([thing('07074400', 2), thing('07074300', 2)] + [thing(W) for _ in range(58 - len(worn))]); t = deal(G, *LEAVE); ok('a full bag: he says so', len(start) == 60 and any('Your bag is full' in x for x in t), (len(start), t)); same(start, 'nothing gone'); A.leave()
start = with_bag(needs('grinder-bases') + [thing(W) for _ in range(58 - len(worn))]); deal(G, YES, *LEAVE); ok('a full bag in which the trade itself makes room', moved(count(start), count(A.bag())) == want(['grinder-bases'])); A.leave()
start = with_bag([thing(c, 2 * n) for c, _, n in G['needs']]); A.ask(q(SHOW, G['number'])); ok('ready', A.ask(q(STATE)) == READY); A.send_ask(q(TRADE)); A.send_ask(q(TRADE)); r = [struct.unpack('<i', A.until('0D04')[0x44:0x48])[0] for _ in range(2)]; ok('two quick Yes: one trade', r == [DONE, CHANGED] and moved(count(start), count(A.bag())) == want(['grinder-bases']), r)
now = A.me()['Items']; A.ask(q(SHOW, G['number'])); ok('a Yes without a look: refused', A.ask(q(TRADE)) == CHANGED); A.ask(q(STATE)); A.ask(q(SHOW, N['number'])); ok('a look at one, a Yes for another: refused', A.ask(q(TRADE)) == CHANGED)
ok('no such trade, no such question', (A.ask(q(SHOW, 63)), A.ask(q(TRADE)), A.ask(q(40)), A.ask(-7)) == (0, CLOSED, CLOSED, CLOSED)); same(now, 'nothing gone'); A.leave()
start = with_bag(needs('grinder-bases'), 'dagora-1'); ok('from another place: no answer', {A.ask(q(SHOW, G['number'])), A.ask(q(STATE)), A.ask(q(TRADE))} == {CLOSED}); same(start, 'nothing gone'); A.leave()
start = with_bag([thing(W, Grind=2, Element=1, ElementPercent=20), thing(W, Element=1, ElementPercent=30)] + needs('neiclaw')[1:])


def drop(i):
    p = packet(1, 5, 76); p[0x34], p[0x35], p[0x37] = next(k for k, x in enumerate(A.me()['Items']) if x['Id'] == i['Id']), 5, i['Type']; p[0x38:0x3C] = struct.pack('<I', i['Id']); p[0x3C:0x4C] = struct.pack('<Ifff', 1, 0, 0, 0); A.s.sendall(p); A.quiet(.6)
t = deal(N, YES, *LEAVE) if False else None; A.ask(q(SHOW, N['number'])); A.ask(q(STATE)); weak = next(i for i in start if i['Grind'] == 2); drop(weak); r = A.ask(q(TRADE)); got = A.bag(); ok('the shown one put down before the Yes: another one is not taken instead', r == CHANGED and moved(count(start), count(got)) == {int(W, 16): -1}, (r, moved(count(start), count(got)))); A.leave()
start = with_bag(needs('edel-arrow')); harp = next(i for i in start if i['Name'] == 'Edel Harp'); drop(harp)
if any(cmd(x) == '021B' for x in A.seen): A.s.sendall(packet(2, 0x1C, 44)); A.loaded()
same(start, 'the Edel parts are bound: not dropped'); A.leave()
cut = 0
for _ in range(4):      # the line cut right after the Yes: all of it or nothing
    start = with_bag(needs('guld-milla')); A.ask(q(SHOW, TRADES['guld-milla']['number'])); A.ask(q(STATE)); A.send_ask(q(TRADE)); time.sleep(.02 * cut); A.s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('hh', 1, 0)); A.s.close(); time.sleep(5); m = moved(count(start), count(A.me()['Items'])); cut += 1
    ok('the line cut after a Yes: %s' % ('traded' if m else 'as before'), m in ({}, want(['guld-milla'])), m); here(A); ok('   and so it is when they come back', moved(count(start), count(A.me()['Items'])) == m); A.leave()
S.stop(); log = '\n'.join(LOGS); w = [l for l in log.splitlines() if ' ERR' in l or 'xception' in l or ' WARN ' in l and ('arms' in l or 'inventory check' in l or 'took away' in l)]; ok('no fault in the log', not w, w[:5]); print('     trades in the log:', log.count('arms shop: GAWIKA gave'))
print('FAILED: %d' % bad if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
