"""Does another player's game find a player's art? (added 2026-12-27) The player's program (tools/ppc_emu.py) gets our S2C 0A01 for every skill art and bullet on weapons of its family and for a rod, and is asked as it asks for somebody else's
character: the link a weapon takes as it is put on (821D9398), the row and the parts it may play (821E23D8, 821E2AF8; a gun's 821E32B0), what a 0105 of action 3 finds (821D9368). Before the row; with it; a blade and a left-hand gun at once;
a table that is full. usage: python -X utf8 tools/friend_arts_test.py <DATA folder> <packets file> [<program>]"""
import json, os, struct, sys
PACKETS = sys.argv.pop(2); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unused_weapons_test as T, pc_items as P      # noqa: E401, E402

E = T.E; load = lambda n: json.load(open(os.path.join(P.SHEETS, n + '.json'), encoding='utf-8')); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w)
OBJ, TABLE, WEAPON, VT, CHAR, PACKET, OUT = (0x50900000 + i * 0x1000 for i in range(7)); ITEM, WHO = WEAPON + 0x30, 0x77; u = lambda a: E.u(a, 4); GUN = u(0x8201879C + 0x8C); SIZE = 0x3D4
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16, 0x60630000 | value & 0xFFFF, 0x4E800020))


E.w(0x828F878C, OBJ); E.w(OBJ + 0x714, TABLE); E.w(0x82716BA0, 1); give(0x8222DC10, CHAR); give(0x822D9790, 1); E.w(CHAR + 0x30, 5); E.w(CHAR + 0x338, WHO); E.w(WEAPON, VT); E.w(VT + 0x88, 0x821DEB90)      # the weapon's own answer: its item +18
arts = {int(a['code'], 16): a for a in load('photon_arts')['rows']}; KIND = {r['item'].lower(): int(r['tail'][20:22], 16) for r in load('item_details')['rows']}
def clear(): E.wr(TABLE, b''.join(bytes(4) + (b'\xff' * 4 + bytes(0x2C)) * 4 for _ in range(5)) + b'\xaa' * 0x40)
def send(p, who=WHO, ident=None):
    host = bytearray(p); [struct.pack_into('>I', host, o, v) for o, v in ((0x10, who), (0x34, ident or struct.unpack_from('<I', p, 0x34)[0]))]; E.wr(PACKET, bytes(host)); E.call(0x82213198, PACKET)
def hold(code, ident):
    """Another character's game puts the weapon on: the item without a link, as the 0105 gives it, then the link from the table"""
    E.wr(ITEM, struct.pack('>I', ident) + bytes.fromhex(code) + bytes(0xE) + bytes((KIND[code], 0)) + bytes(0x18)); E.w(VT + 0x8C, 0x821E23D8 if KIND[code] == 0 else GUN); E.call(0x821D9398, WHO, ITEM); return E.rd(ITEM + 0x18, 8)
def ask(code): at = E.call(u(VT + 0x8C), WEAPON, OUT, 0) & 0xFFFFFFFF; return at if TABLE <= at < TABLE + SIZE else 0, [E.call(0x821E2AF8, WEAPON, s) & 0xFF for s in range(2, 7)] if KIND[code] == 0 else []


bad = n = 0; seen, kept, families = {}, {}, set()
for line in open(PACKETS, encoding='utf-8'):
    what, code, art, level, p = line.split(); code, p = code.lower(), bytes.fromhex(p); ident = struct.unpack_from('<I', p, 0x34)[0]; n += 1; clear()
    if what == 'rod':
        none = hold(code, ident); send(p); link = hold(code, ident); rows = [E.call(0x821D9338, WHO, ident, b) & 0xFFFFFFFF for b in range(4)]; good = none == bytes(8) and link == bytes.fromhex(art) and all(E.rd(r, 0x28) == p[0x40 + 0x28 * b:][:0x28] for b, r in enumerate(rows))
    else:
        a, level = arts[int(art, 16)], int(level); want = bytes((a['family'], a['kind'], level - 1)); parts = bytes.fromhex(a['tiers'][min((level - 1) // 10, 2)]['head'])[10]; steps = [0] + [int(k < parts) for k in range(3)] + [0] if KIND[code] == 0 else []
        none = hold(code, ident)[:3], ask(code)[1]; send(p); found = E.rd((E.call(0x821D9368, WHO, ident, 0 if KIND[code] == 0 else 2) & 0xFFFFFFFF) or OUT, 4); link = hold(code, ident)[:3]; at, may = ask(code)
        good = none == (bytes(3), [0] * len(steps)) and found == bytes((4 if KIND[code] == 0 else 5,)) + want and link == want and at and E.rd(at, 0x28) == p[0x40:0x68] and may == steps; seen[art] = 1; families.add(a['family']); kept.setdefault(KIND[code], (code, p, want))
    if not good: bad += 1; print('BAD', line[:40], none, (link.hex(), ask(code)) if what != 'rod' else link.hex()) if bad < 8 else None
print('%d weapons with an art: %d skills and bullets of %d weapon families, a rod with four technics: %s' % (n, len(seen), len(families), 'nothing before the row; with it the link, the data and just the art\'s parts' if not bad else '%d wrong' % bad))
clear(); (c0, p0, w0), (c1, p1, w1) = kept[0], kept[1]; send(p0, ident=0x2001); send(p1, ident=0x2002); both = hold(c0, 0x2001)[:3] == w0 and ask(c0)[0] and hold(c1, 0x2002)[:3] == w1 and ask(c1)[0]; print('a blade and a gun in one player\'s hands:', 'each keeps its art' if both else 'WRONG')
clear(); [send(p0, who=0x100 + i) for i in range(5)]; before = E.rd(TABLE, SIZE + 0x40); send(p0); full = E.rd(TABLE, SIZE + 0x40) == before and hold(c0, struct.unpack_from('<I', p0, 0x34)[0])[:3] == bytes(3) and not ask(c0)[0]; print('a sixth character when all five places are taken:', 'left out, nothing overwritten, shown as without an art' if full else 'WRONG')
sys.exit(bool(bad or not both or not full))
