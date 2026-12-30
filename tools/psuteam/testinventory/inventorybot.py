"""The inventory manager on a practice server (added 2026-12-29; server/Data/InventoryDesk.cs, Servers/LobbyInventory.cs): look, give, delete, put back, for players in the game and away, with the server on and off. After every
change the whole account is compared with what it was before: only the thing itself may differ. The players and what they do are rushbot.py's.
usage: inventorybot.py <folder of PSUPrivateServer.exe> <account json> <first port> <rows file> <folder with Beside.exe> [json] [levels | rush <seconds>]; run.sh starts it. The database is PSUCopyInv<port>, dropped at the end."""
import os, sys
HERE = MINE = os.path.dirname(os.path.abspath(__file__)); args = sys.argv[:]; args[1] = os.path.abspath(args[1]); BESIDE = args[5]; RUSH = float(args[args.index('rush') + 1]) if 'rush' in args else 0
sys.argv = args[:5] + ['1'] + (['json'] if 'json' in args else []); code = open(HERE + '/../testrush/rushbot.py', encoding='utf-8').read(); code = code[:code.index('# ---- the accounts')].replace("'rush%d'", "'inv%d'").replace("'PSUCopyRush%d'", "'PSUCopyInv%d'")
__file__ = HERE + '/../testrush/rushbot.py'; sys.argv = [args[0], args[1], args[2], args[3], args[4], '1'] + (['json'] if 'json' in args else []); exec(code); __file__ = args[0]
import hashlib, hmac, urllib.request, uuid
bad = []
def ok(what, good, *more):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + ' '.join(str(m) for m in more)[:900])); sys.stdout.flush()
    if not good: bad.append(what)
floor = {}; did = collections.Counter(); PACE = 1; MAGCARD = 0x7E000000; NONE = 0xFFFFFFFF
RAPIER, SABER, GUN, SWORD, MACHINE, SHIELD, MATE, TRI = 0x01090200, 0x01090000, 0x01140000, 0x01010000, 0x01170200, 0x02010000, 0x03010000, 0x03010200
class Hears(Game):
    """What the game does with the messages that give and take: its own bag, what is in the hand, the palette rows."""
    def clear(s): super().clear(); s.said, s.worn, s.rows, s.pal = [], set(), {}, None
    def heard(s, p):
        c = '%02X%02X' % (p[4], p[5]); s.said.append((time.time(), c, p))
        if c != '0106' or p[0x35] != 0xB: super().heard(p)
        if c == '0A0A':
            n = min(p[0x2C], 60); at = lambda i: 0x170 + i * 0x24
            s.worn = {U(p, at(i) + 4) for i in range(n) if p[at(i)]}; s.rows = {U(p, at(i) + 4): p[at(i) + 1] for i in range(n)}; s.pal = [struct.unpack_from('>I', p, 0x38 + r * 4)[0] for r in range(6)]
        elif c == '0106' and U(p, 0x2C) == s.gid and p[0x35] == 0xB:
            i, k = U(p, 0x3C), U(p, 0x44); s.rows[i] = p[0x37]; v = s.bag.setdefault(i, [len(s.bag), struct.unpack_from('>I', p, 0x40)[0], 0]); v[2] += k
        elif c == '010A' and p[0x34] == 3 and not p[0x35] & 1 and U(p, 0x38) in s.bag:
            v = s.bag[U(p, 0x38)]; v[2] -= p[0x36]
            if v[2] <= 0: s.bag.pop(U(p, 0x38)); s.worn.discard(U(p, 0x38)); s.rows.pop(U(p, 0x38), 0)
        elif c == '0105' and U(p, 0x2C) == s.gid:
            i = U(p, 0x38)
            if p[0x35] == 1: s.worn.add(i)
            if p[0x35] == 2: s.worn.discard(i)
            if p[0x35] == 4: s.rows[i] = p[0x37]
    def since(s, t, *codes): return [(c, p) for a, c, p in list(s.said) if a >= t and (not codes or c in codes)]
