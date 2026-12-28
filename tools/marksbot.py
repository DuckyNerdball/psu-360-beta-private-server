"""Leaders and creatures with a weapon or a shield, on a practice server (added 2026-12-27; sheets/enemy_marks.json). Walks a mission block by block, keeps the enemy file each block's game gets and compares its switches
with the sheet, then lets a creature with a mark and one of the same kind and level without strike the player, and the player strike both: the server's damage has to differ as the marks say. Dev tool, never shipped.
usage: python -X utf8 tools/marksbot.py <account json> <host> <mongo port> <database> "<mission>" [rank] [off: creature_marks 0] [keep:<file>.json]"""
import json, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mission_drops import Mongo      # noqa: E402
SRC, HOST, PORT, DB, NAME = sys.argv[1:6]; RANK = next((a for a in sys.argv[6:] if a in ('C', 'B', 'A', 'S', 'S2')), 'C'); OFF = 'off' in sys.argv; KEEP = next((a[5:] for a in sys.argv if a.startswith('keep:')), None)
mg = Mongo('127.0.0.1', int(PORT)); lists = {c: [dict(r) for r in mg.find(DB + '-Missions', c)] for c in mg.collections(DB + '-Missions') if c == 'Missions' or c.startswith(NAME + ' - ')}
for p in ('Layouts', 'Enemies', 'Blocks'): lists.setdefault(NAME + ' - ' + p, [])
src = open(os.path.join(HERE, 'layoutbot.py'), encoding='utf-8').read(); src = src[src.index('"""', 5) + 3:src.index("last = max(e['block'] for e")]
src = src[src.index('sys.path.insert(0'):].replace('SRC, FILE, NAME = sys.argv[1:4]', '').replace("RANK = sys.argv[4] if len(sys.argv) > 4 else 'C'", '').replace("HOST = sys.argv[5] if len(sys.argv) > 5 else '127.0.0.1'", '')
src = src.replace("doc = json.load(open(FILE, encoding='utf-8'))", "doc = {'lists': lists}").replace("(int(time.time() * 10) & 0xFFFF)", "(os.getpid() & 0xFFFF)")
import base64, re, socket, subprocess      # noqa: E401, E402
exec(src)
bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more)[:400]))
    if not good: bad.append(what)
MARKS = json.load(open(os.path.join(HERE, '..', 'sheets', 'enemy_marks.json'), encoding='utf-8')); FIGHTS = {f['fight']: f for f in MARKS['fights']}; TIMES = {(r['kind'], r['switch']): r for r in MARKS['rows']}
FORMS = {}; USUAL = {r['kind']: sum(1 << p for p in r['parts']) for r in rows_of('enemy_parts')}
for r in rows_of('enemy_forms'): FORMS.setdefault(r['row'], []).append(r)
slug = re.sub('-+', '-', ''.join(c if c.isalnum() else '-' for c in NAME.lower())).strip('-')
def entries(zone_file):
    """[[row, element, five switches, count, level] ...] of each group, and the file itself"""
    a = nbl.part(bytes(zone_file[52:])); f = next((x for x in a['files'] if x['name'].startswith('enemy')), None)
    if f is None: return [], None
    d = bytes(a['body'][f['pos']:f['pos'] + f['size']]); ptr = {x - f['pos'] for x in a['ptrs'] if f['pos'] <= x < f['pos'] + f['size']}; p = lambda o: struct.unpack('>I', d[o:o + 4])[0] - f['pos'] if o in ptr else None; root = struct.unpack('>I', d[8:12])[0]; root -= f['pos'] if root > len(d) else 0; gp, n = p(root), struct.unpack('>I', d[root + 4:root + 8])[0]; out = []
    for i in range(n):
        lists_, count = p(gp + 0x18 * i + 0x10), struct.unpack('>H', d[gp + 0x18 * i + 0x14:gp + 0x18 * i + 0x16])[0]; E = []
        for w in range(count):
            at, m = p(lists_ + 8 * w), struct.unpack('>H', d[lists_ + 8 * w + 4:lists_ + 8 * w + 6])[0]
            for e in range(m): b = d[at + 0x24 * e:at + 0x24 * e + 0x24]; E.append([struct.unpack('>H', b[:2])[0], struct.unpack('>H', b[2:4])[0], list(b[4:9]), struct.unpack('>H', b[0x10:0x12])[0], struct.unpack('>h', b[0x18:0x1A])[0]])
        out.append(E)
    return out, {'name': f['name'], 'at': f['pos'], 'data': d.hex(), 'ptrs': sorted(ptr), 'root': root}
def go(n):
    b = blocks[n - 1]; q = packet(8, 7, 60); q[0x2C:0x30] = struct.pack('<I', QUEST); q[0x30:0x36] = struct.pack('<HHH', *((0xFFFF,) * 3 if n == 1 else (n - 1, int(b['map'][8:12]), 0))); g.sendall(q); until(g, '0236')
    z = next(p for p in reversed(seen) if cmd(p) == '020F'); g.sendall(packet(8, 0x14 if any(e['block'] == n for e in part('Enemies')) else 0x15, 44)); quiet(); return entries(z)
