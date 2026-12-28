"""Leaders and creatures with a weapon or a shield beside Sega's own program (added 2026-12-27). 1: every kind and every set of switches: the beta's 823AC328 multiplies the five rows as they stand in the creature's Param
file, the built server's EnemyMarks.TimesOf has to give the same. 2: the whole way to a creature's numbers, 823AD088 (its blow: ATP, ATA, luck, TP) and 823AD920 (a blow on it: DFP, EVP, MST, luck), run on the file with the
switches in its state word, against the same without: the server's Combat.EnemyStats has to change alike. 3: a finished enemy file as a player's game got it (marksbot.py --keep), entry by entry beside Sega's, and read by the
game's own 82348E10: who, how many, the five switches. usage: python -X utf8 tools/enemy_marks_test.py <server's exe> <params folder> <types.json> <DATA folder> <AOTI's enemy files> [<kept file>.json ...] [--wrong]"""
import json, os, re, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, unused_weapons as U, enemy_marks as M      # noqa: E401, E402
A = [a for a in sys.argv[1:] if a != '--wrong']; WRONG = '--wrong' in sys.argv; EXE = A[0]; KINDS = M.numbers(*A[1:5]); KEPT = A[5:]; bad = []
def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more)[:500]))
    if not good: bad.append(what)
CODE = '''using System; using System.IO; using System.Linq; using PsuServer.Data; using PsuServer.Generated;
public static class T { sealed class Half : Random { public override double NextDouble() { return 0.5; } }
 public static void Main(string[] a) { using (var w = new StreamWriter(a[1])) foreach (var l in File.ReadLines(a[0])) { var p = l.Split(' ').Select(int.Parse).ToArray(); var t = EnemyMarks.TimesOf(p[0], p[1]);
  var c = Combat.Fresh(); var e = new Zones.Enemy { Id = "x", Atp = 1000, AtpLow = 0.9f, Dfp = 1000, Ata = 1000, Evp = 1000, Luck = 1000 }; var s = Combat.EnemyStats(c, e, new Half(), t); 
  w.WriteLine(string.Join(" ", (t ?? Enumerable.Repeat(1f, 8)).Select(x => x.ToString("R", System.Globalization.CultureInfo.InvariantCulture)).Concat(new[] { s.Atp, s.Dfp, s.Ata, s.Evp, s.Luck }.Select(x => x.ToString())).Concat(new[] { (s.TpShare * s.Atp).ToString("R", System.Globalization.CultureInfo.InvariantCulture) }))); } } }'''
def server(lines, fresh):
    d = tempfile.mkdtemp(); shutil.copy(EXE, d); exe = os.path.join(d, os.path.basename(EXE)); f = lambda n: os.path.join(d, n)
    open(f('in.txt'), 'w').write('\n'.join(' '.join(map(str, x)) for x in lines) + '\n'); open(f('t.cs'), 'w', encoding='utf-8').write(CODE.replace('Combat.Fresh()', fresh))
    for c in ([os.path.expandvars(r'%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe'), '/nologo', '/platform:x64', '/r:' + exe, '/out:' + f('t.exe'), f('t.cs')], [f('t.exe'), f('in.txt'), f('out.txt')]):
        r = subprocess.run(c, capture_output=True, text=True, cwd=d)
        if r.returncode: raise SystemExit(r.stdout + r.stderr)
    out = [[float(x) for x in l.split()] for l in open(f('out.txt'))]; shutil.rmtree(d); return out


E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read()); OUT, ROWS, FOE, ALL, LEVEL, FILE, RES = (0x50A00000 + 0x10000 * i for i in range(7)); f4 = lambda *v: struct.pack('>%df' % len(v), *v)
cases = [(k, m) for k in KINDS for m in range(32)]; got = server(cases, 'new Combat.Copy { Rules = Zones.DamageRules.ToDictionary(r => r.Id, r => r.Value) }'); off = []
for (k, m), g in zip(cases, got):
    raw = b''.join(bytes(12) + f4(*r) + bytes(0x48 - 12 - 36) for r in KINDS[k][1]); E.wr(ROWS, raw); E.call(0x823AC328, OUT, m, ROWS); want = [E.flt(OUT + 4 + 4 * i) for i in range(8)]
    if WRONG and k == 14 and m == 4: want[0] *= 1.01
    if any(abs(a - b) > 1e-5 for a, b in zip(want, g[:8])): off.append((KINDS[k][0], m, want, g[:8]))
