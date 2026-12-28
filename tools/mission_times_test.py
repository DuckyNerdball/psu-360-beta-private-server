"""Every mission's rating of the server beside the game's own program (added 2026-12-27): Sega's lines as they stand in the quest file go through the beta's points (823E4DC0),
rank (823E3EA8) and share of the time (823E4968) in tools/ppc_emu.py, the same seconds, creatures and knockouts through the built server's MissionTimes.Rate. Then the sheet by itself:
a time above 0 for every mission, an S within reach, and the ten strictest. usage: python -X utf8 tools/mission_times_test.py <server's exe> <folder of <source>.json.gz> [--wrong: a line off by one, the test has to notice]"""
import gzip, json, os, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, unused_weapons as U      # noqa: E401, E402
EXE, CACHE = sys.argv[1], sys.argv[2]; WRONG = '--wrong' in sys.argv; SHEET = json.load(open(os.path.join(HERE, '..', 'sheets', 'mission_times.json'), encoding='utf-8')); ROWS = SHEET['rows']; bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more)[:400]))
    if not good: bad.append(what)


# ---------------- the server's side: a small program on its exe ----------------
CODE = '''using System; using System.IO; using System.Linq; using PsuServer.Data; using PsuServer.Generated;
public static class T { public static void Main(string[] a) { string from = a[0], to = a[1]; using (var w = new StreamWriter(to)) foreach (var l in File.ReadLines(from)) { var p = l.Split('\\t'); var n = p.Skip(1).Select(int.Parse).ToArray();
  var s = MissionTimes.Rate(MissionTimes.Of(new Counters.Mission { Group = p[0], Rank = "C" }), n[0], n[1], n[2], n[3], n[4], n[5], n[6], n[7]);
  w.WriteLine(string.Join("\\t", new object[] { s.Party, s.TimePercent, s.Individual, s.Rank.Rank, string.Join(",", s.Lines.Select(x => x.Mode + ":" + x.Total + ":" + x.Count + ":" + x.Points)) })); } } }'''
def server(cases):
    d = tempfile.mkdtemp(); a, b, c = (os.path.join(d, x) for x in ('in.txt', 'out.txt', 't.cs')); shutil.copy(EXE, d); exe = os.path.join(d, os.path.basename(EXE))
    open(a, 'w', encoding='utf-8').write('\n'.join('\t'.join(map(str, x)) for x in cases) + '\n'); open(c, 'w', encoding='utf-8').write(CODE)
    r = subprocess.run([os.path.expandvars(r'%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe'), '/nologo', '/platform:x64', '/r:' + exe, '/out:' + os.path.join(d, 't.exe'), c], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout)
    r = subprocess.run([os.path.join(d, 't.exe'), a, b], capture_output=True, text=True, cwd=d)
    if r.returncode: raise SystemExit(r.stderr)
    got = [l.rstrip('\n').split('\t') for l in open(b, encoding='utf-8')]; shutil.rmtree(d); return got


# ---------------- the game's side ----------------
E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read()); GAME, LINE, TABLE = 0x50A00000, 0x50A10000, 0x50A20000; T0 = 1000000
def s32(v): v &= 0xFFFFFFFF; return v - (v >> 31 << 32)
def game(lines, bands, seconds, there, defeated, falls):
    """What the game writes for a trial that began at T0 and ended after so many seconds."""
    E.wr(GAME, bytes(0x100)); E.w(GAME + 8, 0); me = GAME + 0xC; E.w(me, falls); E.w(me + 0x18, defeated); E.w(me + 0x1C, T0); E.w(me + 0x20, T0 + seconds); E.w(me + 0x24, T0 + seconds - there); E.w(me + 0x3C, 0x10000); points = []
    for raw in lines: E.wr(LINE, raw); points.append(s32(E.call(0x823E4DC0, GAME, LINE)))
    share = s32(E.call(0x823E4968, me, 0)) if seconds else 100; own = sum(points) * share // 100
    E.wr(TABLE, bytes(16) + struct.pack('>4i', *bands)); return points, share, own, 'CBAS'[E.call(0x823E3EA8, TABLE, own)]


