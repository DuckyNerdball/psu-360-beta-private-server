"""The SUV weapons in Sega's own program (added 2026-12-27), run in tools/ppc_emu.py with what our server sends and works out. usage: python -X utf8 tools/suv_test.py [<file of the server's own cases: shapes, power, gain>]
The gauge arrives (82236450 -> 8223C540) and the game holds the call ready only for a CAST with a full one and a unit (82242E08); the twelve shapes come through the bag's turning round (82212840) as subWeaponParam.ynr has them;
an answer 0111 kind 5 takes a player out of both states (8223BAD0), our message 0102 puts one in (822365C8); the power (823A8EB8) and the gains (823D6930, 823D69A8) are what the server works out."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, unused_weapons as U, pc_items as P      # noqa: E401, E402

HERE = os.path.dirname(os.path.abspath(__file__)); IMAGE = open(os.path.expanduser(U.PROGRAM), 'rb').read(); S = json.load(open(os.path.join(HERE, '..', 'sheets', 'suv.json'), encoding='utf-8')); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w); bad = []
ME, VT, PAD, WORN, SAID, PACK, CHAR = (0x50A00000 + i * 0x4000 for i in range(7))
def fresh():
    global E
    E = ppc_emu.Emu(None); E.wr(0x82000000, IMAGE); return E
u = lambda a, n=4: E.u(a, n)
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16 & 0xFFFF, 0x60630000 | value & 0xFFFF, 0x4E800020))
def note(at, slot, regs, ret=1): E.wr(at, asm(0x3D600000 | SAID >> 16, 0x616B0000 | SAID & 0xFFFF, *[0x900B0000 | r << 21 | slot + 4 * i for i, r in enumerate(regs)], 0x38600000 | ret, 0x4E800020))
def ok(what, good, more=''): print(('ok   ' if good else 'BAD  ') + what + ('' if good else ' ' + str(more))); bad.append(what) if not good else None


# is the call ready? the player's object with race, gauge, state and the shield's row
fresh(); give(0x82165388, PAD); E.wr(PAD + 0x20, b'\0'); give(0x82238BC0, 1); give(0x82238730, 1); E.w(ME, VT); E.w(VT + 0xE0, 0x82153158); E.wr(ME + 0x221, b'\0'); E.w(ME + 0x32C, WORN)
def ready(race, gauge, number, state=1): give(0x82233948, state); E.wr(ME + 0x4F0, bytes([race])); E.wr(ME + 0x558, struct.pack('>H', gauge)); E.wr(WORN, bytes(7) + bytes([number]) + bytes(8)); return E.call(0x82242E08, ME) & 0xFF
got = [ready(*x) for x in ((2, 10000, 1), (2, 9999, 1), (2, 10000, 0), (0, 10000, 1), (2, 10000, 12), (2, 10000, 1, 7))]; ok('the game holds the call ready: a CAST with 10000 and a unit; not with 9999, without a unit, for a Human, lying down', got == [1, 0, 0, 0, 1, 0], got)
# the number as it arrives with the shield and the unit: 0105, 4C bytes for one's own and one's partners, 50 for others; the game turns a weapon's bytes round (82218568), so a wrong type or size would move it
def arrives(size, kind, data):
    p = bytearray(0x90); struct.pack_into('<I', p, 0, size); p[4:6] = b'\x01\x05'; p[0x35] = 1; p[0x36] = kind; at = 0x40 if size >= 0x4D else 0x3C; p[0x3C] = kind; p[at:at + 16] = data; E.wr(PACK, bytes(p)); E.call(0x82218568, PACK); return bytes(E.rd(PACK + at, 16))
sent = bytes(range(16, 32)); got = [arrives(size, kind, sent) for size in (0x4C, 0x50) for kind in (2, 8)]; ok('the bytes of a shield and a unit arrive as sent, in both lengths: the number stays on +7', got == [sent] * 4, [x.hex() for x in got])
ok('   and a weapon\'s do not: the check would see it', arrives(0x4C, 1, sent)[7] != sent[7])
# 8223BAD0: an end for both states
note(0x8223B9A0, 0, (4,)); note(0x821DFE68, 4, (3,)); note(0x8223B690, 8, (3,)); give(0x821BD450, 1); E.w(ME + 0x30, 0x77); out = []
for state in (0x13, 0x14, 1): give(0x82233948, state); E.wr(SAID, bytes(16)); E.call(0x8223BAD0, ME); out.append((u(SAID), bool(u(SAID + 4)), bool(u(SAID + 8))))
ok('0111 kind 5: out of the call and out of the strike into standing (state 1); one who stands only has it cleared away', out[0][0] == 1 and out[1][0] == 1 and out[2] == (0, True, True), out)
# our 0102: into state 13h at once
note(0x82238910, 0, (3, 4)); give(0x8222DE20, ME); give(0x82233878, 1); p = bytearray(0x5C); p[4:7] = bytes((1, 2, 3)); p[0x34] = 0x13; E.wr(PACK, bytes(p)); E.wr(SAID, bytes(8)); E.call(0x822365C8, PACK); ok('0102 on channel 3 with 13h: the player\'s object is told state 13h at once', (u(SAID), u(SAID + 4)) == (ME, 0x13), (hex(u(SAID)), hex(u(SAID + 4))))
rows = next(bytes(f.d) for f in P.read_nbl(P.original(P.PARAM)) if f.name == 'subWeaponParam.ynr'); cases = [l.split() for l in open(sys.argv[1])] if len(sys.argv) > 1 else []
for c in [c for c in cases if c[0] == 'shapes']:
    fresh(); give(0x82170F80, 0); E.wr(PACK, bytes(0x23D8)); E.wr(PACK + 0x2298, bytes.fromhex(c[1])); E.wr(0x82212780, asm(0x4E800020)); E.wr(0x82212538, asm(0x4E800020)); E.call(0x82212840, PACK); got = bytes(u(PACK + 0x2298 + i, 1) for i in range(96)); ok('the twelve shapes come out of the bag as in Sega\'s file', got == rows[0xDC:0xDC + 96], got.hex())
# the gauge comes out right of every packet that carries it: 0115, and the character's block in 0D01 and 0201 (their own functions that turn the numbers round)
fresh()
for what, turn, size, head, at in (('0115', 0x822182E8, 0xA8, (1, 0x15), 0x38 + 4), ('0D01', 0x82216D50, 1360, (0xD, 1), 0x2C + 0xA8), ('0201', 0x82218B98, 836, (2, 1), 0x2C + 0x50 + 0xA8)):
    p = bytearray(size); p[0:4] = struct.pack('<I', size); p[4:6] = bytes(head); p[at:at + 2] = struct.pack('<H', 10000); E.wr(PACK, bytes(p)); E.call(turn, PACK); ok('%s: a full gauge comes out as 10000' % what, u(PACK + at, 2) == 10000, u(PACK + at, 2))
# the power: the thrown number at both ends, for an ATP
fresh(); TABLES, HIT = 0x50A40000, 0x50A44000; E.w(ME, VT); E.w(VT + 0x1C, 0x50A48000); give(0x50A48000, PAD); E.w(PAD, PAD + 0x100); E.w(PAD + 0x100 + 0x94, 0x50A48100); give(0x50A48100, TABLES); E.wr(0x50A4C000, rows)
wrong = n = 0
E.wr(0x823A7910, asm(0x3D600000 | SAID >> 16, 0x616B0000 | SAID & 0xFFFF, 0x894B0000, 0x99440007, 0x38600001, 0x4E800020))      # the unit's number
for c in [c for c in cases if c[0] == 'power' and c[1] == '1']:
    number, atp, lo, hi = map(int, c[2:]); give(0x823E3330, 0x50A4C000 + 0x1C + (number - 1) * 16); E.wr(ME + 0x154, bytes(0x18)); E.wr(ME + 0x154 + 8, struct.pack('>H', atp)); ends = []
    for top in (0, 1): E.wr(0x823E12C0, asm(0x38600000, 0x4E800020) if not top else asm(0x3864FFFF, 0x4E800020)); E.wr(HIT, bytes(20)); E.call(0x823A8EB8, ME, HIT, 0); ends.append(struct.unpack('>4I', b''.join(struct.pack('>I', u(HIT + 4 * i)) for i in range(4))))
    power = [e[2] & 0xFFFF for e in ends]; n += 1; wrong += power != [min(0x7FFF, lo), min(0x7FFF, hi)]
    if wrong and wrong < 4 and power != [lo, hi]: print('     number', number, 'ATP', atp, 'Sega', power, 'ours', lo, hi)
if n: ok('the power of all twelve at six ATPs, lowest and highest: %d as Sega\'s function' % n, wrong == 0, wrong)
fresh(); d = json.load(open(os.path.join(HERE, '..', 'sheets', 'suv.json'), encoding='utf-8')); give(0x823DE4D8, PAD); E.w(PAD + 0x1C, PAD + 0x100); E.w(PAD + 0x20, PAD + 0x200); E.wr(PAD + 0x100, b''.join(struct.pack('>hh', *x) for x in d['taken'])); E.wr(PAD + 0x200, b''.join(struct.pack('>hh', *x) for x in d['dealt'])); note(0x823D6868, 0, (4,)); wrong = n = 0
for c in [c for c in cases if c[0] == 'gain']: dealt, amount, full, ours = map(int, c[1:]); E.w(SAID, 0); E.call(0x823D6930 if dealt else 0x823D69A8, ME, amount, full); n += 1; wrong += u(SAID) != (ours if amount else (d['dealt'] if dealt else d['taken'])[0][1])
if n: ok('what %d hits give the gauge: as Sega\'s functions (which are not asked for a hit of 0)' % n, wrong == 0, wrong)
print('PASS' if not bad else '%d wrong' % len(bad)); sys.exit(bool(bad))