KEY = lambda: open(D + '/save-key.bin', 'rb').read()
def post(ask, host='127.0.0.1', at=None, key=None, path='psu/inventory', raw=None):
    ask = json.dumps(ask); at = at or '%d %s' % (621355968000000000 + int(time.time() * 1e7), uuid.uuid4().hex); own = hmac.new(key or KEY(), b'inventory manager', hashlib.sha256).digest()
    body = raw if raw is not None else json.dumps({'ask': ask, 'at': at, 'proof': base64.b64encode(hmac.new(own, (ask + '\n' + at).encode(), hashlib.sha256).digest()).decode()}).encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://%s:%d/%s' % (host, PORT, path), body, {'Content-Type': 'application/json'}), timeout=120).read())
server = None
def start():
    global server
    env = dict(os.environ, MELTY_NET_DIR=D, PSU_TEST_MISSIONS=ROWS); env.pop('PSU_MONGO', None); server = subprocess.Popen([EXE + '/PSUPrivateServer.exe', '--server'], env=env, cwd=D, stdout=open(D + '/stdout.txt', 'ab'), stderr=subprocess.STDOUT)
    for k in range(900):
        try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); break
        except OSError: time.sleep(.2)
    time.sleep(1)
def stop():      # as the launcher ends it: every save first
    global server
    try: post(None, path='psu/stop', raw=b'{}')
    except Exception: pass
    try: server.wait(20)
    except subprocess.TimeoutExpired: server.kill(); server.wait()
    server = None
import atexit; atexit.register(lambda: server and server.kill())
def ask(**q):
    if server: return post(q)
    f = D + '/ask.json'; open(f, 'w', encoding='utf-8').write(json.dumps(q)); env = dict(os.environ, MELTY_NET_DIR=D)
    r = subprocess.run([BESIDE + '/Beside.exe', f], env=env, capture_output=True, text=True, encoding='utf-8'); return json.loads(r.stdout.splitlines()[-1]) if r.stdout.strip() else {'ok': False, 'text': r.stderr}
look = lambda g, slot=0: ask(what='look', xuid=g.xuid, slot=slot)
def give(g, code, count=1, grind=0, element=0, percent=0, go=True): return ask(what='give', xuid=g.xuid, slot=0, code='%08x' % code, count=count, grind=grind, element=element, percent=percent, go=go)
def pick(row, n=None): return dict({k: row[k] for k in ('where', 'key', 'code', 'name', 'mark', 'no') if k in row}, delete=n or row['count'])
def delete(g, *picks, go=True, reason='a test'): return ask(what='delete', xuid=g.xuid, slot=0, picks=list(picks), reason=reason, go=go)
changes = lambda g: ask(what='changes', xuid=g.xuid, slot=0)['changes']
undo = lambda no, go=True: ask(what='undo', no=no, go=go)
def rows(g, where=None, code=None): r = look(g); assert r['ok'], r; return [x for x in r['rows'] if (where is None or x['where'] == where) and (code is None or int(x['code'], 16) == code)]
path = lambda g: D + '/accounts/%s.json' % g.xuid
def norm(v):
    if isinstance(v, dict): return {k: norm(x) for k, x in v.items() if k not in ('LastLogin', 'lastLogin', 'SaveNumber', 'saveNumber', '_id') or k == '_id' and x == 'mag'}
    if isinstance(v, list): return [norm(x) for x in v] if any(v) else len(v)      # 32 empty room places: MongoDB gives them back as empty words
    if isinstance(v, float) and v == int(v): return int(v)
    return v if isinstance(v, (int, str, bool, type(None))) else str(v)
def saved(g, settle=True):
    """The account as both keep it: the file, and with MongoDB its record and the mag's document."""
    if settle and server: time.sleep(4.5)
    for k in range(60):
        try: f = json.load(open(path(g), encoding='utf-8-sig')); break
        except (OSError, ValueError): time.sleep(.1)
    r = {'file': norm(f)}
    if MONGO:
        m = mission_drops.Mongo('127.0.0.1', 49709); r['mongo'] = norm(next((d for d in m.cmd(DB, {'find': 'PSU', 'filter': {'_id': g.xuid}})['cursor']['firstBatch']), None)); r['mag'] = norm(next((d for d in m.cmd(DB + '-Mags', {'find': g.name, 'batchSize': 100})['cursor']['firstBatch']), None))
    return r
