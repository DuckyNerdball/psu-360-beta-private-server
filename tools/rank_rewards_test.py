"""What the server pays beside what the game's own program would (added 2026-12-27): for every rank of every mission in sheets/rank_rewards.json, Sega's reward list goes into tools/ppc_emu.py as it
stands in the quest file, and the beta's functions say what each result gives: 823E39B0 whether a reward's condition holds, 823E40F8 which thing it is, 823E3E88 the class points. The built server's
RankRewards.Of has to pay the same. Then an 0C09 as it left the server (paybot.py, KEEP_END), turned round by the game (8221A240): Meseta, points and flags where 82305608 reads them.
And every save of a folder of accounts: adding points never lowers a class level, and a clear raises it by no more than its points are worth.
usage: python -X utf8 tools/rank_rewards_test.py <server's exe> <folder of <source>.json.gz> [--end <file> <points> <Meseta>] [--gifts <file of a clear with things>] [--saves <copy of an accounts folder>] [--wrong]"""
import glob, gzip, json, os, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, unused_weapons as U      # noqa: E401, E402
import afs, online_lobbies as OL, quests360 as Q3      # noqa: E401, E402
EXE, CACHE = sys.argv[1:3]; WRONG = '--wrong' in sys.argv; ROWS = json.load(open(os.path.join(HERE, '..', 'sheets', 'rank_rewards.json'), encoding='utf-8'))['rows']; RANKS = ['C', 'B', 'A', 'S', 'S2']; bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more)[:500]))
    if not good: bad.append(what)
CODE = '''using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Web.Script.Serialization; using PsuServer.Data; using PsuServer.Generated;
public static class T { public static void Main(string[] a) { using (var w = new StreamWriter(a[1])) foreach (var l in File.ReadLines(a[0])) { var p = l.Split('\\t');
  if (p[0] == "pay") { var x = RankRewards.Of(new Counters.Mission { Group = p[1], Rank = p[2] }, p[3]); w.WriteLine(x == null ? "none" : x.Points + "\\t" + x.Meseta); }
  else if (p[0] == "things") w.WriteLine(string.Join(",", ClearItems.Of(new Counters.Mission { Group = p[1], Rank = p[2] }, p[3], int.Parse(p[4])).Select(t => t.Code.ToString("x8") + "x" + t.Count)));
  else { var c = new Character { Block = p[1], ClassPoints = p[2].Split(',').Where(x => x != "").Select(int.Parse).ToList() }; int was = BagFile.ProgressOf(c).Level, had = c.ClassPoints.Sum(), top = Zones.ClassLevels.Where(r => r.Job == BagFile.ProgressOf(c).Job).Max(r => r.Level), worst = 0, low = 0;
    foreach (int n in new[] { 0, 1, 30, 548 }) { var d = new Character { Block = c.Block, ClassPoints = new List<int>(c.ClassPoints) }; BagFile.GiveClassPoints(d, n); int now = BagFile.ProgressOf(d).Level; if (now < was) low++; worst = Math.Max(worst, now - was); }
    w.WriteLine(was + "\\t" + low + "\\t" + worst + "\\t" + had + "\\t" + top); } } } }'''
def server(lines):
    d = tempfile.mkdtemp(); shutil.copy(EXE, d); exe = os.path.join(d, os.path.basename(EXE)); f = lambda n: os.path.join(d, n)
    open(f('in.txt'), 'w', encoding='utf-8').write('\n'.join('\t'.join(map(str, x)) for x in lines) + '\n'); open(f('t.cs'), 'w', encoding='utf-8').write(CODE)
    for c in ([os.path.expandvars(r'%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe'), '/nologo', '/platform:x64', '/r:' + exe, '/r:System.Web.Extensions.dll', '/out:' + f('t.exe'), f('t.cs')], [f('t.exe'), f('in.txt'), f('out.txt')]):
        r = subprocess.run(c, capture_output=True, text=True, cwd=d)
        if r.returncode: raise SystemExit(r.stdout + r.stderr)
    out = [l.rstrip('\n').split('\t') for l in open(f('out.txt'), encoding='utf-8')]; shutil.rmtree(d); return out


