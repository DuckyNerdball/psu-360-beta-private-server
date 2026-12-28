"""What a clear pays (added 2026-12-27): a fake player beats a mission at one rank, falling on the way if told to (then back to the lobby and in again at the counter, the run they left), and reads
the end the game is told (0C09), the money message, the chat and their own save, beside sheets/rank_rewards.json; every sum must come once. Dev tool, never shipped.
usage: python -X utf8 tools/paybot.py <account json> <host> <mongo port> <database> <the server's accounts folder> "<mission>" <rank> [falls] [old: rank_times' points, no Meseta] [bare: no things]
BAG=full: the bag has 60 things before, none of them the clear's; BAG=stack: 59, and a stack of the thing with room for one. WRONG=1: expects one thing more, the test has to notice."""
import json, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mission_drops import Mongo      # noqa: E402
import savefile      # noqa: E402
SRC, HOST, PORT, DB, SAVES, NAME, RANK = sys.argv[1:8]; FALLS = next((int(x) for x in sys.argv[8:] if x.isdigit()), 0); OLD, BARE, BAG = 'old' in sys.argv[8:], 'bare' in sys.argv[8:], os.environ.get('BAG', '')
mg = Mongo('127.0.0.1', int(PORT)); lists = {c: [dict(r) for r in mg.find(DB + '-Missions', c)] for c in mg.collections(DB + '-Missions') if c == 'Missions' or c.startswith(NAME + ' - ')}
for p in ('Layouts', 'Enemies', 'Blocks', 'Rewards'): lists.setdefault(NAME + ' - ' + p, [])
src = open(os.path.join(HERE, 'layoutbot.py'), encoding='utf-8').read(); src = src[src.index('"""', 5) + 3:src.index("last = max(e['block'] for e")]
src = src[src.index('sys.path.insert(0'):].replace('SRC, FILE, NAME = sys.argv[1:4]', '').replace("RANK = sys.argv[4] if len(sys.argv) > 4 else 'C'", '').replace("HOST = sys.argv[5] if len(sys.argv) > 5 else '127.0.0.1'", '')
src = src.replace("doc = json.load(open(FILE, encoding='utf-8'))", "doc = {'lists': lists}").replace("(int(time.time() * 10) & 0xFFFF)", "(os.getpid() & 0xFFFF)")
new = 'q[0x30:0x144] = block\n    g.sendall(q)'; assert new in src; src = src.replace(new, 'q[0x30:0x144] = block\n    if not HERE_ALREADY: g.sendall(q)'); HERE_ALREADY = False      # a second sign-in keeps the character
import base64, socket, subprocess      # noqa: E401, E402
exec(src)
bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more)))
    if not good: bad.append(what)
def money(data):
    c = json.loads(data.decode('utf-8-sig'))['Characters'][0]; have = {}
    for i in c['Items']: code = '%08x' % (i['Code'] & 0xFFFFFFFF); have[code] = have.get(code, 0) + i['Count']
    return c['Meseta'], list(c.get('ClassPoints') or []), have, len(c['Items'])
def save(old=None):
    """The player's own file on disk, once it has stopped changing."""
    was = None
    for t in range(40):
        f = next((os.path.join(d, x) for d, _, fs in os.walk(SAVES) for x in fs if XUID in x.lower() and x.endswith('.json')), None); now = open(f, 'rb').read() if f else None
        if now and now == was and (old is None or t > 12 or money(now) != old): return money(now)
        was = now; time.sleep(0.25)
    raise SystemExit('no save')
def go(n):
    b = blocks[n - 1]; q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', QUEST); q[0x30:0x36] = struct.pack('<HHH', *((0xFFFF,) * 3 if n == 1 else (n - 1, int(b['map'][8:12]), 0))); g.sendall(q); until(g, '0236')
    zone_file = next(p for p in reversed(seen) if cmd(p) == '020F'); g.sendall(packet(8, 0x14 if any(e['block'] == n for e in part('Enemies')) else 0x15, 44)); quiet(); return enemies_in(zone_file)[1]
