"""Two in one party, the second comes late (added 2026-12-27): A starts a mission and walks in, B goes to the counter some seconds later and in after A. A then beats it. Both get their
own end (0C09): the same party score, and each the share of the clock they were there for (823E4968), so B's score and rank are lower. Dev tool, never shipped.
usage: MELTY_NET_DIR=<server's folder> python -X utf8 tools/timespartybot.py <account json> <host> <mongo port> <database> "<one block mission>" <seconds until B comes> <seconds until A strikes>
LEAVE=<milliseconds>: B's connection is cut that long after the last blow is sent; B's save then has all of the end or nothing of it."""
import json, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mission_drops import Mongo      # noqa: E402
SRC, HOST, PORT, DB, NAME, LATE, STRIKE = sys.argv[1:8]; mg = Mongo('127.0.0.1', int(PORT)); M = next(m for m in mg.find(DB + '-Missions', 'Missions') if m['_id'] == NAME); foes = mg.find(DB + '-Missions', NAME + ' - Enemies')
rows_of = lambda f: json.load(open(os.path.join(HERE, '..', 'sheets', f + '.json'), encoding='utf-8'))['rows']
moved = {c['counter']: c.get('moved_to') for c in rows_of('counters')}; number = M['counter'] if moved.get(M['counter']) is None else moved[M['counter']]
door = next(d for d in rows_of('doors') if d['counter'] == number); lobby = next(z for z in rows_of('zones') if z['id'] == door['place'])
sys.argv = [sys.argv[0], SRC, HOST]
bot = open(os.path.join(HERE, 'partybot.py'), encoding='utf-8').read(); bot = bot[:bot.index('to_counter(a)\nto_counter(b)')]
for x, y in (('QUEST = 1000000', "QUEST = M['quest']"), ("'<HHHI', 3, 4, 6, 0)", "'<HHHI', lobby['zone'], lobby['map'], door['entry'], number)")):
    assert x in bot, x
    bot = bot.replace(x, y)
exec(bot)
def start(g):
    to_counter(g); q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); g.sendall(q)
    if until(g, '0C02')[0x2C]: raise SystemExit('the counter refused the mission')
    walk_in(g); g.sendall(packet(8, 0x14, 44)); drain(g, 1); g.sendall(packet(8, 8, 48)); drain(g, 1)
start(a); began = time.time()
def idle(s):
    end = time.time() + s
    while time.time() < end: drain(a, 0.3); drain(b, 0.3)
idle(float(LATE)); start(b); came = time.time() - began; idle(float(STRIKE) - came)
ends = {}
def strike(target):
    q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x38 + 0xC:0x38 + 0x18] = struct.pack('<III', 0, target, 0); q[0x38 + 0x2C:0x38 + 0x38] = struct.pack('<fff', 160, 0, 1000); a.sendall(q)
    while True:
        p = recv_packet(a)
        if cmd(p) == '0C09': ends['A'] = p
        if cmd(p) == '0E07': return struct.unpack('<I', p[0x64:0x68])[0]
LEAVE = os.environ.get('LEAVE'); at = 0; total = sum(sum(x['count'] for x in w['enemies']) for e in foes for w in (e.get('waves') or [e])); down = 0
def saved(xuid):
    f = next(os.path.join(d, x) for d, _, fs in os.walk(os.environ['MELTY_NET_DIR']) for x in fs if xuid in x.lower() and x.endswith('.json')); c = json.loads(open(f, encoding='utf-8-sig').read())['Characters'][0]; return c['Meseta'], sum(c.get('ClassPoints') or []), sum(i['Count'] for i in c['Items'])
if LEAVE: was = saved('feedfacecafe0a02'); import threading; import re as _re
for e in sorted(foes, key=lambda e: e['_id']):
    waves = e.get('waves') or [e]; sizes = [sum(x['count'] for x in w['enemies']) for w in waves]
    for i in range(sum(sizes)):
        down += 1
        while True:
            if LEAVE and down == total: threading.Timer(int(LEAVE) / 1000, b.close).start()
            if strike(0x400 + at + i + 1) & 0x20000: break
    at += 30 if (sum(sizes) if len(waves) > 1 else max(sizes)) > 9 else 10
if 'A' not in ends: ends['A'] = until(a, '0C09')
bad = []
if LEAVE:
    time.sleep(5); now = saved('feedfacecafe0a02'); gain = tuple(x - y for x, y in zip(now, was)); print('B cut off', LEAVE, 'ms after the last blow was sent: Meseta, points, things more:', gain); whole = json.load(open(os.path.join(HERE, '..', 'sheets', 'rank_rewards.json'), encoding='utf-8'))['rows']; whole = next(r for r in whole if r['mission'] == NAME)
    fair = [(whole['meseta'][0][r], whole['points'][0][r]) for r in range(4)]; good = gain == (0, 0, 0) or gain[:2] in fair and (gain[2] > 0) == (gain[:2] == fair[3]); print('PASS' if good else 'FAIL', 'all or nothing'); sys.exit(not good)
ends['B'] = until(b, '0C09')
def read(p): b = p[0x34:]; return struct.unpack('<I', p[0x30:0x34])[0], 'CBAS'[b[0]], b[1], *struct.unpack('<II', b[4:12])
A, B = read(ends['A']), read(ends['B']); print('B came after', round(came), 's'); print('A: time, rank, share, party, own', A); print('B:', B)
paid = lambda p: (struct.unpack('<H', p[0x34 + 0x5F6:0x34 + 0x5F8])[0], struct.unpack('<I', p[0x34 + 0x8C:0x34 + 0x90])[0]); PAY = next((r for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'rank_rewards.json'), encoding='utf-8'))['rows'] if r['mission'] == NAME), None)
if PAY: due = [(PAY['points'][0]['CBAS'.index(x[1])], PAY['meseta'][0]['CBAS'.index(x[1])]) for x in (A, B)]; good = [paid(ends['A']), paid(ends['B'])] == due; print('ok  ' if good else 'BAD ', 'each is paid whole, by their own result: points and Meseta', due); bad += [] if good else ['pay']
for what, good in (('A was there all along: 100 percent', A[2] == 100 and A[4] == A[3]), ('B gets the share of the time', abs(B[2] - 100 * (A[0] - came) / A[0]) <= 4 and B[4] == B[3] * B[2] // 100), ('one party score', A[3] == B[3])):
    print(('ok   ' if good else 'BAD  ') + what); bad += [] if good else [what]
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
