"""The guns' shots as Sega's own functions read them (added 2026-12-27): 823E05A0 (attack, accuracy, flags, element and its percent at each level) and 823A7B18 (the element's byte) run in tools/ppc_emu.py on AOTI's and the beta's
tables, against sheets/aoti_bullets.json and photon_arts.json. usage: python -X utf8 tools/bullet_rows_test.py <folder with AOTI 360's ga_ItemParam.nbl> [<file to write the cases to, for the server's own class>]"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, unused_weapons as U, pc_items as P      # noqa: E401, E402

E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read()); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w); HERE = os.path.dirname(os.path.abspath(__file__))
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16, 0x60630000 | value & 0xFFFF, 0x4E800020))


DB, VT, NO, OUT, DATA = 0x50A00000, 0x50A01000, 0x50A02000, 0x50A03000, 0x50B00000; E.w(DB, VT); give(NO, 0); E.w(VT + 0x2C, NO); E.w(VT + 0x38, NO); give(0x823DFD60, 0)      # the level fits; the experience is not asked for
s8 = lambda x: x - 256 if x > 127 else x; u8 = lambda a: E.u(a, 1); s16 = lambda a: struct.unpack('>h', struct.pack('>H', E.u(a, 2)))[0]; load = lambda n: json.load(open(os.path.join(HERE, '..', 'sheets', n + '.json'), encoding='utf-8'))['rows']
new, old = {r['code']: r for r in load('aoti_bullets')}, {r['code']: r for r in load('photon_arts') if r['category'] == 'bullet' and r['kind'] < 8}; n = bad = 0; out = []
for rule, path, sheet in ((1, os.path.join(sys.argv[1], 'ga_ItemParam.nbl'), new), (2, P.original(P.PARAM), old)):
    for f in P.read_nbl(path):
        if not f.name.startswith('itemBulletParam_') or int(f.name[16:18]) > 23: continue
        gun, d = int(f.name[16:18]), bytearray(f.d); r = struct.unpack_from('>I', d, 8)[0]
        for at in (r + 8, r + 0xC): struct.pack_into('>I', d, at, struct.unpack_from('>I', d, at)[0] + DATA)
        E.wr(DATA, bytes(d)); E.w(DB + (gun + 0x1E) * 4, DATA + r)
        for kind in range(0, 8):
            if rule == 2 and kind == 0: continue
            code = '01%02x0000' % gun if kind == 0 else '05%02x%02x00' % (gun, kind)
            for level in range(1, 31 if kind else 2):
                E.wr(OUT, bytes(0x20)); assert E.call(0x823E05A0, DB, OUT, gun, kind, level - 1, 0) & 0xFF == 1; tiers = sheet[code]['tiers']; t = tiers[min((level - 1) // 10, len(tiers) - 1)]; step = (level - 1) % 10; h = bytes.fromhex(t['head'])
                byte = E.call(0x823A7B18, DB, u8(OUT + 0xF)) & 0xFF; sega = (s16(OUT + 4), s16(OUT + 6), u8(OUT + 0xB), byte, u8(OUT + 0x10) if byte else 0); ours = (t['attack'] + t['attack_growth'] * step, t['accuracy'] + t['accuracy_growth'] * step, h[3], {1: 1, 2: 9, 3: 2, 4: 10, 5: 4, 6: 12}.get(h[6], 0), h[7] + s8(h[8]) * step if 0 < h[6] < 7 else 0)
                n += 1; bad += sega != ours; out.append((rule, code, level) + sega)
                if sega != ours and bad < 6: print('BAD ', rule, code, level, 'Sega', sega, 'ours', ours)
# what the server sends (server/Generated) is AOTI's row once the game has turned it round (82211B28): speed, thickness, reach and aiming cone too (added 2026-12-27: the first version sent them the wrong way round)
import re      # noqa: E402
GEN = open(os.path.join(HERE, '..', 'server', 'Generated', 'AotiBullets.g.cs'), encoding='utf-8').read(); BAG, sent = 0x50A08000, 0
def turned(row): E.wr(BAG, bytes(4) + row); E.call(0x82211B28, BAG + 4); return bytes(u8(BAG + 4 + i) for i in range(24))


for code, body in re.findall(r'\{ 0x(05[0-9A-F]{6}), new\[\] \{ (.*?) \} \},', GEN):
    for t, (head, pairs) in zip(new[code.lower()]['tiers'], re.findall(r'Head = "([0-9A-Fa-f]+)", Pairs = "([0-9A-Fa-f]+)"', body)):
        sent += 1; got, want = turned(bytes.fromhex(head + pairs)), bytes.fromhex(t['head'] + t['pairs']); bad += got != want
        if got != want and bad < 6: print('BAD ', code, 'the game reads', got.hex(), 'AOTI has', want.hex())
for family, row in re.findall(r'\{ (\d+), new Zones\.Bullet \{.*?Row = "([0-9A-F]+)"', GEN):
    t = new['01%02x0000' % int(family)]['tiers'][0]; sent += 1; got, want = turned(bytes.fromhex(row)[4:]), bytes.fromhex(t['head'] + t['pairs']); bad += got != want
    if got != want: print('BAD ', 'plain', family, 'the game reads', got.hex(), 'AOTI has', want.hex())
bad += sent < 80
if len(sys.argv) > 2: open(sys.argv[2], 'w').write('\n'.join('\t'.join(map(str, x)) for x in out))
print('%s: %d shots at a level read as Sega\'s server reads them, %d rows come out in the game as AOTI has them' % ('PASS' if not bad else '%d wrong' % bad, n, sent)); sys.exit(bool(bad))
