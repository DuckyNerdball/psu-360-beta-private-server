"""The beasts' nanoblast in Sega's own program (added 2026-12-27), run in tools/ppc_emu.py with what our server makes. usage: python -X utf8 tools/nanoblast_test.py <PSUPrivateServer.exe>
The exe is asked for its bytes and numbers (through its own classes), for both tables; the game's functions take or make the same: 0112 turned round (822184A8) and kept (82238590) is what Sega's server would have sent (823D5870), the power, accuracy and defence of all four
types (823D4D40, 823D5CE8), the call held ready (82242E08), and 0111 kind 2 changes back whoever is changed and nobody else (8223BA68)."""
import json, os, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(os.path.join(HERE, 'suv_test.py'), encoding='utf-8').read(); exec(compile(SRC[SRC.index('import json, os'):SRC.index('# is the call ready?')], 'suv_test', 'exec'))
SHEET = json.load(open(os.path.join(HERE, '..', 'sheets', 'nanoblast.json'), encoding='utf-8')); PS = r'''
$a = [Reflection.Assembly]::LoadFile('%s'); $b = [Reflection.BindingFlags]'Static,Public,NonPublic'; $n = $a.GetType('PsuServer.Data.Nanoblast'); $f = $a.GetType('PsuServer.Data.BagFile'); $c = [Activator]::CreateInstance($a.GetType('PsuServer.Data.Character'))
$raw = New-Object byte[] 276; $raw[0x40] = 3; $raw[0x41] = 1; $c.Block = [Convert]::ToBase64String($raw); $c.Level = 70; $own = $f.GetMethod('NumbersOf', $b, $null, @($c.GetType()), $null).Invoke($null, @($c)); "own " + ($own.Stats -join ',')
foreach ($rule in 1, 2) { $n.GetField('Rule', $b).SetValue($null, $rule); foreach ($t in 1..4) { $c.NanoType = $t; $s = $n.GetMethod('Shape', $b).Invoke($null, @([int]$t)); $d = $n.GetMethod('Defence', $b).Invoke($null, @($c, [int]$t)); $k = $f.GetMethod('CharBlock', $b).Invoke($null, @($c))
"$rule $t " + [BitConverter]::ToString($s).Replace('-', '') + " $($d.Dfp),$($d.Evp),$($d.Mst),$($d.Luck),$($d.Sta) $($k[0x64]) " + $n.GetMethod('Seconds', $b).Invoke($null, @([int]$t)) } }
$c.NanoType = 0; "0 0 " + $f.GetMethod('CharBlock', $b).Invoke($null, @($c))[0x64]
''' % os.path.abspath(sys.argv[1]).replace('/', '\\')
said = subprocess.run(['powershell', '-NoProfile', '-Command', PS], capture_output=True, text=True); L = [x.split() for x in said.stdout.split('\n') if x.strip()]; assert len(L) == 10, said.stdout + said.stderr
OWN = [int(x) for x in L[0][1].split(',')]; ok('somebody who never chose is type 1: badge %s' % L[9][2], L[9][2] == '2'); f32 = lambda b, at, n=1, e='>': struct.unpack_from('%s%df' % (e, n), b, at)
ROW, OUT = 0x50B00000, 0x50B10000; wrong = []; fresh()
for rule, type_, shape, defence, badge, seconds in L[1:9]:
    row = SHEET['rows'][int(type_) - 1][{'1': 'beta', '2': 'aoti'}[rule]]; who = rule + '/' + type_; E.wr(ROW, struct.pack('21b', *row))
    # what Sega's server puts in: 823D5870 makes the areas, 823D6B18 the bits and the two factors
    E.call(0x823D5870, ROW, OUT, OUT + 0x20); areas = bytes(E.rd(OUT, 20)) + bytes(E.rd(OUT + 0x20, 20)); sega = bytes([row[16] & 0xFF, 0, 0, 0]) + struct.pack('>2f', row[17] * f32(IMAGE, 0x2C3A0)[0], row[18] * f32(IMAGE, 0xA90C)[0]) + areas
    p = bytearray(0x6C); struct.pack_into('<I', p, 0, 0x6C); p[4:6] = b'\1\x12'; p[6] = 3; p[0x34] = int(seconds); p[0x38:0x6C] = bytes.fromhex(shape); E.wr(PACK, bytes(p)); E.call(0x822184A8, PACK); E.w(ME + 0x5EC, OUT); E.call(0x82238590, ME, PACK + 0x38); kept = bytes(E.rd(OUT + 0x34, 0x34))
    if kept != sega: wrong.append((who, kept.hex(), sega.hex()))
    if int(seconds) != row[19]: wrong.append((who, 'seconds', seconds))
    give(0x82256598, OUT + 0x100)      # 823DBB88: the type by the badge in the block
    E.wr(OUT + 0x200, bytes(0x1C) + bytes([int(badge)])); t = E.call(0x823DBB88, OUT + 0x200) & 0xFFFFFFFF
    if t != int(type_): wrong.append((who, 'badge', badge, t))
