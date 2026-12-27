"""T-Mags (1A) and R-Mags (1B) as weapon types of their own in the program (sheets/mag_types.json, added 2026-12-26). Used by gen.py and preflight.py; tools/mag_types_patch_test.py runs it against
the untouched program.

The beta knows 25 weapon types. Every place that stops there, or reads a table by type, gets the two more, all together, since half of them would be worse than none:
 - the item check 823DEE10 and the parameter check 823DE898 take 1A and 1B once ga_ItemParam.nbl holds their file; without it they refuse them, as they do today, so the patch may run with the old files;
 - the item tables' loader 821CE950 loads itemWeaponParam_26STMag and _27SSMag too. Their addresses can't stand behind the 25 others in the item master: +0x78 there is the class table, +0x7C a skill file;
 - 1A is taken inside the program: 821DCA08 and 821DF940 hold up a player's things and a CAST's SUV weapons as weapons 011Ann00 / 011Ann01, with rows of their own at the end of itemWeaponList. They become
   1C, as in AOTI. Their rows stay where they are: the row of a type is looked up as 1C -> 26, 1A -> 27, 1B -> 28, so no file changes for it;
 - the hand a model goes to (820169F0, two bytes a type, read by 821CA410 and 821CAF60) is a longer table here;
 - class rank: 26 and 27 have none in the bag packet (AOTI's has 16 bytes more). They pass, the class bits in the item's own row decide, as they do for the mags today;
 - moves: both take the wand's, as AOTI does (PSUC.exe 004D9E66); 26 and 27 are the vehicle's and the beast's there;
 - otherwise a T-Mag counts as a wand and an R-Mag as a machinegun where the program asks for a type, as they are today: casting, the link window, a shot's row and effects, loaded sounds.
With left_hand on too, T-Mags are held in the left hand, beside a one-handed weapon in the right, as in AOTI (its program: PSUC.exe). Their item says so (tools/mag_types.py), the program needs:
 - a stance of its own for them, 11 (AOTI's 0xB, 004D9A4F): the beta knows left-handed ones for guns only, 9 and 10, and gives a left-handed technic weapon none;
 - everything that asks for a one-handed technic weapon's stance, 8, to take 11 for it: the seven places call the helper 'as8' in the place of 82249DE8. The two that pick the hand (822387E8, 82239840) keep
   their own question: 11 has to stay left;
 - the technic on a button: action + 2 x hand - 2 (004DE100), so 3 and 4 in the left hand; a wand's stay 1 and 2;
 - the two names the action palette shows for the left hand: buttons 4 and 3 of a T-Mag, where a gun shows 2 and 1.
Not in: computer partners that hold a T-Mag and cast with it (82316148, 823163D0, 82316520 know rods and wands only; no partner has one), and the offline server (823D3D28, 823D3EC0)."""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mag_patch, patch_check      # noqa: E401, E402

SIZE = 0x240                    # tools/patch_memory.py mag_types
LEFT_SIZE = 0x10C               # mag_types_left
STANCE, WAND_STANCE = 11, 8
NAMES = ('itemWeaponParam_26STMag.ynr', 'itemWeaponParam_27SSMag.ynr')
FIND, HAND = 0x825EC9D8, 0x820169F0      # a file of a pack by its name; two bytes a type, from type 1: the bone list of its first and second model
WAND, MACHINEGUN, SPARE = 0x19, 0x17, 0x1C
LT, GT, EQ = 0, 1, 2


class Asm(mag_patch.Asm):
    """Compares into cr6, as the program does before the branches at these places."""
    def cmpl6(self, a, v): self.e(10 << 26 | 6 << 23 | a << 16 | v & 0xFFFF)
    def cmpl6r(self, a, b): self.e(31 << 26 | 6 << 23 | a << 16 | b << 11 | 32 << 1)
    def b6(self, yes, bit, name): self.bc(12 if yes else 4, 24 + bit, name)
    def ret6(self, yes, bit): self.e(19 << 26 | (12 if yes else 4) << 21 | (24 + bit) << 16 | 16 << 1)


def values(sheet): return {r['id']: r['value'] for r in sheet['rows']}
def ha(v): return (v + 0x8000) >> 16 & 0xFFFF