E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read()); ASK, VT, SAY, ROOT, LIST, THINGS, TABLE, WORDS = (0x50A00000 + 0x1000 * i for i in range(8))
E.w(ASK, VT); [E.w(VT + 4 * i, SAY) for i in range(64)]      # whoever asks the mission for its rank is told this one
def rank_is(r): E.wr(SAY, struct.pack('>2I', 0x38600000 | r, 0x4E800020))
ROLL, FLAG = 0x50A08000, 0x50A08100; E.w(VT + 0x94, ROLL); E.w(VT + 0x30, FLAG); E.w(VT + 0x2C, FLAG); E.wr(FLAG, struct.pack('>2I', 0x38600000, 0x4E800020))      # its dice, and a quest flag that is off
def word_is(n): w = int((n + .5) / 100 * 2 ** 31); E.wr(ROLL, struct.pack('>3I', 0x3C600000 | w >> 16, 0x60630000 | w & 0xFFFF, 0x4E800020))
cache, goods = {}, {}
def sega(src):
    """{result: (points, Meseta)} as the game's program finds them in the file."""
    if src in cache: return cache[src]
    head = gzip.open(os.path.join(CACHE, src + '.json.gz'), 'rt', encoding='utf-8').read(3000); i = head.index('"path": "') + 8; path = json.loads(head[i:head.index('"', i + 1) + 1]); pc = src.startswith('pc'); e = '<' if pc else '>'
    at = {n: (o, s) for n, o, s in afs.afs(path)}['quest_ae.nbl']; f = open(path, 'rb'); f.seek(at[0]); F = (OL.package if pc else Q3.package)(f.read(at[1]))['quest' + ('.xnr' if pc else '.ynr')]; d = F.d; r = F.root(); t, p = F.p(r + 0x68), F.p(r + 0x78)
    n = F.u32(t + 4); raw = b''.join(d[F.p(t) + 16 * i:][:12] + struct.pack('>I', F.u32(F.p(t) + 16 * i + 12)) for i in range(n)); E.wr(THINGS, raw); E.w(LIST, THINGS); E.w(LIST + 4, n); E.w(ROOT + 0x68, LIST); E.wr(TABLE, struct.pack('>12I', *(F.u32(p + 4 * k) for k in range(12)))); out = {}
    for res in range(4):
        rank_is(res); money = 0
        for i in range(F.u32(p + 12)):
            x = F.p(p + 8) + 8 * i; c = F.p(x + 4); words = [F.u32(F.p(c) + 4 * k) for k in range(F.u32(c + 4))]
            E.wr(WORDS, struct.pack('>%dI' % len(words), *words)); thing = E.call(0x823E40F8, ROOT, F.u32(x)) & 0xFFFFFFFF
            for roll in ((0, 49, 50, 99) if len(words) > 4 else (0,)):      # 151 takes the game's own word (823E3650) x 2^-31 x 100; one that asks more than rank and roll never comes with nothing said
                word_is(roll); E.w(ASK + 0x2C, 0)
                if not E.call(0x823E39B0, ASK, WORDS, len(words)) & 0xFF or not thing: continue
                if E.u(thing + 8, 1) & 4: money += E.u(thing + 12)
                else: goods.setdefault((src, 'CBAS'[res]), []).append(('%02x%02x%02x%02x' % tuple(E.u(thing + 1 + k, 1) for k in range(4)), E.u(thing + 7, 1), roll if len(words) > 4 else None))
        out['CBAS'[res]] = (E.call(0x823E3E88, TABLE, res) & 0xFFFFFFFF, money + (WRONG and res == 3))
    cache[src] = out; return out


lines, want = [], []
for r in ROWS:
    q = r['source'].split(', ')
    for k, rank in enumerate(RANKS):
        if r['points'][k][0] < 0:
            lines.append(['pay', r['mission'], rank, 'S']); want.append('none'); continue
        fit = [s for s in q if all(sega(s)[c] == (r['points'][k][i], r['meseta'][k][i]) for i, c in enumerate('CBAS'))]
        for c in 'CBAS': lines.append(['pay', r['mission'], rank, c]); want.append(sega(fit[0])[c] if fit else 'no file')