def fall(enemy):
    q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x38 + 0xC:0x38 + 0x18] = struct.pack('<III', enemy, 0, 0); q[0x38 + 0x2C:0x38 + 0x38] = struct.pack('<fff', 160, 0, 1000)
    for _ in range(4000):
        g.sendall(q)
        if struct.unpack('<I', until(g, '0E07')[0x64:0x68])[0] & 0x20000: return
    raise SystemExit('the player would not go down')
def again():
    """The downed window's Yes, the lobby, and the same mission picked at the counter once more."""
    for kind in (7, 8): q = packet(1, 0x10, 60); q[0x2C:0x30] = struct.pack('<I', GID); q[0x34] = kind; g.sendall(q); until(g, '0111' if kind == 7 else '0230')
    until(g, '0D01'); g.sendall(packet(2, 0x1C, 44)); until(g, '0236'); g.sendall(packet(8, 0x15, 44)); quiet(); q = packet(8, 0x11, 60); q[0x2C] = 1; q[0x2E:0x38] = struct.pack('<HHHI', lobby['zone'], lobby['map'], door['entry'], number); g.sendall(q); until(g, '0236'); g.sendall(packet(8, 0x15, 44)); g.sendall(packet(0xC, 5, 48)); until(g, '0C06')
    q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); g.sendall(q)
    if until(g, '0C02')[0x2C]: raise SystemExit('the counter refused the held mission')
k = ['C', 'B', 'A', 'S', 'S2'].index(RANK); GIVE = next((r['given'][k] for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'clear_items.json'), encoding='utf-8'))['rows'] if r['mission'] == NAME), []) if not BARE else []
start = save()
if BAG:      # out, the bag filled in the save, and in again
    g.close(); time.sleep(4); f = next(os.path.join(d, x) for d, _, fs in os.walk(SAVES) for x in fs if XUID in x.lower() and x.endswith('.json')); a = json.loads(savefile.read_save(f)); c = a['Characters'][0]; plain = next(i for i in c['Items'] if i['Type'] == 1)
    if BAG == 'stack': c['Items'].append(dict(plain, Id=0x7700, Code=int(GIVE[0]['item'], 16), Type=int(GIVE[0]['item'][:2], 16), Count=int(os.environ['STACK']) - 1, Name=GIVE[0]['name'], Equipped=0))
    while len(c['Items']) < 60: c['Items'].append(dict(plain, Id=0x7800 + len(c['Items']), Equipped=0))
    a['SaveNumber'] += 60000; savefile.write_save(f, json.dumps(a).replace('"/Date(', '"\\/Date(').replace(')/"', ')\\/"')); HERE_ALREADY = True; g = login(); quiet(); q = packet(8, 0x11, 60); q[0x2C] = 1; q[0x2E:0x38] = struct.pack('<HHHI', lobby['zone'], lobby['map'], door['entry'], number); g.sendall(q); until(g, '0236'); g.sendall(packet(8, 0x15, 44)); g.sendall(packet(0xC, 5, 48)); until(g, '0C06')
    q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); g.sendall(q)
    if until(g, '0C02')[0x2C]: raise SystemExit('the counter refused the mission')
    start = save(); ok('the bag is full before the mission', start[3] == 60, start[3])
for n in range(1, len(blocks) + 1):
    got = go(n)
    if n == 1:
        for _ in range(FALLS): fall(0x401); again(); go(1)
    at = 0
    for waves in got:
        count = sum(c for w in waves for _, c in w); most = max(sum(c for _, c in w) for w in waves)
        for e in range(count):
            for _ in range(20000):
                if hit(0x400 + at + e + 1) & 0x20000: break
            else: raise SystemExit('block %d: an enemy would not go down' % n)
        at += 30 if (count if len(waves) > 1 else most) > 9 else 10
    quiet()
    if any(cmd(p) == '0C09' for p in seen): break
