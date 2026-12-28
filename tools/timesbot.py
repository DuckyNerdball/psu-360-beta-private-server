"""A fake player who takes their time (added 2026-12-27): plays a mission block by block and waits where it is told to, then reads the end the game is told (0C09): the lines with the
time, points, rank, and the labels in the mission's own file, beside what sheets/mission_times.json says for the seconds the clock should show. Dev tool, never shipped.
usage: python -X utf8 tools/timesbot.py <account json> <host> <mongo port> <database> "<mission>" <seconds on the clock, about> <rank wanted> [<block>:<seconds before the first blow>:<seconds after it> ...] [old: the 10 minute rule]
FLAG=1: the game raises the story script's own flag (0404) after the first wait and stands a further 5 s; the clock starts there.
PURE=8,12: that many SEED cores (flags 160 and on) are pure in block 1, 2 (Burning Plains)."""
import json, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mission_drops import Mongo      # noqa: E402
SRC, HOST, PORT, DB, NAME, ABOUT, WANT = sys.argv[1:8]; OLD = 'old' in sys.argv[8:]; WAIT = {int(x.split(':')[0]): tuple(map(float, x.split(':')[1:])) for x in sys.argv[8:] if ':' in x}
FLAG, flagged, PURE = os.environ.get('FLAG'), None, [int(x) for x in os.environ.get('PURE', '').split(',') if x]; ROW = next((r for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'mission_times.json'), encoding='utf-8'))['rows'] if r['mission'] == NAME), None)
mg = Mongo('127.0.0.1', int(PORT)); lists = {c: [dict(r) for r in mg.find(DB + '-Missions', c)] for c in mg.collections(DB + '-Missions') if c == 'Missions' or c.startswith(NAME + ' - ')}
for p in ('Layouts', 'Enemies', 'Blocks'): lists.setdefault(NAME + ' - ' + p, [])
src = open(os.path.join(HERE, 'layoutbot.py'), encoding='utf-8').read(); src = src[src.index('"""', 5) + 3:src.index("last = max(e['block'] for e")]
src = src[src.index('sys.path.insert(0'):].replace('SRC, FILE, NAME = sys.argv[1:4]', '').replace("RANK = sys.argv[4] if len(sys.argv) > 4 else 'C'", "RANK = 'C'").replace("HOST = sys.argv[5] if len(sys.argv) > 5 else '127.0.0.1'", '')
src = src.replace("doc = json.load(open(FILE, encoding='utf-8'))", "doc = {'lists': lists}")
src = src.replace("(int(time.time() * 10) & 0xFFFF)", "(os.getpid() & 0xFFFF)")      # several at once
import base64, socket, subprocess      # noqa: E401, E402
exec(src)
bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more)))
    if not good: bad.append(what)
def idle(s):
    """Stands there, answering what the server asks."""
    end = time.time() + s
    while time.time() < end: quiet(min(1, max(0.05, end - time.time())))
def go(n):
    """Into a block as enter() of layoutbot.py does it, without comparing layouts."""
    b = blocks[n - 1]; q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', QUEST); q[0x30:0x36] = struct.pack('<HHH', *((0xFFFF,) * 3 if n == 1 else (n - 1, int(b['map'][8:12]), 0))); g.sendall(q); until(g, '0236')
    zone_file = next(p for p in reversed(seen) if cmd(p) == '020F'); g.sendall(packet(8, 0x14 if any(e['block'] == n for e in part('Enemies')) else 0x15, 44)); quiet(); return enemies_in(zone_file)[1]
clock = {}; down = 0; falls = 0
for n in range(1, len(blocks) + 1):
    got = go(n); clock[n] = [time.time()]; before, after = WAIT.get(n, (0, 0)); idle(before); at = 0; first = True
    for f in range(160, 160 + PURE[n - 1] if n <= len(PURE) else 160): q = packet(4, 4, 0x34); q[0x2C:0x34] = struct.pack('<II', f, 0); g.sendall(q)      # as many cores are pure
    if FLAG and n == ROW['clock'][0]: q = packet(4, 4, 0x34); q[0x2C:0x34] = struct.pack('<II', ROW['clock_flag'], 0); g.sendall(q); quiet(); flagged = time.time(); idle(5)
    for waves in got:
        count = sum(c for w in waves for _, c in w); most = max(sum(c for _, c in w) for w in waves)
        for e in range(count):
            for _ in range(6000):
                r = hit(0x400 + at + e + 1)
                if first: clock[n].append(time.time()); first = False; idle(after)
                if r & 0x20000: down += 1; break
            else: raise SystemExit('block %d: an enemy would not go down' % n)
        at += 30 if (count if len(waves) > 1 else most) > 9 else 10
    clock[n].append(time.time()); quiet()
    if any(cmd(p) == '0C09' for p in seen): break
    print('  block', n, 'done,', down, 'down')
