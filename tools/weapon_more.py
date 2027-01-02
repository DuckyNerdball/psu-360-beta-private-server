"""Weapon numbers past 0D (added 2026-12-30). The beta keeps 14 numbers a maker in every weapon type (the map in itemWeaponParam_*), 15 places in itemWeaponList and 12 to 14 descriptions; Sega went on to 1A
with Kubara's one-offs (Ely Sion is 01010e03, the Beefslayers 14 to 16), and 13 weapons have lost their number to the mags of old saves. These weapons stand in a file of their own in ga_ItemParam.nbl,
itemWeaponMore.ynr, and the program asks it for a number of 0E and more; every number below goes the old way, untouched. Used by gen.py (rows), tools/unused_weapons.py (the file); dev tool, never shipped.

The file: {count, first record}; a record (0x50 bytes): the word type << 16 | number << 8 | maker, the model's entry in xf_ItemWeaponAll.afs and its part (as itemWeaponList), its description's entry in
xf_ItemExplaneTex, 6 bytes free, then its row as in itemWeaponParam (0x40 bytes; byte 2 is the number itself).
The program (psu_demo.pe), four places read a weapon by its number and no fifth one (searched: every multiplication by 14 and 15):
 - 823E2C20, its numbers (at 823E2C78), and 823E2D30, its row (823E2D94): the map of 14; the row copied or handed on is the record's, all else (combo table, hand, shot kind) stays the type's own file;
 - 821CB638, its model (821CB694): the 15 places. It gets the number from the row's byte 2;
 - 821DA4D8, its description's entry (821DA588): list + number.
 - 821CE950, the item tables' loader (821CEAF4): keeps the file's address, 0 while the pack has none: then these numbers are refused, as they are today.
A name is asked for by line without a limit, stars and price have lists of their own length. Switch: no row of the sheet with such a number, no patch row.
usage: python -X utf8 tools/weapon_more.py        the patch rows"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, patch_check      # noqa: E401, E402

FILE, SIZE, FIRST = 'itemWeaponMore.ynr', 0x50, 14
KEPT, CODE, ROOM = 0x82974B88, 0x8270A940, 0x1C0      # tools/patch_memory.py weapon_more_file, weapon_more
FIND = 0x825EC9D8                                     # a file of a pack by its name
LT, GT, EQ = 0, 1, 2
ha = lambda v: (v + 0x8000) >> 16 & 0xFFFF
is_more = lambda c: c[:2] == '01' and int(c[4:6], 16) >= FIRST
key = lambda c: int(c[2:4], 16) << 16 | int(c[4:6], 16) << 8 | int(c[6:], 16) & 0x3F


class Asm(mag_patch.Asm):
    def cmpl6(self, a, v): self.e(10 << 26 | 6 << 23 | a << 16 | v & 0xFFFF)
    def slwi(self, a, s, n): self.rlwinm(a, s, n, 0, 31 - n)
    def clrlwi(self, a, s, n): self.rlwinm(a, s, 0, n, 31)
    def addic_(self, t, a, v): self.d(13, t, a, v)


def build(labels):
    a = Asm(CODE, labels); L = lambda n: labels.__setitem__(n, a.at())

    def word(typ, number, maker): a.slwi(12, typ, 16); a.rlwinm(number, number, 8, 16, 23); a.orr(12, 12, number); a.orr(12, 12, maker)      # the record asked for, into r12

    # r12 -> r9 its record, or 0 with cr0 eq: no file, no such record. Changes r8, r9, r10
    L('find'); a.lis(9, ha(KEPT)); a.lwz(9, KEPT, 9); a.cmpwi(9, 0); a.beq('found'); a.lwz(8, 0, 9); a.lwz(9, 4, 9)
    L('next'); a.lwz(10, 0, 9); a.cmplw(10, 12); a.bne('other'); a.cmpwi(9, 0); L('found'); a.blr()
    L('other'); a.addi(9, 9, SIZE); a.addic_(8, 8, -1); a.bne('next'); a.li(9, 0); a.blr()

    # 821CEAF4: li r6,0 | r29 the pack, r28 'YNR'; r3 to r12 are free, as at every call of FIND there
    L('load'); a.addr(4, a.L('name')); a.mr(5, 28); a.mr(3, 29); a.li(6, 0); a.bl(FIND); a.lis(11, ha(KEPT)); a.stw(3, KEPT, 11); a.li(6, 0); a.ba(0x821CEAF8)
    # 823E2C78: lbz r10,0x18(r10) | r10 the file + 14 x maker + number, r9 14 x maker, r31 the file, r8 the type + 4, r11 the maker; the function has saved its way back
    L('numbers'); a.subf(7, 31, 10); a.subf(7, 9, 7); a.cmplwi(7, FIRST); a.bge('numbers1'); a.lbz(10, 0x18, 10); a.ba(0x823E2C7C)
    L('numbers1'); a.addi(8, 8, -4); word(8, 7, 11); a.bll('find'); a.beq('numbers0'); a.addi(11, 9, 0x10); a.li(10, 0); a.ba(0x823E2CA4)
    L('numbers0'); a.ba(0x823E2D20)
    # 823E2D94: lbz r9,0x18(r9) | r31 the item number, r11 the maker, r8 to r10 free; the way back is saved
    L('row'); a.lbz(8, 2, 31); a.cmplwi(8, FIRST); a.bge('row1'); a.lbz(9, 0x18, 9); a.ba(0x823E2D98)
    L('row1'); a.lbz(9, 1, 31); word(9, 8, 11); a.bll('find'); a.beq('row0'); a.addi(3, 9, 0x10); a.ba(0x823E2DC0)
    L('row0'); a.ba(0x823E2D5C)
    # 821CB694: cmplwi cr6,r9,15 | r9 the number, r11 the last byte, r4 the item number, r3 what it fills; r7, r8, r10 free. This one keeps its way back in the register: r7 has it meanwhile.
    # The place 0E is a plain one where no record has the number
    L('model'); a.cmplwi(9, FIRST); a.blt('model0'); a.lbz(8, 1, 4); a.clrlwi(11, 11, 26); word(8, 9, 11); a.mflr(7); a.bll('find'); a.mtlr(7); a.beq('model2'); a.addi(11, 9, 4); a.ba(0x821CB6D8)
    L('model2'); a.lbz(9, 2, 4); a.lbz(11, 3, 4); L('model0'); a.cmpl6(9, 0xF); a.ba(0x821CB698)
    # 821DA588: lbz r11,3(r31) | r31 the item number, r9 the index; r6 to r8, r10, r11 free, the way back is saved. Its first byte is 1
    L('text'); a.lbz(10, 2, 31); a.cmplwi(10, FIRST); a.blt('text0'); a.lbz(8, 1, 31); a.lbz(11, 3, 31); a.clrlwi(11, 11, 26); word(8, 10, 11); a.mr(7, 9); a.bll('find'); a.beq('text1'); a.lhz(11, 8, 9); a.ba(0x821DA5B4)
    L('text1'); a.mr(9, 7); L('text0'); a.lbz(11, 3, 31); a.ba(0x821DA58C)
    L('name'); return a.w


def rows(on=None):
    """The game patch's rows; none while no weapon of the sheet has such a number. on: as if one had."""
    if on is None: on = any(is_more(r['code']) and r['install'] for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'unused_weapons.json'), encoding='utf-8'))['rows'])
    if not on: return []
    image = patch_check.image(); labels = {}
    if image is None: raise SystemExit('weapon_more: %s is missing' % patch_check.PE)
    for _ in range(2): w = build(labels)
    whole = b''.join(struct.pack('>I', x) for x in w) + (FILE.encode() + b'\0').ljust(20, b'\0'); out = []
    if len(whole) > ROOM: raise SystemExit('weapon_more: %d bytes, %d free' % (len(whole), ROOM))

    def row(i, where, value, why):
        n = len(value) // 2 if isinstance(value, str) else 4
        out.append({'id': 'weapon-more-' + i, 'type': 'bytes' if isinstance(value, str) else 'be32', 'address': '0x%08X' % where, 'value': value if isinstance(value, str) else '0x%08X' % value, 'original': image[where - 0x82000000:where - 0x82000000 + n].hex().upper(), 'max_len': n, 'purpose': why, 'source': 'psu_demo.pe (tools/weapon_more.py)'})
    row('code', CODE, whole.hex().upper(), 'Weapon numbers of 0E and more, from itemWeaponMore.ynr: %d bytes of code and the file\'s name' % (len(w) * 4))
    for i, where, why in (('load', 0x821CEAF4, '821CE950 loads itemWeaponMore.ynr of ga_ItemParam.nbl too'), ('numbers', 0x823E2C78, '823E2C20, a weapon\'s numbers: from its record from number 0E on'), ('row', 0x823E2D94, '823E2D30, a weapon\'s row: the same'),
                          ('model', 0x821CB694, '821CB638, a weapon\'s model: the same'), ('text', 0x821DA588, '821DA4D8, a weapon\'s description: the same')): row(i, where, 18 << 26 | (labels[i] - where) & 0x03FFFFFC, why)
    return out


