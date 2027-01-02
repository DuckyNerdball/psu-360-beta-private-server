"""A weapon's second motion, in the game (added 2026-12-30; sheets/second_motion.json, on: 0 gives none of the rows). usage: python -X utf8 tools/second_motion_patch.py [size]      the rows weapon-motion-* come through tools/gen.py

The beta knows one motion a weapon, <model>.ynm, and plays it over and over while the weapon is out (821CBE40, 821CB638). AOTI has two more: one for the blow or shot, and one that closes the weapon again. After its
program (PC): 4F0E80 (state 0 rest, 1 in use, 2 after), 4F1130 (every frame), 4F1640 (start), table 89EFB8 (motion for each state, delay, flags). Its rules, kept here:
  - it starts when a character begins to strike (528770 -> 4DB810) and again at each blow's mark (4DB890); a gun's with the shot, when there was one (4DD250), but a shotgun's and Robopitch Grenade's when he begins (4DD210);
  - with a closing motion: it stays open, each new blow only puts the closing off; so long after the last one (AOTI's delay) it closes. Without: once, from the start each time; a machinegun's over and over;
  - at its end the motion for the rest goes on, where there is one; else the weapon stays as it is.
The motions lie in the weapon's pack as <model>.ynm with u (in use) or e (at the end) for the w at its beginning (tools/second_motion.py); a pack without them is as before.
Where: 821CC0D4 a model has come (its names are made known to the program: under a name of the model's own number, as several weapons have parts of one name; the motion for the rest too, 821CC088, 821CAEB8: with two such
weapons out, the second had moved by the first one's motion), 821CB184 the last one of a model has gone (the names go);
8223158C, 8201873C and 820188CC the starts; 821CB8A8 every frame, 821CB7D0 a double saber's, whose model the beta never moves on. A motion is started by its number (the weapon's own, BB5 to BC0, 821F9E60), and looked up by it for every picture (821F7D88): while the second plays, the
number stands for a record of ours. For each of the 12 numbers: 4 bytes, what plays (0 the rest's, 1 in use, 2 closing), which motions there are, frames until it closes; and the record, 18h bytes. They stay where they
are, so nothing is left behind when a weapon goes in the middle of a motion; the next one with the number gets it for its own first motion, or for none (the program itself only fills an empty number).
Also here, AOTI's way with effects: a blow's effect ends with the blade's trail (4DB930; 8201874C), and a double saber's that belongs to the blow isn't shown at both ends all the time (821E2888)."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, patch_check      # noqa: E401, E402

SHEET = os.path.join(HERE, '..', 'sheets', 'second_motion.json')
SAVE, REST = 0x8263A588, 0x8263A5D8      # r28 to r31 and the way back
FIND, TEXT, KNOW, FORGET, RECORD = 0x825EC9D8, 0x825EE2A8, 0x821F7AA8, 0x821F7B68, 0x8215D648      # a file of a pack; a motion's name known, forgotten; a motion's record {name, from, to, speed, blend, times}
PLAYER, START, KILL = 0x821F9E10, 0x821F9E60, 0x821A5168      # a model's player made, a motion started by its number; an effect ended
FIRST, NUMBERS, RATE = 0xBB5, 0x828F89C4, 0x82714404      # the first weapon's number, the table of all motions by number, pictures a second
BLOW = 0x8201693B                                      # by an effect's number: 1 = it belongs to the blow
REST_, IN_USE, AT_END = ord('w'), ord('u'), ord('e')
ha = lambda v: (v + 0x8000) >> 16 & 0xFFFF


class Asm(mag_patch.Asm):
    def lha(self, t, o, a): self.d(42, t, a, o)
    def sth(self, t, o, a): self.d(44, t, a, o)
    def divw(self, t, a, b): self.x(t, a, b, 491)
    def lbzx(self, t, a, b): self.x(t, a, b, 87)
    def slwi(self, a, s, n): self.rlwinm(a, s, n, 0, 31 - n)
    def srwi(self, a, s, n): self.rlwinm(a, s, 32 - n, n, 31)
    def oris(self, a, s, v): self.d(25, s, a, v)
    def mtlr(self, r): self.x(r, 8, 0, 467)
    def bnelr(self): self.e(0x4C820020)
    def begin(self, room): self.mflr(12); self.bl(SAVE); self.stwu(1, -room, 1)
    def end(self, room): self.addi(1, 1, room); self.ba(REST)


def sheet(): return json.load(open(SHEET, encoding='utf-8'))


def build(d, labels):
    a = Asm(int(d['code_address'], 16), labels); data = int(d['data_address'], 16); types, records = data + 0x30, data + 0x60; L = a.lab

    def state(t, place, part, tmp):      # t = the 4 bytes of this place's part
        a.slwi(tmp, part, 1); a.add(tmp, tmp, place); a.lha(tmp, 6, tmp); a.slwi(tmp, tmp, 2); a.addr(t, data); a.add(t, t, tmp)

    # r31 the weapon's place, r5 the letter, r6 the part, r4 where to: the name a motion is known by, 8 letters: the letter, the model's number in two, the part; and the same again, as the last four don't count (821F7958)
    L('name'); a.lhz(7, 2, 31); a.rlwinm(8, 7, 11, 11, 15); a.rlwinm(7, 7, 8, 19, 23); a.orr(8, 8, 7); a.orr(8, 8, 6); a.slwi(7, 5, 24); a.orr(8, 8, 7); a.oris(8, 8, 0x0040); a.ori(8, 8, 0x4040)
    a.stw(8, 0, 4); a.stw(8, 4, 4); a.li(8, 0); a.stb(8, 8, 4); a.blr()

    # 821CC088: stw r29,0x48(r30) | r29 the motion for the rest, 0 none, else its name goes to r1+50 (free up to 5F here; from A8 on lie the caller's registers) (the two places that read it, 821CC090 and 821CC0B4, are turned there); r31 the place, r28 the part
    L('rest'); a.stw(29, 0x48, 30); a.cmplwi(29, 0); a.bne('rest1'); a.ba(0x821CC0D4)
    L('rest1'); a.addi(4, 1, 0x50); a.li(5, REST_); a.mr(6, 28); a.bll('name'); a.addi(3, 1, 0x50); a.bl(FORGET); a.ba(0x821CC090)      # a name known already keeps its old file (821F7AA8), and that may be gone
    # 821CAEB8: bl TEXT | the same name when a weapon that was put away comes again: r3 where to, r31 the place, r28 the part
    L('again'); a.mr(4, 3); a.li(5, REST_); a.mr(6, 28); a.b('name')

    # 821CC0D4: lbz r11,0xB(r31) | r31 the place, r28 the part, r24 its motion's number, r25 the pack, r23 -> 'it has a motion', r16 = 1; <model>.ynm still stands at r1+80. r22 and r29 are written anew behind
    L('come'); a.li(29, 0); a.li(22, IN_USE)
    L('come1'); a.stb(22, 0x80, 1); a.li(6, 0); a.word(5, 0x594E4D00); a.addi(4, 1, 0x80); a.mr(3, 25); a.bl(FIND); a.cmplwi(3, 0); a.beq('come2')
    a.stw(3, 0x5C, 1); a.addi(4, 1, 0x50); a.mr(5, 22); a.mr(6, 28); a.bll('name'); a.addi(3, 1, 0x50); a.bl(FORGET); a.lwz(3, 0x5C, 1); a.addi(4, 1, 0x50); a.bl(KNOW); a.clrlwi_(3, 3, 24); a.beq('come2'); a.li(11, 1); a.cmplwi(22, IN_USE); a.beq('come3'); a.li(11, 2); L('come3'); a.orr(29, 29, 11)
    L('come2'); a.cmplwi(22, IN_USE); a.li(22, AT_END); a.beq('come1')
    a.addi(11, 24, -FIRST); a.slwi(11, 11, 2); a.addr(10, data); a.slwi(9, 29, 16); a.stwx(9, 10, 11); a.lis(10, ha(NUMBERS)); a.lwz(10, NUMBERS, 10); a.lwz(10, 0, 10); a.add(10, 10, 11); a.li(9, 0); a.lwz(11, 0x48, 30); a.cmplwi(11, 0); a.beq('come5'); a.mr(9, 17)
    L('come5'); a.stw(9, FIRST * 4, 10); a.cmplwi(29, 0); a.beq('come4'); a.sth(16, 0, 23)
    L('come4'); a.lbz(11, 0xB, 31); a.ba(0x821CC0D8)

    # 821CB184: bl FORGET | r31 the place, r30 the part, r1+50 room for a name; only when nobody has this model any more
    L('gone')
    for letter in (REST_, IN_USE, AT_END): a.li(5, letter); a.mr(6, 30); a.addi(4, 1, 0x50); a.bll('name'); a.addi(3, 1, 0x50); a.bl(FORGET)
    a.ba(0x821CB188)

    # 821CAD84: lwz r11,0(r31) | r31 the manager, which is about to end (an area is left): what a weapon still held has made known goes with it; SEGA's own code leaves it
    L('end'); a.begin(0x90); a.mr(28, 31); a.li(29, 0)
    L('end1'); a.lwz(11, 8, 28); a.cmplwi(11, 0); a.beq('end9'); a.mulli(31, 29, 0xA8); a.add(31, 31, 11); a.lbz(11, 0, 31); a.cmplwi(11, 0); a.beq('end3'); a.li(30, 0)
    L('end2')
    for letter in (REST_, IN_USE, AT_END): a.li(5, letter); a.mr(6, 30); a.addi(4, 1, 0x50); a.bll('name'); a.addi(3, 1, 0x50); a.bl(FORGET)
    a.addi(30, 30, 1); a.cmplwi(30, 2); a.blt('end2')
    L('end3'); a.addi(29, 29, 1); a.cmplwi(29, 18); a.blt('end1')
    L('end9'); a.mr(3, 28); a.lwz(11, 0, 28); a.end(0x90)

    # play(r3 the place, r4 the part, r5 the letter, or 0: the motion for the rest)
    L('play'); a.begin(0xA0); a.mr(31, 3); a.slwi(10, 4, 2); a.add(10, 10, 3); a.lwz(29, 0x2C, 10); a.cmplwi(29, 0); a.beq('play9')
    a.slwi(10, 4, 1); a.add(10, 10, 3); a.lha(28, 6, 10); a.mulli(30, 4, 0x18); a.add(30, 30, 3); a.addi(30, 30, 0x54); a.cmplwi(5, 0); a.beq('play2')      # r30 the record: the place's own, for the rest
    a.mr(6, 4); a.li(30, 1); a.lbz(11, 0x15, 3); a.cmplwi(11, 0x17); a.bne('play1'); a.slwi(10, 28, 2); a.addr(11, data); a.add(10, 10, 11); a.lbz(10, 1, 10); a.andi_(10, 10, 2); a.bne('play1'); a.li(30, 0xFF)
    L('play1'); a.addi(4, 1, 0x50); a.bll('name'); a.lis(11, 0x8200); a.lfs(1, 0x9FC, 11); a.addi(4, 1, 0x50); a.mr(6, 30); a.mulli(30, 28, 0x18); a.addr(11, records); a.add(30, 30, 11); a.mr(3, 30); a.bl(RECORD)
    L('play2'); a.lis(11, ha(NUMBERS)); a.lwz(11, NUMBERS, 11); a.lwz(11, 0, 11); a.slwi(10, 28, 2); a.add(11, 10, 11); a.stw(30, FIRST * 4, 11)
    a.addi(28, 28, FIRST); a.addi(3, 29, 0xA4); a.lwz(11, 4, 3); a.cmplwi(11, 0); a.bne('play3')
    a.stw(28, 0x60, 1); a.li(11, 0x1FC8); a.stw(11, 0x64, 1); a.li(11, 1); a.stb(11, 0x68, 1); a.addi(4, 1, 0x60); a.bl(PLAYER)
    L('play3'); a.addi(3, 29, 0xA4); a.mr(4, 28); a.li(5, 1); a.bl(START)
    L('play9'); a.end(0xA0)

    # use(r3 the weapon, r4: 0 he begins to strike or shoot, 1 a shot, 2 a blow's mark)
    L('use'); a.begin(0x70); a.lwz(31, 0x7C, 3); a.cmplwi(31, 0); a.beq('use9'); a.lbz(11, 0, 31); a.cmplwi(11, 2); a.bne('use9')
    a.cmplwi(4, 2); a.beq('use2'); a.lbz(11, 0x15, 31); a.li(10, 1); a.cmplwi(11, 0xE); a.blt('use1'); a.cmplwi(11, 0xF); a.beq('use1'); a.lwz(9, 0x34, 3); a.word(8, 0x01110003); a.cmplw(9, 8); a.beq('use1'); a.li(10, 0)
    L('use1'); a.xor(10, 10, 4); a.cmplwi(10, 1); a.bne('use9')
    L('use2'); a.li(30, 0)
    L('use3'); a.lbz(11, 1, 31); a.cmplw(30, 11); a.bge('use9'); state(28, 31, 30, 10); a.lbz(11, 1, 28); a.andi_(10, 11, 1); a.beq('use5'); a.andi_(11, 11, 2); a.beq('use4')
    a.lbz(10, 0x15, 31); a.addr(9, types); a.lbzx(9, 9, 10); a.lis(11, ha(RATE)); a.lwz(11, RATE, 11); a.mullw(9, 9, 11); a.li(11, 30); a.divw(9, 9, 11); a.sth(9, 2, 28); a.lbz(11, 0, 28); a.cmplwi(11, 1); a.beq('use5')
    L('use4'); a.li(11, 1); a.stb(11, 0, 28); a.mr(3, 31); a.mr(4, 30); a.li(5, IN_USE); a.bll('play')
    L('use5'); a.addi(30, 30, 1); a.b('use3')
    L('use9'); a.end(0x70)

    # 8223158C: bl 82231118 | r30 the weapon or 0, r31 = r3 the character: a character begins to strike, shoot or cast
    L('begins'); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); a.cmplwi(30, 0); a.beq('begins1'); a.mr(3, 30); a.li(4, 0); a.bll('use')
    L('begins1'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); a.mr(3, 31); a.ba(0x82231118)
    # table of the weapons of the hand, place 76 (821E26D8): a blow's mark
    L('mark'); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); a.stw(3, 0x50, 1); a.bl(0x821E26D8); a.lwz(3, 0x50, 1); a.li(4, 2); a.bll('use'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); a.blr()
    # table of the guns, place 76 (821E3650: only for r5 0 and 1; what 821C87F8 says is whether there was a shot)
    L('shot'); a.cmplwi(5, 1); a.bgt('shot2'); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); a.stw(3, 0x50, 1); a.mr(4, 6); a.bl(0x821C87F8); a.clrlwi_(3, 3, 24); a.beq('shot1'); a.lwz(3, 0x50, 1); a.li(4, 1); a.bll('use')
    L('shot1'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); L('shot2'); a.blr()

    # tend: r31 the place, r30 the part, every picture, when the model has just moved on: close, or go back to rest
    L('tend'); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); state(9, 31, 30, 11); a.lbz(10, 0, 9); a.cmplwi(10, 0); a.beq('tend9'); a.lhz(10, 2, 9); a.cmplwi(10, 0); a.beq('tend1')
    a.addi(10, 10, -1); a.sth(10, 2, 9); a.cmplwi(10, 0); a.bne('tend9'); a.li(10, 2); a.li(5, AT_END); a.b('tend2')
    L('tend1'); a.slwi(11, 30, 2); a.add(11, 11, 31); a.lwz(10, 0x84, 11); a.cmplwi(10, 0); a.beq('tend9')      # nothing for the rest: it stays as it is
    a.lwz(10, 0x2C, 11); a.cmplwi(10, 0); a.beq('tend9'); a.lwz(10, 0xA8, 10); a.cmplwi(10, 0); a.beq('tend9'); a.lwz(10, 0, 10); a.cmplwi(10, 0); a.beq('tend9'); a.lwz(10, 0x30, 10); a.andis_(10, 10, 1); a.beq('tend9')
    a.li(10, 0); a.li(5, 0)
    L('tend2'); a.stb(10, 0, 9); a.mr(3, 31); a.mr(4, 30); a.bll('play')
    L('tend9'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); a.blr()
    # 821CB8A8: lbzx r11,r23,r30 | r31 the place, r30 the part. The function has saved its way back
    L('frame'); a.bll('tend'); a.lbzx(11, 23, 30); a.ba(0x821CB8AC)
    # 821CB7D0: lbz r11,0x15(r31) | a double saber's model is never moved on by the beta (821CB7D8: only its effect is), as none of its own has a motion: here it is, as every other weapon's at 821CB890
    L('double'); a.lbz(11, 0x15, 31); a.cmplwi(11, 4); a.beq('double1'); a.ba(0x821CB854)
    L('double1'); a.lhz(11, 0x8C, 31); a.cmplwi(11, 0); a.beq('double2'); a.lwz(3, 0x2C, 31); a.cmplwi(3, 0); a.beq('double2'); a.li(30, 0); a.lis(11, 0x8203); a.lfs(1, -0x518, 11); a.lwz(11, 0, 3); a.lwz(11, 4, 11); a.mtctr(11); a.bctrl(); a.bll('tend')
    L('double2'); a.ba(0x821CB7DC)

    # table of the weapons of the hand, place 80 (821E2778): the blade's trail ends, and with it the blow's effect
    L('trail'); a.begin(0x70); a.mr(31, 3); a.bl(0x821E2778); a.lwz(31, 0x7C, 31); a.cmplwi(31, 0); a.beq('trail9'); a.lbz(11, 0x90, 31); a.cmplwi(11, 0x40); a.bge('trail9'); a.lis(10, ha(BLOW)); a.add(10, 10, 11); a.lbz(10, BLOW, 10); a.cmplwi(10, 0)
    a.beq('trail9'); a.li(30, 0)
    L('trail1'); a.slwi(29, 30, 3); a.add(29, 29, 31); a.ld(3, 0x98, 29); a.li(4, 1); a.bl(KILL); a.li(11, -1); a.std(11, 0x98, 29); a.add(11, 30, 31); a.li(10, 0); a.stb(10, 0x92, 11); a.addi(30, 30, 1); a.cmplwi(30, 2); a.blt('trail1')
    L('trail9'); a.end(0x70)
    # 821E2888: bl 821CBA28 | a double saber comes into the hand: its effect at both ends, unless it belongs to the blow
    L('saber'); a.lbz(11, 0x90, 3); a.lis(10, ha(BLOW)); a.add(10, 10, 11); a.lbz(10, BLOW, 10); a.cmplwi(10, 0); a.bnelr(); a.ba(0x821CBA28)
    return a.w


def rows(on=None):
    d = sheet()
    if not (d['on'] if on is None else on): return []
    labels = {}; w = build(d, labels); w = build(d, labels); im, out = patch_check.image(), []; base = int(d['code_address'], 16)
    if len(w) * 4 > d['code_size']: raise SystemExit('second_motion: %d bytes of code, room for %d' % (len(w) * 4, d['code_size']))
    types = bytes(int(d['close_after'].get(str(t), 0)) for t in range(28))

    def row(id, at, b, why):
        old = im[at - 0x82000000:at - 0x82000000 + len(b)].ljust(len(b), b'\0') if im else None
        out.append({'id': 'weapon-motion-' + id, 'type': 'bytes', 'address': '0x%08X' % at, 'value': b.hex().upper(), 'max_len': len(b), 'purpose': why, 'source': 'tools/second_motion_patch.py; AOTI PC 4F0E80, 4F1130, 4F1640', **({'original': old.hex().upper()} if old is not None else {})})
    word = lambda v: struct.pack('>I', v & 0xFFFFFFFF); jump = lambda at, n, link=0: word(18 << 26 | (labels[n] - at) & 0x03FFFFFC | link)
    row('code', base, b''.join(map(word, w)), "a weapon's motion for the blow or shot, and what ends its effect: " + ', '.join(n for n in labels if not n[-1].isdigit()))
    row('types', int(d['data_address'], 16) + 0x30, types, 'after how many 1/30 seconds a weapon of each type closes again')
    row('rest', 0x821CC088, jump(0x821CC088, 'rest'), 'the motion for the rest is known by the model, not by the part: several weapons have parts of one name, and the one that came first gave its motion to all')
    row('rest-1', 0x821CC090, word(0x38810050), 'its name stands at r1+50'); row('rest-2', 0x821CC0B4, word(0x38810050), 'its name stands at r1+50'); row('again', 0x821CAEB8, jump(0x821CAEB8, 'again', 1), 'the same name when it was only put away')
    row('come', 0x821CC0D4, jump(0x821CC0D4, 'come'), 'a weapon model has come: its other motions are made known'); row('gone', 0x821CB184, jump(0x821CB184, 'gone'), 'the last one of a model has gone: their names go too')
    row('end', 0x821CAD84, jump(0x821CAD84, 'end', 1), 'an area is left with a weapon in the hand: its names are forgotten too')
    row('begins', 0x8223158C, jump(0x8223158C, 'begins', 1), 'a character begins to strike or shoot'); row('mark', 0x8201873C, word(labels['mark']), "a blow's mark"); row('shot', 0x820188CC, word(labels['shot']), 'a shot')
    row('frame', 0x821CB8A8, jump(0x821CB8A8, 'frame'), 'every frame: close, or go back to rest'); row('double', 0x821CB7D0, jump(0x821CB7D0, 'double'), "a double saber's model moves on too"); row('trail', 0x8201874C, word(labels['trail']), "the blade's trail ends"); row('saber', 0x821E2888, jump(0x821E2888, 'saber', 1), 'a double saber comes into the hand')
    return out


if __name__ == '__main__':
    R = rows(True); print(len(R), 'rows;', R[0]['max_len'], 'of', sheet()['code_size'], 'bytes of code'); [print(r['id'], r['address'], r['value'][:40], '|', r.get('original', '')[:16]) for r in R]
