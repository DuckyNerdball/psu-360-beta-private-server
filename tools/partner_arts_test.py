"""Can a computer partner use the art on its weapon? (added 2026-12-27) The player's program (tools/ppc_emu.py) gets our own packets, S2C 0A01 and the bag row, and is asked as its partner class asks: is there a row for this weapon (a blade's
821E23D8, a gun's own), and may a blade take step 3, 4, 5, the art's parts (821E2AF8). Before the packet and without the link: never. The file has a line a weapon: npc, weapon, packet, bag row (hex), as the server makes them.
usage: python -X utf8 tools/partner_arts_test.py <DATA folder> <packets file> [<program>]"""
import json, os, struct, sys
PACKETS = sys.argv.pop(2); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unused_weapons_test as T, pc_items as P      # noqa: E401, E402

E = T.E; load = lambda n: json.load(open(os.path.join(P.SHEETS, n + '.json'), encoding='utf-8')); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w)
OBJ, TABLE, WEAPON, VT, LINK, CHAR, PACKET, OUT, CODE = (0x50800000 + i * 0x1000 for i in range(9)); u = lambda a: E.u(a, 4)
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16, 0x60630000 | value & 0xFFFF, 0x4E800020))


E.w(0x828F878C, OBJ); E.w(OBJ + 0x714, TABLE); E.w(0x82716BA0, 1)                # online, with an empty table of other characters' arts
give(CODE, LINK); give(0x8222DC10, CHAR); give(0x822D9790, 1); E.w(CHAR + 0x30, 5); GUN = u(0x8201879C + 0x8C)      # the character is not the player's own
E.w(WEAPON, VT); E.w(VT + 0x88, CODE); arts = {int(a['code'], 16): a for a in load('photon_arts')['rows']}; rows = {(r['npc'], r['weapon']): r for r in load('partner_arts')['rows']}; bad = n = steps = 0
for line in open(PACKETS, encoding='utf-8'):
    npc, weapon, p, row = line.split(); npc = int(npc); p, row = bytes.fromhex(p), bytes.fromhex(row); r = rows.pop((npc, weapon)); a = arts[int(r['art'], 16)]; blade = int(weapon[2:4], 16) < 14; look = 0x821E23D8 if blade else GUN; n += 1
    ident = struct.unpack_from('<I', p, 0x34)[0]; host = bytearray(p); [struct.pack_into('>I', host, o, struct.unpack_from('<I', p, o)[0]) for o in (0x10, 0x34)]      # as the game turns the header round
    E.w(VT + 0x8C, look); E.wr(TABLE, bytes(0x3D4)); E.w(WEAPON + 0x30, ident); E.w(CHAR + 0x338, npc + 1); E.wr(PACKET, bytes(host)); E.wr(LINK, row[0x1C:0x24])
    may = lambda: [E.call(0x821E2AF8, WEAPON, s) & 0xFF for s in (2, 3, 4, 5, 6)] if blade else []
    before = (E.call(look, WEAPON, OUT, 0) & 0xFFFFFFFF, may()); E.call(0x82213198, PACKET); at = E.call(look, WEAPON, OUT, 0) & 0xFFFFFFFF; after = may()
    t = a['tiers'][min((r['level'] - 1) // 10, 2)]; parts = bytes.fromhex(t['head'])[10] if blade else 0; want = [0] + [int(k < parts) for k in range(3)] + [0] if blade else []
    E.wr(LINK, bytes(8)); no_link = may(); E.w(WEAPON + 0x30, ident + 1); other = E.call(look, WEAPON, OUT, 0) & 0xFFFFFFFF; steps += sum(want)
    good = before == (0, [0] * len(want)) and at and E.rd(at, 0x28) == p[0x40:0x68] and after == want and not any(no_link) and not other and row[0x1C:0x1F] == bytes((a['family'], a['kind'], r['level'] - 1))
    if not good: bad += 1; print('BAD', npc, r['weapon_name'], r['art_name'], r['level'], 'before', before, 'row', hex(at), 'steps', after, 'should be', want, 'without link', no_link, 'another weapon', other) if bad < 8 else None
print('%d weapons of partners and mags, %d parts of arts: %s' % (n, steps, 'none before; with our packets the game finds each art and allows just its parts' if not bad and not rows else '%d wrong, %d not asked' % (bad, len(rows)))); sys.exit(bool(bad or rows))
