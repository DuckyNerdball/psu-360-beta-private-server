"""The background saves under load (added 2026-12-27): 12 players buy and sell while MongoDB is fast, slow or away, and the server is killed at a random moment, again and again. After each: no file is older than the
database, and what the next login gives each player is compared with the last thing their game was told of (its answer had arrived), not only with the last save.
usage: savekill.py <exe folder> <account json> <first port> <threads: 1 | 2 | 0 = no such line, an older server> <kills> [seed] [age]      age: no kills, how old the files are at most after an action, that many seconds in each state
The server is this script's own (json and practice database PSUCopySaveK<port>, dropped at the end); run.sh starts it."""
import json, os, random, re, shutil, socket, struct, subprocess, sys, threading, time
EXE, ACC, PORT, THREADS, KILLS = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); R = random.Random(int(sys.argv[6]) if len(sys.argv) > 6 else PORT); AGE = 'age' in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', '..'); D = os.path.join(os.environ['PSU_RUN_W'], 'savekill%d' % PORT); DB = 'PSUCopySaveK%d' % PORT; N = 12
sys.path.insert(0, TOOLS); import mission_drops
def drop():
    m = mission_drops.Mongo('127.0.0.1', 49709); [m.cmd(x['name'], {'dropDatabase': 1}) for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == DB or x['name'].startswith(DB + '-')]
shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/game/dev'); os.makedirs(D + '/accounts'); drop(); shutil.copy(os.environ['ITEMS'], D + '/game/dev/Imported Items.json')
open(D + '/server.ini', 'w').write('mongo_uri = mongodb://127.0.0.1:%d\nmongo_db = %s\nmax_players = 12\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\nplanet_select = 0\n%s' % (PORT + 4, DB, D.replace('\\', '/'), PORT, PORT + 1, PORT + 2, PORT + 3, 'save_threads = %d\n' % THREADS if THREADS else ''))
ENV = dict(os.environ, MELTY_NET_DIR=D); os.environ.update(MELTY_NET_DIR=D, PSU_LOGIN_PORT=str(PORT + 2), PSU_GAME_PORT=str(PORT + 3)); ENV.pop('PSU_MONGO', None)

# ---- between the server and the practice MongoDB
mode, slow = 'fast', (.2, 1.5); links = set()
def pump(a, b, answers):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            if answers:
                if mode == 'slow': time.sleep(R.uniform(*slow))
                while mode == 'away': time.sleep(.05)
            b.sendall(d)
    except OSError: pass
    for x in (a, b):
        links.discard(x)
        try: x.close()
        except OSError: pass
def relay():
    S = socket.socket(); S.bind(('127.0.0.1', PORT + 4)); S.listen(50)
    while True:
        c, _ = S.accept()
        try: m = socket.create_connection(('127.0.0.1', 49709))
        except OSError: c.close(); continue
        links.update((c, m)); [threading.Thread(target=pump, args=q, daemon=True).start() for q in ((c, m, False), (m, c, True))]
threading.Thread(target=relay, daemon=True).start()

# ---- the server
server = None
import atexit; atexit.register(lambda: server and server.kill())
def start():
    global server
    server = subprocess.Popen([os.path.join(EXE, 'PSUPrivateServer.exe'), '--server'], env=ENV, cwd=D, stdout=open(D + '/stdout.txt', 'ab'), stderr=subprocess.STDOUT)
    end = time.time() + 180
    while time.time() < end:
        try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); time.sleep(.3); return
        except OSError:
            if server.poll() is not None: raise SystemExit('FAIL the server ended by itself')
            time.sleep(.2)
    raise SystemExit('FAIL the server did not start')
def kill(): server.kill(); server.wait()