def hands(image, left=0):
    """The hand table with rows for 26-28: a T-Mag as a wand, an R-Mag as a machinegun, 1C as the beta's own row 26."""
    t = image[HAND - 0x82000000:HAND - 0x82000000 + 52]; row = lambda n: t[2 * n - 2:2 * n]
    return t[:50] + row(MACHINEGUN if left else WAND) + row(MACHINEGUN) + row(26)


def build(v, labels):
    a = Asm(int(v['code_address'], 16), labels); files = int(v['files_address'], 16); L = lambda n: labels.__setitem__(n, a.at())

    # is r11 a type? cr6 lt: yes. The program was compiled as a whole: callers of these two keep values in the registers they don't touch, so only r11 and cr6 are used
    for n, back in (('item', 0x823DEE58), ('param', 0x823DE8A8)):
        L(n); a.cmpl6(11, 0x1A); a.b6(1, LT, n + '9'); a.cmpl6(11, 0x1B); a.b6(1, GT, n + '9'); a.lis(11, ha(files)); a.b6(1, EQ, n + '1'); a.lwz(11, files, 11); a.b(n + '2')
        L(n + '1'); a.lwz(11, files + 4, 11); L(n + '2'); a.x(11, 11, 0, 26); a.cmpl6(11, 32)      # cntlzw: 32 for none, so lt = its file is loaded
        L(n + '9'); a.ba(back)

    # 821CE950, after the 25 files' loop (r28 'YNR', r29 the pack, r26 and r27 are set again before they are used)
    L('load'); a.addr(26, files); a.addr(27, a.L('names')); L('file'); a.mr(4, 27); a.mr(5, 28); a.mr(3, 29); a.li(6, 0); a.bl(FIND); a.stw(3, 0, 26); a.addi(26, 26, 4); a.addi(27, 27, 28)
    a.andi_(11, 26, 4); a.bne('file'); a.li(6, 0); a.ba(0x821CEA40)

    # 823E2C20 and 823E2D30: a type's file; r9 / r10 = (type + 4) x 4
    for n, at, base, to in (('row', 9, 29, 31), ('row2', 10, 30, 10)):
        L(n); a.cmpl6(at, 0x78); a.b6(0, LT, n + 'own'); a.lwzx(to, at, base); a.blr()
        L(n + 'own'); a.lis(12, ha(files)); a.add(to, 12, at); a.lwz(to, files - 0x78, to); a.blr()

    # 821CB638: the type whose rows of itemWeaponList are meant
    L('list'); a.lbz(7, 1, 4); a.cmpl6(7, 0x1A); a.b6(1, LT, 'listed'); a.addi(7, 7, 1); a.cmpl6(7, SPARE + 1); a.b6(0, EQ, 'listed'); a.li(7, 0x1A); L('listed'); a.ba(0x821CB6B8)

    # a class's rank with a type past the 25 (r11; at 822C7C90 r8)
    L('rank8'); a.mr(11, 8); L('rank'); a.addi(11, 11, -0x1A); a.cmpl6(11, 1); a.li(11, 0); a.ret6(1, GT); a.li(11, 15); a.blr()

    # what a type counts as: r3 the item's number, into r3 and r11
    L('like'); a.lbz(3, 1, 3); a.cmpl6(3, 0x1B); a.b6(0, EQ, 'like2'); a.li(3, MACHINEGUN); L('like2'); a.cmpl6(3, 0x1A); a.b6(0, EQ, 'like3'); a.li(3, WAND); L('like3'); a.mr(11, 3); a.blr()
    L('shot'); a.lbz(11, 1, 11); a.cmpl6(11, 0x1B); a.ret6(0, EQ); a.li(11, MACHINEGUN); a.blr()      # a bullet's (821C9000)
    L('moves'); a.lbz(4, 1, 11); a.cmpl6(4, WAND); a.ret6(0, GT); a.li(4, WAND); a.blr()
    L('icon'); a.lbz(11, 0x51, 1); a.b('icon1'); L('icon2'); a.lbz(11, 0x55, 1); L('icon1'); a.cmpl6(11, 0x1A); a.ret6(0, EQ); a.li(11, WAND); a.blr()      # how wide an icon's row is
    L('names'); labels['hands'] = a.at() + 28 * len(NAMES)
    return a.w


