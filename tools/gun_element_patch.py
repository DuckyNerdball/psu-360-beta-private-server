"""The game patch 'gun-own-element' (added 2026-12-29; sheets/element_drops.json on 1). 821E38B8 is what a gun answers when the item window (821DEBB8) or its flash asks for its element and percent: always its bullet's.
Written anew in its own place, 43 words, with nothing outside: the bullet's as before; where the bullet has none, or no bullet is linked, the gun's own (item +0x14, +0x15; the item stands at +0x30 of the object: 8239E120);
where both have the same element, the two together, as they count (2026-12-30: 'did not increase the elemental percentage and made it go back down to 10%'). Different ones: the bullet's, the window has room for one.
Left out for that: percents under 0, which no bullet has (the test looks).
A gun without one of its own answers as it always did. Used by gen.py; tools/gun_element_test.py runs old and new side by side."""
import os, struct
AT, END = 0x821E38B8, 0x821E3970
PE = os.path.join(os.path.expanduser('~'), 'psu-work', 'xex', 'psu_demo.pe')


def build(labels):
    w = []; at = lambda: AT + 4 * len(w)
    def d(op, rt, ra, imm): w.append(op << 26 | rt << 21 | ra << 16 | imm & 0xFFFF)
    def x(rt, ra, rb, xo): w.append(31 << 26 | rt << 21 | ra << 16 | rb << 11 | xo << 1)
    def b(to, lk=0): w.append(18 << 26 | (to - at()) & 0x03FFFFFC | lk)
    def bc(bo, bi, lb): w.append(16 << 26 | bo << 21 | bi << 16 | (labels.get(lb, at()) - at()) & 0xFFFC)
    def ask(method): d(32, 11, 31, 0); d(32, 11, 11, method); w.append(0x7D6903A6); w.append(0x4E800421)      # lwz r11,0(r31); lwz r11,method(r11); mtctr r11; bctrl
    w.append(0x7D8802A6); b(0x8263A58C, 1); d(37, 1, 1, -0xA0)      # mflr r12; r29 to r31 kept; stwu r1,-0xA0(r1)
    w.append(0x7C7F1B78); w.append(0x7C9D2378)                      # mr r31,r3 the gun; mr r29,r4 where the percent goes
    d(14, 5, 0, 0); d(14, 4, 1, 0x50); ask(0x8C)                    # its bullet's row
    w.append(0x7C7E1B79); d(14, 11, 0, 0); bc(12, 2, 'own')         # or. r30,r3,r3; li r11,0; beq own
    w.append(0x7FE3FB78); ask(0x88)                                 # mr r3,r31; the link: +2 the level
    d(34, 9, 3, 2); d(14, 11, 0, 10); x(10, 9, 11, 491); d(7, 10, 10, 10); x(9, 10, 9, 40)      # lbz r9,2(r3); li r11,10; divw r10,r9,r11; mulli r10,r10,10; subf r9,r10,r9: the level in its ten
    d(34, 8, 30, 8); d(34, 10, 30, 7)                               # lbz: what a level adds, the first percent
    x(9, 8, 9, 235); x(11, 9, 10, 266)                              # mullw r9,r8,r9; add r11,r9,r10
    d(34, 3, 30, 6); x(3, 3, 0, 954)                                # lbz r3,6(r30); extsb r3,r3: the bullet's element
    labels['own'] = at(); d(34, 9, 31, 0x44); d(11, 0, 3, 0); bc(4, 2, 'two'); w.append(0x7D234B78)      # (no bullet: r3 and r11 are 0) lbz r9,0x44(r31): the gun's own; cmpwi r3,0; bne two; mr r3,r9
    labels['two'] = at(); x(0, 3, 9, 0); bc(4, 2, 'held'); d(34, 10, 31, 0x45); x(11, 11, 10, 266)       # cmpw r3,r9; bne held; lbz r10,0x45(r31); add r11,r11,r10: of one element, together
    labels['held'] = at(); d(11, 0, 11, 0x7F); bc(4, 1, 'say'); d(14, 11, 0, 0x7F)                       # cmpwi r11,0x7F; ble say; li r11,0x7F
    labels['say'] = at(); d(36, 11, 29, 0); d(14, 1, 1, 0xA0); b(0x8263A5DC)
    return w


def code():
    labels = {}; build(labels); w = build(labels); room = (END - AT) // 4
    if len(w) > room: raise SystemExit('gun_element_patch: %d words, %d in the function' % (len(w), room))
    return b''.join(struct.pack('>I', v) for v in w)


def rows(sheet):
    if not sheet['on']: return []
    c = code(); r = {'id': 'gun-own-element', 'type': 'bytes', 'address': '0x%08X' % AT, 'value': c.hex().upper(), 'max_len': len(c),
                     'purpose': "A gun answers the item window and its flash with its bullet's element, and with its own where the bullet has none (element_drops.json)", 'source': 'tools/gun_element_patch.py; 821E38B8 written anew inside itself'}
    if os.path.exists(PE): r['original'] = open(PE, 'rb').read()[AT - 0x82000000:AT - 0x82000000 + len(c)].hex()
    return [r]