ok('%d kinds x 32 sets of switches: 823AC328 and the server multiply alike' % len(KINDS), not off, off[:2])

# the whole way: the creature's Param file in memory, its level row 1000 everywhere, the dice at a half, nothing raised or lowered
STATE = [0]
def state(e): e.w(e.g[5] + 8, STATE[0] << 16 | 0x200000); return 1
def one(e): e.fr[1] = 1.0
def half(e): e.fr[1] = 0.5
E.hook.update({0x823AA968: lambda e: 1, 0x823ABC78: lambda e: 1, 0x823D2FE0: lambda e: LEVEL, 0x823D0EF8: state, 0x823A9E08: one, 0x823E5C78: half, 0x823D1220: lambda e: 0, 0x823AD848: lambda e: 0})
E.wr(LEVEL, struct.pack('>16h', *[1000] * 16)); E.wr(ALL, bytes(0x100)); E.w(ALL + 0x78, LEVEL); E.w(ALL + 0x5C, LEVEL); E.wr(FOE, bytes(0x100)); [E.wr(FOE + o, f4(1.0)) for o in range(0x54, 0x78, 4)]
import importlib.util, glob      # noqa: E401, E402
spec = importlib.util.spec_from_file_location('nbl', os.path.join(HERE, 'nbl.py')); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N); found = json.load(open(os.path.join(A[1], 'found.json')))
packs = {t['kind']: t['pack'] for t in json.load(open(A[2], encoding='utf-8')).values()}
def load(k):
    """the file at FILE as the game has it: its own places turned into places in memory; the root's address"""
    n = KINDS[k][0]
    if k in packs: a = N.read(os.path.join(A[3], packs[k])); x = [x for x in a['files'] if re.match(r'(Param.+|p)\.ynr$', x['name'])][0]; d, pos = a['body'][x['pos']:x['pos'] + x['size']], x['pos']
    elif n in found: d, pos = open(os.path.join(A[1], 'Param%s.ynr' % n), 'rb').read(), found[n]['pos']
    else: return None
    u = lambda o: struct.unpack_from('>I', d, o)[0]; root = u(8); d = bytearray(d); p = lambda o: struct.pack_into('>I', d, o, u(o) - pos + FILE); lists = [u(root + 4 * i) - pos for i in range(4)]
    inner = [(lists[2], 4), (lists[3], 4)]
    for at, n4 in inner:
        for i in range(n4):
            v = u(at + 4 * i) if at + 4 * i + 4 <= len(d) else 0
            if pos <= v < pos + len(d): p(at + 4 * i)
    for i in range(4): p(root + 4 * i)
    E.wr(FILE, bytes(d)); return FILE + root