def build_left(v, labels):
    a = Asm(int(v['left_address'], 16), labels); L = lambda n: labels.__setitem__(n, a.at())
    # 821DEAC0, 821DEA60 (a weapon's stance), left hand: r11 the kind, 2 a gun, 3 technics
    L('stance'); a.cmpl6(11, 2); a.b6(0, EQ, 'stance3'); a.ba(0x821DEAC8); L('stance3'); a.cmpl6(11, 3); a.b6(1, EQ, 'stance11'); a.ba(0x821DEB5C); L('stance11'); a.li(31, STANCE); a.ba(0x821DEB38)
    # the stance in hand (82249DE8), a left T-Mag's told as a wand's
    L('as8'); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); a.bl(0x82249DE8); a.cmpl6(3, STANCE); a.b6(0, EQ, 'as8out'); a.li(3, WAND_STANCE)
    L('as8out'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); a.blr()
    # 8224A1E4, what a stance's buttons do: r31 the stance; 11 goes the wand's way with the left hand's weapon (r4 = 1)
    L('menu'); a.cmpl6(31, STANCE); a.b6(1, EQ, 'menu11'); a.cmpl6(31, 10); a.ba(0x8224A1E8); L('menu11'); a.li(4, 1); a.ba(0x8224A228)
    # 821E4B90, the button of an action: r3 the stance
    L('button'); a.cmpl6(3, WAND_STANCE); a.b6(1, EQ, 'button8'); a.cmpl6(3, STANCE); a.b6(1, EQ, 'button11'); a.ba(0x821E4BAC); L('button8'); a.ba(0x821E4B98); L('button11'); a.ba(0x821E4BA0)
    # the action palette's names of the left weapon (r31 or r30): button r4, two further for a T-Mag; r11 its function table, as the call after this wants it
    for n, reg, b in (('name1', 31, 1), ('name0', 31, 0), ('name1b', 30, 1), ('name0b', 30, 0)):
        L(n); a.mr(3, reg); a.li(4, b)
        if n != 'name0b': a.b('name')
    L('name'); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); a.stw(3, 0x50, 1); a.stw(4, 0x54, 1); a.lwz(11, 0, 3); a.lwz(11, 0x54, 11); a.mtctr(11); a.bctrl(); a.cmpl6(3, STANCE); a.lwz(3, 0x50, 1); a.lwz(4, 0x54, 1)
    a.b6(0, EQ, 'nameout'); a.addi(4, 4, 2); L('nameout'); a.lwz(11, 0, 3); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); a.blr()
    return a.w


def left_rows(v, row, go_to):
    labels = {}
    for _ in range(2): w = build_left(v, labels)
    whole = b''.join(struct.pack('>I', x) for x in w)
    if len(whole) > LEFT_SIZE: raise SystemExit('mag_types: the left hand takes %d bytes, %d free' % (len(whole), LEFT_SIZE))
    go = lambda i, where, name, why, link=1: go_to(i, where, labels[name], why, link)
    row('left', int(v['left_address'], 16), whole.hex().upper(), 'T-Mags in the left hand (tools/mag_types_patch.py): %d bytes of code' % len(whole))
    go('left-stance', 0x821DEAC0, 'stance', '821DEA60, a weapon\'s stance: a left-handed technic weapon has 11, as in AOTI (was none)', 0)
    for i, where in (('left-take', 0x82249C18), ('left-drop', 0x82249C80)): row(i, where, 0x216B0002, 'The stances the left hand can have: 9 to 11 (was 9 and 10)')
    for k, (where, what) in enumerate(((0x8223490C, '822348F0'), (0x822349AC, '82234990'), (0x82234A4C, '82234A30'), (0x82249F5C, '82249F50'), (0x82249FDC, '82249FD0'), (0x8224A024, '8224A018'), (0x8224A05C, '8224A050'))): go('left-as-wand-%d' % (k + 1), where, 'as8', what + ' asks for a technic weapon in hand: a left T-Mag is one')
    go('left-menu', 0x8224A1E4, 'menu', '8224A1C0, what the stance in hand can do: a left T-Mag what a wand can, with the left hand\'s weapon', 0)
    go('left-button', 0x821E4B90, 'button', '821E4B38, the technic button of an action: 3 and 4 for a left T-Mag', 0)
    for i, where, n in (('left-name-1', 0x82280ED0, 'name1'), ('left-name-2', 0x82280EEC, 'name0'), ('left-name-3', 0x82287B08, 'name1b'), ('left-name-4', 0x82287B24, 'name0b')): go(i, where, n, 'The action palette\'s names of the left hand: a T-Mag\'s third and fourth button')