def blow(who, target):
    q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', who, target, 0); q[0x64:0x70] = b'\1\1\0\0' + struct.pack('<ff', 160, 0); g.sendall(q); p = until(g, '0E07'); return struct.unpack('<I', p[0x34:0x38])[0], struct.unpack('<I', p[0x64:0x68])[0]
kept, pairs, fights, marked = [], [], 0, 0
ROW = {r['id']: r['row'] for r in rows_of('enemies')}
def sheet(n, e, E):
    """the switches the sheet has for this group: in the layout of the block that plays (a mission may roll one), found by who is in it"""
    ids = [(slug + '-' + e['_id'], e)] + [(re.sub('-+', '-', '%s-layout-z%d-r%d' % (slug, r['zone'], r['layout'])) + '-' + e['_id'], dict(e, **x)) for r in part('Layouts') for b in r['blocks'] if b['block'] == n for x in b['groups'] if x['id'] == e['_id']]; out = []
    for i, x in ids:
        rows = [y for w in (x.get('waves') or [x]) for y in w['enemies']]
        if [(ROW[y['enemy']], y['count']) for y in rows] != [(y[0], y[3]) for y in E]: continue
        f = FIGHTS.get(i); out.append(f['on'] if f and not OFF and ' '.join('%s*%d' % (y['enemy'], y['count']) for y in rows) == f['who'] else [-1] * len(E))
    return out
for n in range(1, len(blocks) + 1):
    got, raw = go(n); own = sorted((e for e in part('Enemies') if e['block'] == n), key=lambda e: e['_id']); at = 0; level = mission_level = next(r['enemyLevel'] for r in mission['ranks'] if r['rank'] == RANK)
    if raw: kept.append(dict(raw, block=n, map=blocks[n - 1]['map']))
    for e, E in zip(own, got):
        can = sheet(n, e, E); size = 30 if sum(x[3] for x in E) > 9 else 10; num = at; have_ = [sum(b << k for k, b in enumerate(x[2])) for x in E]; usual = [USUAL.get(next((k['kind'] for k in FORMS[x[0]] if k['from'] <= max(1, level + x[4]) <= k['to']), None), 0) for x in E]
        on_ = next((c for c in can if [o if o >= 0 else u for o, u in zip(c, usual)] == have_), None)
        if on_ is None: ok('block %d %s: switches %s' % (n, e['_id'], can), False, have_); on_ = [-1] * len(E)
        for i, (row, el, sw, count, off) in enumerate(E):
            kind = next((k['kind'] for k in FORMS[row] if k['from'] <= max(1, level + off) <= k['to']), None); on = on_[i]; have = have_[i]; fights += 1
            marked += have != USUAL.get(kind, 0); pairs += [(kind, row, off, el, on if on > 0 else 0, 0x400 + num + j + 1, n) for j in range(count)]; num += count
        at += size
    here = [p for p in pairs if p[6] == n]; done = set()
    for kind in sorted({p[0] for p in here}):
        same = [p for p in here if p[0] == kind]; plain = next((p for p in same if not p[4]), None)
        for a in same:
            t = [TIMES.get((kind, i), {}) for i in range(5) if a[4] >> i & 1]
            if not plain or not any(k in x for x in t for k in ('atp', 'dfp')) or (kind, a[4]) in done or a[2] != plain[2]: continue
            done.add((kind, a[4])); atp = dfp = 1
            for x in t: atp *= x.get('atp', 1); dfp *= x.get('dfp', 1)
            v = lambda who, target, k=60: [d for d, s in (blow(who, target) for _ in range(k)) if d and not s & 0x400000]; mean = lambda w: sum(w) / len(w) if w else 0
            mine, theirs = mean(v(a[5], 0)), mean(v(plain[5], 0)); name = next(r['name'] for r in FORMS[a[1]] if r['kind'] == kind)
            print('  block %d %s switches %d: strikes the player for %.0f, one without for %.0f (ATP x%.1f)' % (n, name, a[4], mine, theirs, atp))
            if dfp > 1:
                w = lambda who: (lambda L: sum(L) / len(L) if L else 0)([d for d, s in (blow(0, who) for _ in range(7)) if d and not s & 0x400000]); hard, soft = w(a[5]), w(plain[5])
                if soft > 3: print('    the player strikes it for %.1f, one without for %.1f (DFP x%.1f)' % (hard, soft, dfp)); ok('%s with a shield is harder' % name, hard < soft, (hard, soft))
            if atp > 1: ok('%s with a weapon hits harder' % name, mine > theirs * (1 + (atp - 1) * .7), (mine, theirs))
            elif theirs > 5: ok('%s hits as its fellows' % name, abs(mine / theirs - 1) < .12, (mine, theirs))
    if not here: continue
print('  ', fights, 'entries in', len(kept), 'blocks,', marked, 'with other switches than their kind usually has'); ok('every entry has the sheet\'s switches', not [b for b in bad if b.startswith('block')])
if KEEP: json.dump(kept, open(KEEP, 'w'))
print('PASS' if not bad else 'FAIL', NAME, RANK, bad[:4]); sys.exit(bool(bad))