ok('0112 for the four types, AOTI\'s and the beta\'s: byte for byte what Sega\'s server sends, once the game has turned it round; the badge names the type', not wrong, wrong[:3])
stats = lambda: struct.pack('>12H', 0, 0, 0, 0, *OWN[:8])      # 823D4D40 and 823D5CE8 read the character's own numbers at +154: ATP at +15C
bad_ = []
for rule, type_, shape, defence, badge, seconds in L[1:9]:
    row = SHEET['rows'][int(type_) - 1][{'1': 'beta', '2': 'aoti'}[rule]]; who = rule + '/' + type_
    E.wr(ROW, struct.pack('21b', *row)); E.w(ME + 0x310, ROW); E.wr(ME + 0x154, stats()); E.wr(OUT, bytes(32)); E.call(0x823D5CE8, ME, OUT); w = struct.unpack('>I6h', bytes(E.rd(OUT, 16))); want = [int(x) for x in defence.split(',')]      # Dfp, Evp, Mst, Luck, Sta
    if [w[2], w[1], w[3], w[4], w[5]] != want: bad_.append((who, 'defence', w, want))
    for word in (0, 1):
        got = []
        for last in (0, 1):      # the lowest and the highest throw
            E.wr(0x823E5C68, asm(0x3863FFFF, 0x4E800020) if last else asm(0x38600000, 0x4E800020)); E.wr(OUT, bytes(32)); E.wr(OUT + 0x40, bytes(32)); r = E.call(0x823D4D40, ME, OUT, word, 0); b = bytes(E.rd(OUT, 20)); got.append((struct.unpack_from('>h', b, 10)[0], struct.unpack_from('>h', b, 8)[0], struct.unpack_from('>I', b)[0]))
        lo, hi = row[8 + 2 * word], row[9 + 2 * word]; flags = 0x1204 | (0x4000 if row[16] & 1 else 0) | (0x8000 if row[16] & 2 else 0) | (0x10000 if row[16] & 4 else 0)
        if [g[0] for g in got] != [min(0x7FFF, OWN[0] * x // 10) for x in (lo, hi)] or got[0][1] != min(0x7FFF, OWN[2] * row[13] // 10) or got[0][2] != flags: bad_.append((who, word, got, lo, hi, hex(flags)))
    r = E.call(0x823D4D40, ME, OUT, 0x01090000, 0) & 0xFF
    if r: bad_.append((who, 'a weapon\'s word counts'))
ok('power, accuracy, defence, evasion, luck and stamina of the four types, both tables: Sega\'s sums give the server\'s numbers; a weapon\'s word does nothing', not bad_, bad_[:3])
give(0x82165388, PAD); E.wr(PAD + 0x20, b'\0'); give(0x82238BC0, 1); give(0x82238730, 1); E.w(ME, VT); E.w(VT + 0xE0, 0x82153158); E.wr(ME + 0x221, b'\0'); E.w(ME + 0x32C, WORN); E.wr(WORN, bytes(16)); E.w(ME + 0x5EC, OUT)
def ready(gauge, changed): give(0x82233948, 1); E.wr(ME + 0x4F0, b'\3'); E.wr(ME + 0x558, struct.pack('>H', gauge)); E.wr(OUT + 0x30, bytes([changed])); return E.call(0x82242E08, ME) & 0xFF
got = [ready(*x) for x in ((10000, 0), (9999, 0), (10000, 1))]; ok('the game holds the change ready for a beast with a full gauge, not with 9999 and not for one who is changed', got == [1, 0, 0], got)
note(0x8223B9A0, 0, (4,)); note(0x8223B690, 4, (3,)); out = []
for state, changed in ((1, 1), (0x11, 0), (1, 0)): E.wr(SAID, bytes(16)); give(0x82233948, state); E.wr(OUT + 0x30, bytes([changed])); E.call(0x8223BA68, ME); out.append((u(SAID), u(SAID + 4) != 0))
ok('0111 kind 2: a changed beast and one who is changing go into 12h, the change back; anybody else only has it cleared away', out == [(0x12, False), (0x12, False), (0, True)], out)
print('FAIL' if bad else 'PASS'); sys.exit(bool(bad))