# ---------------------------------------------------------------- the file

def read(files):
    """{code: (slot, piece, text entry, row)}"""
    f = next((f for f in files if f.name == FILE), None); out = {}
    if f is None: return out
    r = f.root(); n, a = f.u32(r), f.u32(r + 4)
    for i in range(n): k = f.u32(a + i * SIZE); out['01%02x%02x%02x' % (k >> 16, k >> 8 & 0xFF, k & 0xFF)] = (f.u16(a + i * SIZE + 4), f.u16(a + i * SIZE + 6), f.u16(a + i * SIZE + 8), bytes(f.d[a + i * SIZE + 0x10:a + i * SIZE + SIZE]))
    return out


def write(files, records):
    """The file anew from {code: record}; taken out of the pack when there are none."""
    import pc_items as P
    files[:] = [f for f in files if f.name != FILE]
    if not records: return
    like = P.by_name(files, 'itemWeaponList'); body = b''.join(struct.pack('>IHHH6x', key(c), *r[:3]) + r[3] for c, r in sorted(records.items())); at = 0x10 + len(body); d = bytes(like.d[:4]) + struct.pack('<I', at + 8 - 8) + struct.pack('>I', at) + bytes(like.d[0xC:0x10]) + body + struct.pack('>II', len(records), 0x10)
    files.append(P.File(FILE, d, sorted({p for p in like.ptrs if p == 8} | {at + 4})))


if __name__ == '__main__':
    r = rows(True)
    for x in r: print(x['id'], x['address'], x['value'][:44], x['max_len'])