def asm(v):
    labels = {}
    for _ in range(2): w = build(v, labels)
    if len({len(build(v, labels)), len(w)}) != 1: raise SystemExit('mag_types: the code has no fixed size')
    return b''.join(struct.pack('>I', x) for x in w), labels


def rows(sheet, on=None, left=None):
    """The game patch's rows, none while types is 0. on, left: as if types and left_hand were this."""
    v = values(sheet); left = v['left_hand'] if left is None else left
    if not (v['types'] if on is None else on): return []
    image = patch_check.image()
    if image is None: raise SystemExit('mag_types: %s is missing' % patch_check.PE)
    code, at = asm(v); base = int(v['code_address'], 16); data = b''.join(n.encode() + b'\0' for n in NAMES) + hands(image, left); whole = code + data
    if len(whole) > SIZE: raise SystemExit('mag_types: %d bytes, %d free' % (len(whole), SIZE))
    out, src = [], 'psu_demo.pe; AOTI: PSUC.exe and ga_ItemParam.nbl (~/psu-work/aotiweapons/magtypes/D1.txt)'

    def row(i, where, value, why):
        n = len(value) // 2 if isinstance(value, str) else 4
        out.append({'id': 'mag-types-' + i, 'type': 'bytes' if isinstance(value, str) else 'be32', 'address': '0x%08X' % where, 'value': value if isinstance(value, str) else '0x%08X' % (value & 0xFFFFFFFF),
                    'original': image[where - 0x82000000:where - 0x82000000 + n].hex().upper(), 'max_len': n, 'purpose': why, 'source': src})

    def go(i, where, name, why, link=1): row(i, where, 18 << 26 | (at[name] - where) & 0x03FFFFFC | link, why)
    row('code', base, whole.hex().upper(), 'T-Mags and R-Mags as the weapon types 1A and 1B (tools/mag_types_patch.py): %d bytes of code, two file names, the hand table for 28 types' % len(code))
    go('item', 0x823DEE54, 'item', '823DEE10, is it an item: 1A and 1B too, once their files are loaded', 0); go('param', 0x823DE8A4, 'param', '823DE898, has it a parameter row: 1A and 1B too, once their files are loaded', 0)
    go('files', 0x821CEA3C, 'load', '821CE950 loads itemWeaponParam_26STMag and _27SSMag of ga_ItemParam.nbl too', 0)
    go('row', 0x823E2C68, 'row', '823E2C20 (a weapon\'s numbers): the file of 1A and 1B'); go('row-2', 0x823E2D88, 'row2', '823E2D30 (a weapon\'s row): the file of 1A and 1B')
    row('model', 0x821CB63C, 0x2B0B001C, '821CB638, a weapon\'s model: types up to 1C (was 1A)'); go('list', 0x821CB6B4, 'list', '821CB638: rows 26 of itemWeaponList are 1C\'s (the program\'s own hand-held things), 27 are 1A\'s, 28 are 1B\'s', 0)
    row('held', 0x821DCA1C, 0x39600000 | SPARE, '821DCA08, a thing a player holds up: weapon type 1C (was 1A)'); row('suv', 0x821DFA1C, 0x39600000 | SPARE, '821DF940, a CAST\'s SUV weapon: weapon type 1C (was 1A)')
    for i, where, op in (('hand-hi', 0x821CA444, 0x3D600000), ('hand-hi-2', 0x821CB004, 0x3D600000)): row(i, where, op | ha(at['hands']), 'The hand a weapon\'s model goes to: the table for 28 types (was 820169F0), high half')
    for i, where in (('hand-lo', 0x821CA44C), ('hand-lo-2', 0x821CB00C)): row(i, where, 0x396B0000 | at['hands'] & 0xFFFF, 'The hand a weapon\'s model goes to: the table for 28 types (was 820169F0), low half')
    row('make', 0x821DEA2C, 0x2B0B001C, '821DEA20 makes the weapon in the hand: types below 1C (was 1A)'); go('moves', 0x821DEF60, 'moves', '821DEF38: a mag takes the wand\'s moves, as AOTI does')
    go('rank', 0x823E2660, 'rank', '823E24E0, may this class use it: a mag passes the rank, its own class bits decide'); go('rank-2', 0x823E2704, 'rank', '823E24E0, the same without the item\'s numbers at hand')
    go('rank-menu', 0x822C7C90, 'rank8', '822C7B10, the same in the item window')
    go('cast', 0x821D5644, 'like', '821D5610, a technic cast: a T-Mag casts as a wand'); go('link', 0x8227AB10, 'like', '8227A9C0, the window that links an art: a T-Mag as a wand, an R-Mag as a machinegun')
    row('stance', 0x822449E4, 0x2B0B0002, '82244920: rods, wands and T-Mags (was rods and wands), as AOTI\'s 0053DF4C')
    go('shot', 0x821E3360, 'like', '821E32B0, a plain shot\'s row: an R-Mag\'s is the machinegun\'s, as today'); go('bullet', 0x821C90AC, 'shot', '821C9000, a bullet\'s kind (+2E): an R-Mag\'s is a machinegun\'s, as today; its item number stays the mag\'s')
    go('sounds', 0x821DEE98, 'like', '821DEE40, what a weapon loads (82017D8C, 25 types): a mag as today')
    row('sounds-2', 0x821DEEA0, 0x546A103E, '821DEE40: rotlwi r10,r3,2, the type it counts as (was r10, the type)')
    row('charger', 0x82388064, 0x3B800019, '82387F98, the photon charger\'s price by type: from 26 on the wand\'s (was a 26th price nobody sends)'); row('charger-2', 0x82388250, 0x3BA00019, '82388148, the same after paying')
    if left: left_rows(v, row, lambda i, where, to, why, link: row(i, where, 18 << 26 | (to - where) & 0x03FFFFFC | link, why))
    go('icon', 0x8228FD88, 'icon', '8228FC68: a T-Mag\'s icon takes a wand\'s room'); go('icon-2', 0x822AE87C, 'icon2', '822AE7E0: a T-Mag\'s icon takes a wand\'s room')
    return out