def differs(a, b, at=''):
    if type(a) is not type(b): return [(at, a, b)]
    if isinstance(a, dict): return [x for k in sorted(set(a) | set(b)) for x in ([(at + '.' + k, a.get(k, '-'), b.get(k, '-'))] if (k in a) != (k in b) else differs(a[k], b[k], at + '.' + k))]
    if isinstance(a, list):
        if len(a) != len(b):
            ka, kb = [json.dumps(x, sort_keys=True) for x in a], [json.dumps(x, sort_keys=True) for x in b]
            return [(at + ' gone', x, '') for x in a if json.dumps(x, sort_keys=True) not in kb] + [(at + ' new', '', x) for x in b if json.dumps(x, sort_keys=True) not in ka]
        return [x for i in range(len(a)) for x in differs(a[i], b[i], '%s[%d]' % (at, i))]
    return [] if a == b else [(at, a, b)]
def only(was, now, *allowed): return [d for d in differs(was, now) if not any(re.search(x, d[0]) for x in allowed)]
def raw(g):      # the character as the file has it; the server may be swapping it at that moment
    for k in range(100):
        try: return json.load(open(path(g), encoding='utf-8-sig'))['Characters'][0]
        except (OSError, ValueError): time.sleep(.05)
def things(g): return raw(g)['Items']
def palette(g): p = base64.b64decode(raw(g)['Palette'] or ''); return [struct.unpack_from('<I', p, i * 4)[0] for i in range(12)] + [struct.unpack_from('>I', p, 48 + i * 4)[0] for i in range(6)] if p else []
def account(g, items, pal=None, **more):
    base = json.load(open(SRC, encoding='utf-8')); base['Characters'] = base['Characters'][:1]; base.update(Xuid=g.xuid, SaveNumber=int(time.time() * 1000) - 60000, Gamertag='Tester %s' % g.name[-1]); c = base['Characters'][0]
    b = bytearray(base64.b64decode(c['Block'])); b[:0x40] = g.name.encode('utf-16-le').ljust(0x40, b'\0'); b[0x42] = 0; it = [dict({'Count': 1, 'Type': x['Code'] >> 24, 'Equipped': 0, 'PpUsed': 0, 'Technics': []}, **x) for x in items]
    p = struct.pack('<12I', *((pal or [NONE] * 12) + [NONE] * 12)[:12]) + struct.pack('>6I', *((pal or [])[12:] + [0] * 6)[:6])
    c.update(dict(Name=g.name, Block=base64.b64encode(bytes(b)).decode(), Items=it, Palette=base64.b64encode(p).decode() if pal is not None else '', Meseta=5000, Slot=0, RoomId=room_id(g.xuid), MagStats=[100, 0, 0, 0, 0], MagDue=MONGO, Arts=[{'Code': ART['Rising Strike'], 'Name': 'Rising Strike', 'Level': 1, 'Exp': 0}]), **more)
    t = json.dumps(base); open(path(g), 'w', encoding='utf-8').write(re.sub(r'"/Date\((-?\d+)\)/"', r'"\\/Date(\1)\\/"', t))
def it(i, code, name, **k): return dict({'Id': i, 'Code': code, 'Name': name, 'Count': 1, 'Type': code >> 24, 'Equipped': 0, 'PpUsed': 0, 'Technics': []}, **k)
shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/accounts'); os.makedirs(D + '/game/dev'); shutil.copy(os.environ['ITEMS'], D + '/game/dev/Imported Items.json'); drop()
if MONGO:
    m = mission_drops.Mongo('127.0.0.1', 49709); r = json.load(open(ROWS, encoding='utf-8')); [m.insert(DB + '-Missions', k, v) for k, v in r['lists'].items() if v]; [m.insert(DB + '-Boxes', k, v) for k, v in r['boxes'].items() if v and any(k == x['_id'] for x in r['lists']['Missions'])]
open(D + '/server.ini', 'w').write('sheets_dir =\nmongo_uri =%s\nmongo_db = %s\nmax_players = 12\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\nplanet_select = 0\n' % (' mongodb://127.0.0.1:49709' if MONGO else '', DB, D, PORT, PORT + 1, PORT + 2, PORT + 3))
exec(open(MINE + ('/rush.py' if RUSH else '/levels.py' if 'levels' in args else '/cases.py'), encoding='utf-8').read())
if server: server.kill(); server.wait()
if os.environ.get('KEEP'): shutil.copytree(D, os.environ['KEEP'], dirs_exist_ok=True)
shutil.rmtree(D, ignore_errors=True); drop(); print('PASS' if not bad else 'FAIL (%d)' % len(bad)); os._exit(bool(bad))