from mission_times import KIND      # noqa: E402
def raw(src):
    """The lines as the file has them, turned to the 360's order where the PC's are the other way round."""
    import afs, online_lobbies as OL, quests360 as Q3
    head = gzip.open(os.path.join(CACHE, src + '.json.gz'), 'rt', encoding='utf-8').read(3000); i = head.index('"path": "') + 8; path = json.loads(head[i:head.index('"', i + 1) + 1]); pc = src.startswith('pc')
    at = {n: (o, s) for n, o, s in afs.afs(path)}['quest_ae.nbl']; f = open(path, 'rb'); f.seek(at[0]); F = (OL.package if pc else Q3.package)(f.read(at[1]))['quest' + ('.xnr' if pc else '.ynr')]
    p = F.p(F.root() + 0x78); out = []
    for i in range(F.u32(p + 4)):
        b = F.d[F.p(p) + 0x40 * i:][:0x40]; n = struct.unpack('<4i' if pc else '>4i', b[4:0x14]); out.append(b[:4] + struct.pack('>4i', n[0], n[1], n[2] + (WRONG and b[0] == 0), n[3]) + b[0x14:])
    return out


cases, want = [], []; plain = [r for r in ROWS if r['source'] != 'none' and r['rule'] != 'ours']
for r in plain:
    L = raw(r['source'].split(',')[0])
    if any(b[0] not in (0, 2, 3) for b in L): continue      # a time limit, a partner's falls, things to do: below
    clock = next((l['of'] for l in r['lines'] if l['kind'] == 'time'), 600); per_rank = isinstance(clock, list); clock = clock[0] if per_rank else clock
    many = next((struct.unpack('>i', b[0xC:0x10])[0] for b in L if b[0] == 2), 5)
    for sec in (1, clock // 2, clock - 1, clock, clock + 1, clock + 30, clock + 299, clock + 301, clock + 2000):
        for down, falls, there in ((many, 0, sec), (max(0, many - 1), 1, sec), (0, 4, sec), (many, 0, sec // 2)):
            if 0 < sec - there <= SHEET['late_seconds']: there = sec      # our grace, not the game's
            cases.append([r['mission'], 0, sec, there, down, 10000, falls, 0, 0]); want.append(game(L, r['bands'], sec, there, down, falls))
got = server(cases); off = []
for c, w, g in zip(cases, want, got):
    points = [int(x.split(':')[3]) for x in g[4].split(',')]
    if (points, w[1], max(0, w[2]), w[3]) != (w[0], int(g[1]), int(g[2]), g[3]): off.append((c, w, g))
print(len(cases), 'ends of', len({c[0] for c in cases}), 'missions'); ok("points, share of the time, own score and rank are what the game's own program works out", not off, off[:3])

# a time limit: full points with 20 % of 600 left, half with 10 %, none at the end; as 08809014 of Portable 2 Infinity (the beta's own code pays 0 for a quick end there: not used)
g = server([['Flash of Ruin 2', 0, s, s, 0, 100, 0, 0, 0] for s in (100, 480, 481, 540, 599, 600, 700)]); p = [int(x[4].split(',')[0].split(':')[3]) for x in g]
ok('a time limit: 900 up to 8:00, 450 at 9:00, 0 from 10:00 on', p == [900, 900, 892, 450, 7, 0, 0], p)
g = server([['The Mask 2 Story', k, s, s, 0, 5, 0, 0, 0] for k, s in ((0, 200), (0, 201), (1, 185), (2, 170), (3, 171), (4, 170))]); ok('ranks with times of their own (The Mask 2: 200, 185, 170 s)', [int(x[2]) for x in g] == [1000, 975, 1000, 1000, 975, 1000], g)
g = server([['Burning Plains', 0, 500, 500, 43, 43, f, n, t] for f, n, t in ((0, 5, 5), (0, 4, 5), (1, 5, 5), (0, 0, 0), (1, 0, 0))]); ok('SEED cores count where the mission has them, else the knockouts stand for them', [int(x[2]) for x in g] == [1000, 900, 1000, 1000, 700], g)

# ---------------- the finished message ----------------
if '--end' in sys.argv:      # an 0C09 as timesbot.py kept it (KEEP_END): turned round by the game's own function, then read where 82305608 reads it, beside what 823E4E58 writes there
    p = open(sys.argv[sys.argv.index('--end') + 1], 'rb').read(); name = sys.argv[sys.argv.index('--end') + 2]; r = next(x for x in ROWS if x['mission'] == name); PACK = 0x50B00000; E.wr(PACK, bytes(p) + bytes(0x100)); E.call(0x8221A240, PACK); at = PACK + 0x34; u = lambda a, n=4: E.u(a, n)
    seconds = u(PACK + 0x30); L = [(u(at + 0xC + 16 * i, 1), u(at + 0xD + 16 * i, 1), u(at + 0x10 + 16 * i), u(at + 0x14 + 16 * i), s32(u(at + 0x18 + 16 * i))) for i in range(u(at + 2, 1))]; src = raw(r['source'].split(',')[0])
    fields = {'phase': (u(PACK + 0x2C, 1), 1), 'has a rating': (u(PACK + 0x2D, 1), 1), 'read it': (u(at + 0x624) & 1, 1), 'lines': (len(L), len(src)), 'kinds': ([x[0] for x in L], [b[0] for b in src]), 'looks': ([x[1] for x in L], [b[1] for b in src]),
              'of how many': ([x[2] for x in L], [struct.unpack('>i', b[0xC:0x10])[0] for b in src]), 'party score': (u(at + 4), sum(x[4] for x in L)), 'own score': (u(at + 8), u(at + 4) * u(at + 1, 1) // 100)}
    w = game(src, r['bands'], seconds, seconds, next((x[3] for x in L if x[0] == 2), 0), next((x[3] for x in L if x[0] == 3), 0)); fields.update({'points': ([x[4] for x in L], w[0]), 'rank': ('CBAS'[u(at, 1)], w[3]), 'share': (u(at + 1, 1), w[1])})
    off = {k: v for k, v in fields.items() if v[0] != v[1]}; ok('%s: the end as it leaves the server, turned round by the game, has what the game itself would have written (%s)' % (name, ', '.join(fields)), not off, off); print('  ', seconds, 's', L)

# ---------------- the sheet ----------------
of = lambda l: min(l['of']) if isinstance(l['of'], list) else l['of']
def beat(r):
    l = next((x for x in r['lines'] if x['kind'] in ('time', 'left')), None); return 0 if l is None else of(l) * (100 - l['each']) // 100 if l['kind'] == 'left' else of(l)
ok('every mission has a time above 0, or Sega rates it without one and ours stands beside it (%d of %d rated by time)' % (sum(beat(r) > 0 for r in ROWS), len(ROWS)), all(beat(r) > 0 or r['rule'] == 'no-time' and r['our_seconds'] > 0 for r in ROWS))
g = server([[r['mission'], k, max(1, beat(r)), max(1, beat(r)), r['creatures'], r['creatures'], 0, 0, 0] for r in ROWS for k in range(5)]); ok('an S for every mission at every rank: in time, every creature, nobody down', all(x[3] == 'S' for x in g), [x for x in g if x[3] != 'S'][:4])
S = [r for r in ROWS if r['rule'] == 'sega']; t = sorted(r['sega_seconds'] for r in S); print('%d missions with a time of Sega\'s: %d to %d s, middle %d' % (len(t), t[0], t[-1], t[len(t) // 2]))
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