def problems(sheet, others):
    """For preflight, whatever the switch says: the rows build, the game has what they replace, and no other patch row writes there. others: gen.patch_rows()."""
    v = values(sheet); out = []
    if v.get('types') not in (0, 1): out.append('mag_types / types: 0 or 1')
    if v.get('left_hand') not in (0, 1) or v['left_hand'] and not v['types']: out.append('mag_types / left_hand: 0 or 1, and 1 only with types 1')
    try: mine = rows(sheet, 1, 1)
    except SystemExit as e: return out + [str(e)]
    out += patch_check.problems(mine, patch_check.image(), 'mag_types'); span = lambda r: (int(r['address'], 16), int(r['address'], 16) + patch_check.written(r), r['id'])
    s = sorted([span(r) for r in others if patch_check.written(r) and not r['id'].startswith('mag-types-')] + [span(r) for r in mine])
    return out + ['mag_types: %s writes over %s (%08X)' % (y[2], x[2], y[0]) for x, y in zip(s, s[1:]) if y[0] < x[1]]


if __name__ == '__main__':
    sheet = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets', 'mag_types.json'), encoding='utf-8')); r = rows(sheet, 1)
    for x in r: print(x['id'], x['address'], x['value'][:44], x['max_len'])
    print(len(r), 'rows,', sum(x['max_len'] for x in r), 'bytes,', r[0]['max_len'], 'of them in the free room of', SIZE)