# ---- the players: sixbot.py's own, twelve of them
sys.argv = ['sixbot.py', ACC, '127.0.0.1']; src = open(os.path.join(TOOLS, 'sixbot.py'), encoding='utf-8').read(); __file__ = os.path.join(TOOLS, 'sixbot.py')
exec(compile(src[:src.index('def settle(')], 'sixbot head', 'exec')); exec(re.search(r'^ROUTE = .*?\]$', src, re.M | re.S).group(0)); exec(compile(re.search(r'def walk\(P.*?(?=\n\n\n)', src, re.S).group(0), 'walk', 'exec')); LOGIN = compile(re.search(r'def login\(P.*?(?=\n\n\n)', src, re.S).group(0).replace('\n    P.arrive()', ''), 'login', 'exec'); exec(LOGIN)
exec(compile(re.search(r'def shop\(P.*?(?=\n\n\n)', src, re.S).group(0), 'shop', 'exec')); exec(re.search(r'^GRM_SHOP = .*', src, re.M).group(0)); exec(compile(re.search(r'def counter\(P.*?(?=\n\n\n)', src, re.S).group(0), 'counter', 'exec'))
class Bot(Player):
    def __init__(self, n):
        Player.__init__(self, n % 10); self.n, self.name, self.xuid = n, 'KILL%02d' % n, 'feedfaceca%s%02x' % (RUN, n)
        self.told, self.buy, self.stop, self.error = [], None, False, None      # told: (the time its game knew, Meseta), one for each answer
    def shopping(self):
        """Buys an item and sells it back, on and on."""
        try:
            while not self.stop:
                for kind in (2, 4):
                    q = packet(1, 0x0A, 0x3C); q[0x34], q[0x36], q[0x37] = kind, 1, 1 if kind == 2 else 0; q[0x38:0x3C] = struct.pack('<I', self.buy if kind == 2 else self.item); self.asked = kind; self.send(q)
                    p, _ = self.until('010A', 60)
                    if p[0x35] & 1: raise SystemExit('refused %d' % kind)
                    if kind == 2: self.item = struct.unpack('<I', p[0x3C:0x40])[0]
                    m = self.told[-1][1] + (-self.price if kind == 2 else self.back); self.told.append((time.time(), m)); self.asked = 0
                    self.until('0115', 60)
                    if self.meseta != m: raise SystemExit('Meseta %d, reckoned %d' % (self.meseta, m))
                    time.sleep(self.rand.uniform(.02, .4))
        except (OSError, SystemExit) as e: self.error = str(e)
bots = [Bot(n) for n in range(N)]
for b in bots: b.rand = random.Random(R.random()); b.price = b.back = b.g = None
def everyone(what):
    out = []
    def one(b):
        try: what(b)
        except (Exception, SystemExit) as e: out.append('%s: %s' % (b.name, e))
    t = [threading.Thread(target=one, args=(b,)) for b in bots]; [x.start() for x in t]; [x.join() for x in t]
    if out: time.sleep(4); print('\n'.join([l.strip()[:300] for l in open(D + '/server.log', encoding='utf-8', errors='replace') if 'DBG' not in l and (' ended' in l or ' ends' in l or 'WARN' in l or 'xception' in l or l.startswith('   at '))][-12:])); raise SystemExit('FAIL ' + '; '.join(out[:3]))
def numbers():
    """The save numbers: of each file, and of the database's record."""
    m = mission_drops.Mongo('127.0.0.1', 49709); d = {}
    for x in m.cmd(DB, {'find': 'PSU', 'projection': {'saveNumber': 1}, 'batchSize': 1000})['cursor']['firstBatch']: d[x['_id']] = x.get('saveNumber', 0)
    f = {}
    for b in bots:
        try: f[b.xuid] = json.load(open(D + '/accounts/%s.json' % b.xuid, encoding='utf-8-sig'))['SaveNumber']
        except OSError as e: f[b.xuid] = json.load(open(D + '/accounts/%s.json.tmp' % b.xuid, encoding='utf-8-sig'))['SaveNumber']
    return f, d
turn = threading.Lock()
def go_in(b, create=False):
    with turn: b.g and b.g.close(); b.meseta = None; login(b, create); b.until('021B')      # one after another: two signing in from one address at the same instant are taken for one
    b.arrive(); b.drain(.2)
def colony(b):
    b.say('/colony'); b.until('021B', 30); b.arrive()
    for _, at in ROUTE: walk(b, *at); b.until('021B', 30); b.arrive()

start(); everyone(lambda b: go_in(b, True)); time.sleep(8); kill()
for b in bots:
    p = D + '/accounts/%s.json' % b.xuid; t = open(p, encoding='utf-8-sig').read(); n = int(re.findall(r'"SaveNumber":(\d+)', t)[-1])
    t = re.sub(r'"Meseta":\d+', '"Meseta":90000000', t, count=1); t = re.sub(r'"SaveNumber":%d' % n, '"SaveNumber":%d' % (n + 1), t); open(p, 'w', encoding='utf-8').write(t)