lines += [['pay', 'Unsafe Passage', 'S', 'S'], ['pay', 'Undersea Ruins (Infinity)', 'C', 'S'], ["pay", "Somebody's own", 'C', 'A'], ['pay', 'Evacuation', 'C', 'F']]; want += ['none'] * 3 + [sega('fullxf_qe_off_fm_000_0')['C']]
got = [x[0] if x[0] == 'none' else (int(x[0]), int(x[1])) for x in server(lines)]; off = [(l, w, g) for l, w, g in zip(lines, want, got) if w != g]
ok('%d results of %d missions, %d quest files: the server pays what the game\'s program gives; nothing for missions without a row; F as C' % (len(lines), len(ROWS), len(cache)), not off, off[:3])
# the things: what the game's program gives for each quest, less what the sheet leaves out by name, is what the server gives; and for no other result than S
GIVE = json.load(open(os.path.join(HERE, '..', 'sheets', 'clear_items.json'), encoding='utf-8'))['rows']; lines, want, twice = [], [], 0
for r in GIVE:
    for k, rank in enumerate(RANKS):
        said = {roll: sorted(t['item'] + 'x%d' % t['count'] for t in r['given'][k] if t['from'] <= roll <= t['to']) for roll in (0, 49, 50, 99)}; fits = False; out = {x['item'] for x in r['left_out']}
        for src in r['source'].split(', '):
            sega(src); real = goods.get((src, 'S'), []); game_gives = {roll: sorted('%sx%d' % (c, n) for c, n, at in real if at in (None, roll) and c not in out) for roll in said}; fits |= game_gives == said
        if not fits and (any(said.values()) or 'Route' not in r['mission']): off.append((r['mission'], rank, said))
        for roll in said: lines.append(['things', r['mission'], rank, 'S', roll]); want.append(said[roll])
        lines.append(['things', r['mission'], rank, 'A', 0]); want.append([])
got = [sorted(filter(None, x[0].split(','))) for x in server(lines)]; miss = [(l, w, g) for l, w, g in zip(lines, want, got) if w != g]
if not WRONG: ok('things: %d missions, %d questions: the sheet has what the game\'s program gives for an S, and the server gives the sheet\'s' % (len(GIVE), len(lines)), not off and not miss, (off[:2], miss[:2]))
ok('no thing for another result than S in any of the files', not [k for k in goods if k[1] != 'S'], [k for k in goods if k[1] != 'S'][:3])
if '--gifts' in sys.argv:
    p = open(sys.argv[sys.argv.index('--gifts') + 1], 'rb').read(); PACK = 0x50B00000; E.wr(PACK, p + bytes(0x100)); E.call(0x8221A240, PACK); b = PACK + 0x34; n = E.u(b + 0x91, 1)
    have = [(E.u(b + 0x98 + 0x44 * i, 1), E.u(b + 0x99 + 0x44 * i, 1), E.u(b + 0x9A + 0x44 * i, 1) & 1, E.text(b + 0x9C + 0x44 * i, 32)) for i in range(n)]; ok('the finished 0C09 of Absolute Zero, turned round by the game: its lines for the things', have == [(255, 1, 1, 'Svaltus Sword'), (255, 1, 0, 'Vanda')] and E.u(b + 0x624) == 0x15 and E.u(b + 0x90, 1) == 0 and E.u(b + 0x92, 1) == 0, have)
if '--end' in sys.argv:
    at = sys.argv.index('--end'); p = open(sys.argv[at + 1], 'rb').read(); points, meseta = map(int, sys.argv[at + 2:at + 4]); PACK = 0x50B00000; E.wr(PACK, p + bytes(0x100)); E.call(0x8221A240, PACK); b = PACK + 0x34
    have = (E.u(b + 0x5F6, 2), E.u(b + 0x8C), E.u(b + 0x624), E.u(b + 0x610, 2) - E.u(b + 0x5FA, 2), E.u(b + 0x91, 1), E.u(b + 0x92, 1)); ok('the finished 0C09, turned round by the game: %d points, %d Meseta, a part for each, points before and after, no things' % (points, meseta), have == (points, meseta, 1 | (0x10 if points else 0) | (4 if meseta else 0), points, 0, 0), have)
if '--saves' in sys.argv:
    people = []
    for f in glob.glob(os.path.join(sys.argv[sys.argv.index('--saves') + 1], '*.json')):
        try: people += [(os.path.basename(f), c) for c in json.load(open(f, encoding='utf-8-sig')).get('Characters') or [] if c and c.get('Block')]
        except ValueError: print('  unreadable:', os.path.basename(f))
    g = [list(map(int, x)) for x in server([['save', c['Block'], ','.join(map(str, c.get('ClassPoints') or []))] for _, c in people])]
    ok('%d characters: no class level falls with 0, 1, 30 or 548 points more, none rises by more than 3' % len(g), not any(x[1] or x[2] > 3 for x in g), [(n, x) for (n, _), x in zip(people, g) if x[1] or x[2] > 3][:4]); print('  class levels', min(x[0] for x in g), 'to', max(x[0] for x in g))
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