ends = [i for i, p in enumerate(seen) if cmd(p) == '0C09']; ok('one end', len(ends) == 1, len(ends)); p = seen[ends[-1]]; b = p[0x34:]; u16 = lambda a: struct.unpack('<H', b[a:a + 2])[0]; u32 = lambda a: struct.unpack('<I', b[a:a + 4])[0]
if os.environ.get('KEEP_END'): open(os.environ['KEEP_END'], 'wb').write(p)
rank, own, meseta, points, flags, before, after = 'CBAS'[b[0]], u32(8), u32(0x8C), u16(0x5F6), u32(0x624), u16(0x5FA), u16(0x610)
print('  the end:', NAME, RANK, 'rated', rank, own, 'points', points, 'Meseta', meseta, 'flags', hex(flags))
row = next((r for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'rank_rewards.json'), encoding='utf-8'))['rows'] if r['mission'] == NAME), None); r = 'CBAS'.index(rank)
sega = row and not OLD and row['points'][k][0] >= 0; want = (row['points'][k][r], row['meseta'][k][r]) if sega else ((15, 20, 25, 30)[r], 0)
ok('pays %d class points and %d Meseta%s' % (*want, " as Sega's file" if sega else ' as before'), (points, meseta) == want, (points, meseta))
due = [(t['item'], t['name'], t['count']) for t in GIVE] if rank == 'S' else []; got = [(c, n, 0 if BAG == 'full' else 1 if BAG == 'stack' else k) for c, n, k in due]
if os.environ.get('WRONG') and got: got[0] = (*got[0][:2], got[0][2] + 1)
word = lambda a: b[a:a + 0x40].decode('utf-16-le').split('\0')[0]; shown = [(b[0x98 + 0x44 * i], word(0x9C + 0x44 * i), b[0x99 + 0x44 * i], b[0x9A + 0x44 * i] & 1) for i in range(b[0x91])]
print('  things', shown, 'no room:', b[0x90] & 1)
ok('the window names every thing that found room, and how many', shown == [(255, n[4:] if n.startswith('[B] ') else n, k, int(c[:2] == '0d')) for c, n, k in got if k], got); ok('and says so when something found none', (b[0x90] & 1) == int(any(x[2] < y[2] for x, y in zip(got, due))), b[0x90])
puts = [(p[0x40:0x44].hex(), struct.unpack('<I', p[0x44:0x48])[0]) for p in seen[ends[-1]:] if cmd(p) == '0106' and p[0x35] == 0xB]; ok('each thing goes into the game\'s bag once', sorted(x for x in puts if x[0] in [c for c, _, _ in due]) == sorted((c, k) for c, _, k in got if k), puts)
ok('the window is told of a part only when there is one', flags == 1 | (0x10 if points else 0) | (4 if meseta or due else 0), hex(flags)); ok('and shows the class points before and after', after - before == points, (before, after))
tell = [q for q in seen[ends[-1]:] if cmd(q) == '0115']; ok('one money message, only when there is Meseta', len(tell) == (1 if meseta else 0), len(tell))
g.close(); time.sleep(1); end = save(start); ok('the save: %d points and %d Meseta more, once' % want, end[0] - start[0] == meseta and sum(end[1]) - sum(start[1]) == points, (start[:2], end[:2]))
ok('and the things, once each', all(end[2].get(c, 0) - start[2].get(c, 0) == k for c, _, k in got) and end[3] <= 60, (got, {c: (start[2].get(c, 0), end[2].get(c, 0)) for c, _, _ in got}, end[3]))
said = [p for p in seen[ends[-1]:] if '0 mission points'.encode('utf-16-le') in bytes(p) and ' 0 mission'.encode('utf-16-le') not in bytes(p)]; ok('no word of 0 points', points > 0 or not said, len(said))
gifts = [x['name'] for x in part('Rewards') if x['rank'] == rank]
if gifts: said = b''.join(bytes(q) for q in seen[ends[-1]:]).decode('utf-16-le', 'ignore') + b''.join(bytes(q) for q in seen[ends[-1]:])[1:].decode('utf-16-le', 'ignore'); ok('its own reward rows are found (%s)' % ', '.join(gifts), any('Rank %s: ' % rank in said and x in said for x in gifts))
print('PASS' if not bad else 'FAIL', NAME, RANK, bad); sys.exit(bool(bad))