def files(b):
    head, count, body = struct.unpack('>III', b[8:20]); at, out = (head + 0x7FF) & ~0x7FF, {}
    for i in range(count): e = 0x30 + i * 0x60; a, z = struct.unpack('>II', b[e + 0x30:e + 0x38]); out[b[e + 0x10:e + 0x30].split(b'\0')[0].decode()] = b[at + a:at + a + z]
    return out
def words(t):
    h, n = 12, (struct.unpack('<I', t[12:16])[0] - 12) // 4; return [t[struct.unpack('<I', t[h + 4 * i:h + 4 * i + 4])[0]:].decode('utf-16-le', 'ignore').split('\0')[0] for i in range(n)]
end = [p for p in seen if cmd(p) == '0C09']; ok('one end', len(end) == 1, len(end)); b = end[-1][0x34:]; told = struct.unpack('<I', end[-1][0x30:0x34])[0]
rank, share, count, party, own = 'CBAS'[b[0]], b[1], b[2], *struct.unpack('<II', b[4:12]); L = [(b[0xC + i * 16], b[0xD + i * 16]) + struct.unpack('<III', b[0x10 + i * 16:0x1C + i * 16]) for i in range(count)]
label = next(words(f['text_result.bin']) for f in (files(p[p.find(b'NMLB'):]) for p in seen if cmd(p) == '020E') if 'text_result.bin' in f); label = label[2:2 + count]
if len(sys.argv) and os.environ.get('KEEP_END'): open(os.environ['KEEP_END'], 'wb').write(end[-1])
print('  the end: rank', rank, own, 'of', party, 'x', share, '%, time', told, 's, lines', list(zip(label, L)))
row = ROW
if OLD:
    minutes = told / 60; pay = max(50, 100 - max(0, -int(-(minutes - 10) // 1)) * 5); ok('the old rule: 100 percent to 10 minutes, 5 less a minute', share == pay and [x[0] for x in L] == [0, 0], (share, pay, L))
else:
    a, z = row['clock']; fought = any(e['block'] == z for e in part('Enemies')); stop = clock[z][-1] if fought or z + 1 not in clock else clock[z + 1][0]; mine = stop - (flagged or (clock[a][1] if row['clock_from'] == 'fight' else clock[a][0]))
    ok('the clock: %d s, by our own watch %.0f' % (told, mine), abs(told - mine) <= 4, clock); ok('lines and labels are the sheet\'s', label == [l['label'] for l in row['lines']] and len(L) == len(row['lines']), label)
    for l, (mode, look, of, done, got) in zip(row['lines'], L):
        want = max(l['least'], min(l['most'], l['most'] - (of - done) * l['each'] if l['kind'] != 'left' else l['least'] + (l['most'] - l['least']) * (of - done) // (of * l['each'] // 100))); ok('%s: %d of %d = %d points' % (l['label'], done, of, got), got == want and look == 0 and mode == {'time': 0, 'left': 1, 'defeated': 2, 'incapacitated': 3, 'purified': 6}[l['kind']] and (l['kind'] not in ('time', 'left') or of == (l['of'][0] if isinstance(l['of'], list) else l['of']) and done == told), (want, mode))
    ok('rank by Sega\'s borders', rank == 'CBAS'[next((i for i in range(3) if own <= row['bands'][i]), 3)] and own == party * share // 100, (own, party))
ok('about %s s, rank %s as wanted' % (ABOUT, WANT), rank == WANT and abs(told - float(ABOUT)) <= 12, (rank, told))
print('PASS' if not bad else 'FAIL', NAME, bad); sys.exit(bool(bad))