start(); everyone(go_in); everyone(colony)
def at_counter(b):
    """At the shop's counter (every 25 kills another item: one of each kill may stay in the bag, and its place takes 30): buys one item, which says how much Meseta this login gave (b.gave), and sells every one it has of it."""
    want = counter(b, 'items'); b.buy = next(k for k, i in enumerate(want) if i['name'] == ('Dimate', 'Trimate')[globals().get('runs', 0) // 25 % 2]); b.back = None; b.price = want[b.buy]['price']; p = shop(b, 2, b.buy)
    if p is None: raise SystemExit('the first one was refused')
    b.item = struct.unpack('<I', p[0x3C:0x40])[0]; b.gave = b.meseta + b.price; had = b.meseta
    while shop(b, 4, b.item) is not None: b.back = b.back or b.meseta - had
stalls = []      # (when, seconds): the disk itself, seen by this script writing a small file the same way, for the losses that are the machine's
def probe():
    p = D + '/probe'
    while True:
        t0 = time.time()
        try:
            with open(p + '.tmp', 'w') as f: f.write('x' * 3000)
            os.replace(p + '.tmp', p)
        except OSError: pass
        took = time.time() - t0; took > .1 and stalls.append((t0, took)); time.sleep(.03)
threading.Thread(target=probe, daemon=True).start()
bad, runs, late = 0, 0, []
def account(b):
    """What this login gave: how many answers it is behind the last the game was told of. Less than none: an action whose answer the game never got."""
    now = b.gave; i = next((i for i in range(len(b.told) - 1, -1, -1) if b.told[i][1] == now), None)
    if i is None:
        ahead = b.told[-1][1] + (-(b.price or 0) if b.asked == 2 else (b.back or 0)); return -1 if b.asked and now == ahead else None
    return len(b.told) - 1 - i
everyone(at_counter)
if AGE:
    for b in bots: b.told = [(time.time(), b.meseta)]; b.asked = 0
    ts = [threading.Thread(target=b.shopping, daemon=True) for b in bots]; [t.start() for t in ts]; time.sleep(4)
    for m in ('fast', 'slow', 'away', 'fast'):
        mode = m; worst = {b.n: 0 for b in bots}; all_, end, seen = [], time.time() + KILLS, {b.n: len(b.told) for b in bots}
        while time.time() < end:
            for b in bots:
                try: at = os.stat(D + '/accounts/%s.json' % b.xuid).st_mtime
                except OSError: continue
                while seen[b.n] < len(b.told) and b.told[seen[b.n]][0] <= at + .002: seen[b.n] += 1
                if seen[b.n] < len(b.told): worst[b.n] = max(worst[b.n], time.time() - b.told[seen[b.n]][0])
            time.sleep(.001)
        print('threads %d, MongoDB %-4s for %d s: the oldest an action was without being in its file: %.3f s (each player: %s), %d actions, errors %s' % (THREADS, m, KILLS, max(worst.values()), ' '.join('%.2f' % x for x in worst.values()), sum(len(b.told) for b in bots), [b.error for b in bots if b.error][:2])); sys.stdout.flush()
    kill(); os.environ.get('KEEP') or shutil.rmtree(D, ignore_errors=True); drop(); os._exit(0)
for run in range(1, KILLS + 1):
    mode = 'fast'
    for b in bots: b.told = [(time.time(), b.meseta)]; b.asked = 0; b.stop = False; b.error = None
    ts = [threading.Thread(target=b.shopping, daemon=True) for b in bots]; [t.start() for t in ts]; how = []
    for _ in range(R.randint(1, 3)): mode = R.choice(('fast', 'slow', 'away')); s = R.uniform(.3, 6); how.append('%s %.1f' % (mode, s)); time.sleep(s)
    t = time.time(); kill()
    for x in ts: x.join(5)
    mode = 'fast'; f, d = numbers(); older = [x for x in f if f[x] < d.get(x, 0)]
    mode = 'away' if R.random() < .15 else 'fast'; how.append('| login ' + mode); start(); everyone(go_in); everyone(colony); everyone(at_counter); got = [account(b) for b in bots]
    lost = [(b.n, g, round(t - b.told[-g][0], 3)) for b, g in zip(bots, got) if g is not None and g > 0]; what = [b.name for b, g in zip(bots, got) if g is None]
    runs += 1; late += [x[2] for x in lost]; wrong = older or what or any(b.error and 'connection' not in b.error and 'forcibly' not in b.error and '10054' not in b.error and '10053' not in b.error for b in bots); bad += bool(wrong)
    print('%3d %-46s %3d answers; behind: %d players%s%s%s' % (run, ' '.join(how), sum(len(b.told) - 1 for b in bots), len(lost), ' (player, answers, seconds) %s' % lost[:4] if lost else '', '; FILE OLDER THAN DATABASE %s' % older if older else '', '; NOT A STATE IT EVER HAD %s %s' % (what, [(b.told[-3:], b.gave, b.asked) for b in bots if b.name in what][:1]) if what else '') + (' ERRORS %s' % [b.error for b in bots if b.error][:3] if wrong else '')); sys.stdout.flush()
    near = [round(x[1], 2) for x in stalls if x[0] + x[1] > t - 8 and x[0] < t + .1]; near and print('      the disk stood still just before the end (s):', near); stalls.clear()
    if mode == 'away' : mode = 'fast'; time.sleep(.5)
kill(); print('%s threads %d: %d kills, %d players each; %d wrong; %d logins behind what the game was told of, the oldest lost answer was %.3f s old' % ('PASS' if not bad else 'FAIL', THREADS, runs, N, bad, len(late), max(late or [0]))); sys.stdout.flush()
os.environ.get('KEEP') or shutil.rmtree(D, ignore_errors=True); drop(); os._exit(0)
