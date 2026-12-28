"""A clear that pays Meseta, and the server killed as it pays (added 2026-12-27): tools/paybot.py plays the practice mission under the name of one that pays; the moment the end (0C09) reaches the game the server is ended, 0 to
60 ms or some seconds later. The server is started once more, as after any crash, and the save read: Meseta, class points and the things for an S must be there
once, all of them or (killed before anything reached the disk) none, in the file and in MongoDB's record, and the file never behind it.
usage: paykill.py <exe folder> <account json> <first port> <rows file> <rounds> <mission that pays>; run.sh PAY=<rounds> starts it"""
import collections, json, os, random, shutil, socket, struct, subprocess, sys, threading, time
EXE, SRC_, PORT_, ROWS, ROUNDS, NAME_ = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6]; HERE_ = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE_, '..', '..'); sys.path.insert(0, TOOLS); import mission_drops
DB_ = 'PSUCopySavePay%d' % PORT_; D = os.path.join(os.environ['PSU_RUN_W'], 'paykill%d' % PORT_).replace('\\', '/'); M_ = mission_drops.Mongo('127.0.0.1', 49709); R_ = random.Random(PORT_); lost = wrong = kept = 0
def drop(): [M_.cmd(x['name'], {'dropDatabase': 1}) for x in M_.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == DB_ or x['name'].startswith(DB_ + '-')]
def fresh():
    drop(); shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/game/dev'); shutil.copy(os.environ['ITEMS'], D + '/game/dev/Imported Items.json'); r = json.loads(open(ROWS, encoding='utf-8').read().replace('Card Check', NAME_))
    [M_.insert(DB_ + '-Missions', k, v) for k, v in r['lists'].items() if v]; open(D + '/server.ini', 'w').write('mongo_uri = mongodb://127.0.0.1:49709\nmongo_db = %s\nmax_players = 12\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\nsave_threads = 2\n' % (DB_, D, PORT_, PORT_ + 1, PORT_ + 2, PORT_ + 3))
def start():
    env = dict(os.environ, MELTY_NET_DIR=D); env.pop('PSU_MONGO', None); p = subprocess.Popen([EXE + '/PSUPrivateServer.exe', '--server'], env=env, cwd=D, stdout=open(D + '/o.txt', 'ab'), stderr=subprocess.STDOUT)
    for _ in range(900):
        try: socket.create_connection(('127.0.0.1', PORT_ + 3), 1).close(); time.sleep(.5); return p
        except OSError: time.sleep(.2)
os.environ.update(PSU_LOGIN_PORT=str(PORT_ + 2), PSU_GAME_PORT=str(PORT_ + 3), MELTY_NET_DIR=D); PAY = open(os.path.join(TOOLS, 'paybot.py'), encoding='utf-8').read()
for k in range(1, ROUNDS + 1):
    fresh(); server = start(); sys.argv = ['paybot.py', SRC_, '127.0.0.1', '49709', DB_, D + '/accounts', NAME_, 'C']; wait = (0, .004, .008, .012, .02, .06, .5, 3, 3.1, 6)[(k - 1) % 10]; ns = {'__name__': 'paybot', '__file__': os.path.join(TOOLS, 'paybot.py'), 'seen': []}
    ns['killer'] = lambda ns=ns: (([time.sleep(.0005) for _ in iter(lambda: any(ns['cmd'](p) == '0C09' for p in list(ns['seen'])[-60:]), True)], time.sleep(wait), server.kill()))
    code = PAY.replace("start = save()\n", "start = save()\nimport threading; threading.Thread(target=killer, daemon=True).start()\n", 1); why = ''
    try: exec(compile(code, 'paybot.py', 'exec'), ns)
    except (Exception, SystemExit) as e: why = '%s %s' % (type(e).__name__, e)
    p = next((q for q in ns['seen'] if ns['cmd'](q) == '0C09'), None)
    if p is None: print('no clear:', why, open(D + '/server.log', encoding='utf-8', errors='replace').read()[-600:]); server.kill(); wrong += 1; break
    server.wait(20); b = p[0x34:]; meseta, points = struct.unpack('<I', b[0x8C:0x90])[0], struct.unpack('<H', b[0x5F6:0x5F8])[0]; server = start()
    server.kill(); server.wait()
    f = next(os.path.join(D, 'accounts', x) for x in os.listdir(D + '/accounts') if ns['XUID'] in x.lower() and x.endswith('.json')); now = ns['money'](open(f, 'rb').read()); was = ns['start']; due = {t['item']: t['count'] for t in ns['GIVE']} if b[0] == 3 else {}
    rec = next(iter(M_.cmd(DB_, {'find': 'PSU', 'filter': {'_id': os.path.basename(f)[:-5]}})['cursor']['firstBatch']), None); d = rec['characters'][0] if rec else None; have = collections.Counter()
    for i in (d or {}).get('items') or []: have['%08x' % (int(i['code']) & 0xFFFFFFFF)] += i['count']
    got = now[0] - was[0], sum(now[1]) - sum(was[1]), tuple(now[2].get(c, 0) - was[2].get(c, 0) for c in due); base_ = (int(d['meseta']) - was[0], sum(d['classPoints']) - sum(was[1]), tuple(have[c] - was[2].get(c, 0) for c in due)) if d else None
    full, nothing = (meseta, points, tuple(due.values())), (0, 0, tuple(0 for _ in due)); good = got == full and base_ in (full, nothing, None); none = got == nothing and base_ in (nothing, None); kept += good; lost += none and not good; wrong += not good and not none; print('%2d killed %2.0f ms after the end was told: told %s; in the file %s, in MongoDB %s%s' % (k, wait * 1000, full, got, base_, '' if good else ' (none of it)' if none else ' WRONG')); sys.stdout.flush()
drop(); shutil.rmtree(D, ignore_errors=True); print('%s: %d clears, %d paid once, %d not yet on the disk, %d in part or twice' % ('PASS' if not wrong else 'FAIL', ROUNDS, kept, lost, wrong)); os._exit(wrong > 0)