ran = 0; off = []; s16 = lambda a: struct.unpack('>h', E.rd(a, 2))[0]
for k in KINDS:
    marked = [m for m in range(1, 32) if any(x != 1 for i in range(5) if m >> i & 1 for x in KINDS[k][1][i][:8])]
    if not marked or k >= 94 and k not in packs: continue
    root = load(k)
    if root is None: continue
    slot = k if k < 0x5E else 0; E.w(0x82915AD8 + 4 * slot, root); E.w(FOE + 0x18, slot)
    def numbers(m):
        STATE[0] = m; E.wr(RES, bytes(0x40)); r = [E.call(0x823AD088, FOE, RES, 0, OUT, ALL), s16(RES + 0xC), s16(RES + 8), s16(RES + 0xE)]; E.wr(RES, bytes(0x40)); r += [E.call(0x823AD920, FOE, RES, 0, OUT, ALL), s16(RES + 4), s16(RES + 6), s16(RES + 8), s16(RES + 10)]; return r
    plain = numbers(0); at = {c: i for i, c in enumerate(cases)}
    for m in marked:
        n = numbers(m); g = got[at[k, m]]; h = got[at[k, 0]]; ran += 1
        def grew(i, t): return not plain[i] or abs(n[i] - plain[i] * t) <= max(2, abs(t))
        for what, i, t in (('ata', 2, g[2]), ('luck', 3, g[5]), ('evp', 5, g[3]), ('dfp', 6, g[1]), ('mst', 7, g[7]), ('luck of the struck', 8, g[5])):
            if not grew(i, t): off.append((KINDS[k][0], m, what, plain[i], n[i], t))
        if not grew(1, g[0]) and not grew(1, g[6]): off.append((KINDS[k][0], m, 'atp or tp', plain[1], n[1], g[0], g[6]))      # its first attack is a blow or a technic
        for what, q, t in (('atp', 8, 0), ('dfp', 9, 1), ('ata', 10, 2), ('evp', 11, 3), ('luck', 12, 5), ('tp', 13, 6)):
            if abs(g[q] - h[q] * g[t]) > 2: off.append((KINDS[k][0], m, 'server ' + what, h[q], g[q], g[t]))
ok('%d creatures with switches through 823AD088 and 823AD920: ATP or TP, ATA, luck, DFP, EVP and MST change as the server\'s do' % ran, ran > 200 and not off, (ran, off[:4]))

# the finished file, by the game's own reader: 82348E10(group's object, map, group, wave): what it allocates is ours, the room left in the map is enough
if KEPT:
    HEAP = [0x50B00000]; ROOM = 0x50A90000; E.wr(ROOM, struct.pack('>14h', *[0x7000] * 14)); E.w(0x828F9554, 1)
    def give(e): at = HEAP[0]; HEAP[0] += (e.g[3] & 0xFFFF) + 0x40; return at
    E.hook.update({0x8219CE10: give, 0x8233BAD8: lambda e: 0, 0x82198CD0: lambda e: ROOM, 0x82348CA8: lambda e: 0}); entries = led = on = 0; off = []; SEEN = 0x50A80000
    for name in KEPT:
        for f in json.load(open(name)):
            d = bytearray(bytes.fromhex(f['data'])); IN = 0x50C00000
            for o in f['ptrs']: struct.pack_into('>I', d, o, struct.unpack_from('>I', d, o)[0] - f['at'] + IN)
            E.wr(IN, bytes(d)); gp, n = struct.unpack_from('>II', d, f['root']); HEAP[0] = 0x50D00000
            for i in range(n):
                grp = gp + 0x18 * i; lists, count = E.u(grp + 0x10), E.u(grp + 0x14, 2)
                for w in range(count):
                    E.wr(SEEN, bytes(0x100)); r = E.call(0x82348E10, SEEN, 1, grp, w, 0); src, m = E.u(lists + 8 * w), E.u(lists + 8 * w + 4, 2); at = E.u(SEEN)
                    if not r & 0xFF or E.u(SEEN + 4, 2) != m: off.append((name, f['map'], i, w, 'the game would not make this group', r)); continue
                    leader = False
                    for k in range(m):
                        a, b = src + 0x24 * k, at + 0x2C * k; sw = [E.u(a + 4 + q, 1) for q in range(5)]; entries += 1; led += sw[0]; on += any(sw); leader |= bool(sw[0])
                        if [E.u(b + 0x24 + q, 1) for q in range(5)] != sw or E.u(b + 0x12, 2) != E.u(a, 2) or E.u(b + 0x10, 2) != E.u(a + 0x10, 2): off.append((name, f['map'], i, w, k, sw, E.rd(b, 0x2C).hex()))
                    if E.u(SEEN + 0x2B, 1) != leader: off.append((name, f['map'], i, w, 'leader of the group'))
    ok('%d entries of %d finished files through the game\'s own 82348E10: who, how many (as many as the server counts) and the five switches; %d have a switch on, %d are leaders' % (entries, len(KEPT), on, led), entries and not off, off[:3])
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
