"""Foverse (number 5, fire kind 4) and Nagrants (number 49, light kind 8), PSP Infinity's two technics with classes of their own (08A93340, 08A8FA5C), as one class for our program (added 2026-12-26).
The entry's first byte ends in 6 (a kind of technic the program lacks: 821D5610 turns it away) and brings the cast here. The object is Sega's (821EC500, its lists, its ends); behind it stand three places: a ball of
Foverse or a beam of Nagrants each, with its own hit area. Everything is kept in the object, nothing outside it.
Rows of itemTechParam (the ten bytes from +2, s16 each; the other columns as for every technic):
 Foverse   +0 enemies at once 1, +1 balls 1/2/3, +2 turn a tick in 1/65536 (1092, 910, 728), +4 0, +6 size of a ball x 100 (400, 500, 600), +8 ticks it stays (600, 1200, 1800), +0xA 0
 Nagrants  +0 10, +1 beams 3, +2 how far ahead they aim x 100 (16000, 20000, 23000), +4 way a tick x 100 (333, 417, 500), +6 size x 100 (750), +8 how sharply they turn a tick x 100 (26, 23, 19), +0xA 0
Entries (0x14 bytes, big-endian): Foverse 06 30 00 00, up 0, forward 0; Nagrants 06 10 00 00, up 0, forward 1700; then the three sound words (first the cast's or each beam's, second the hit's).
The effect archive's parts, in the order itemTechList's names count them: Foverse 0 the lasting ring (eff_th_fire_ball_lvNN of Infinity's shared pack: it must be first, it is the one that is moved and ended), 1 the
start (eff_th_fire_dress_lvNN, once); Nagrants 0 the start (eff_th_light_lazer_st_lvN, once), 1 the beam (eff_th_light_lazer_beam_lvN). A third part is not asked for."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mag_patch      # noqa: E402
CODE, CODE_END, SIZE = 0x827078E8, 0x82708000, 0x1B0
FOVERSE, NAGRANTS, HITS, GAP, LIFE = 5, 49, 10, 20, 180
SLOT, STEP, MASK, HANDLE, LEFT, WAY, POS, LIGHT = 0xC0, 0x50, 0, 0x24, 0x28, 0x2C, 0x38, 0x48      # a place: mask of who was hit and 32 bytes 821D7A68 writes; hit area; hits or ticks left; way; where; light
ANGLE, COUNT, AIM = 0xB8, 0xBC, 0xAC      # Foverse: angle, ticks left. Nagrants: ticks to the next beam, beams out; where they aim (3 floats)
FRAME, SAVED, MTX, VEC = 0xD0, 0x9C, 0x50, 0x90
f32 = lambda *v: struct.unpack('>%dI' % len(v), struct.pack('>%df' % len(v), *v))


def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def assemble(lab):
    a = mag_patch.Asm(CODE, lab)
    L = lambda n: lab.get(n, a.at())
    call = lambda to: a.e(branch(a.at(), to if isinstance(to, int) else L(to), 1)); go = lambda to: a.e(branch(a.at(), to if isinstance(to, int) else L(to)))
    beq, bne, bgt, ble, bge = (lambda n, bo=bo, bi=bi: a.bc(bo, bi, n) for bo, bi in ((12, 2), (4, 2), (12, 1), (4, 1), (4, 0)))
    truth = lambda: a.clrlwi_(11, 3, 24); lha = lambda r, o, b: a.d(42, r, b, o); m = lambda: a.addi(3, 1, MTX); stfs = lambda f, o, b: a.d(52, f, b, o)
    def fp(op, d, x, y, c, xo): a.e(op << 26 | d << 21 | x << 16 | y << 11 | c << 6 | xo << 1)
    def enter(): a.e(0x7D8802A6); call(0x8263A588); a.stwu(1, -FRAME, 1)
    def leave(): a.addi(1, 1, FRAME); go(0x8263A5D8)
    # ---- what stands still
    a.lab('up'); [a.e(x) for x in f32(0, 10, 0)]
    a.lab('out'); [a.e(x) for x in f32(15, 0, 0)]      # the balls stand on the side the ring's lights are on
    a.lab('fan')
    for v in ((-5, 4, .4), (0, 5, .4), (5, 4, .4)): n = sum(c * c for c in v) ** .5; [a.e(x) for x in f32(*(c / n for c in v))]
    a.lab('table'); [a.e(x) for x in (L('gone'), 0x821D7D48, 0x821D6550, 0x821D6568, 0x821D7340, L('tick'), 0x821D73F0, L('start'), 0x821D61A8, L('end'), 0x82153158)]
    # ---- small helpers; they keep the return address in the caller's frame
    a.lab('hundredth'); a.lis(11, 0x8201); a.lfs(0, 0xA90C, 11); go('number')                              # r3 -> f1 = r3 / 100
    a.lab('turn'); a.lis(11, 0x8200); a.lfs(0, 0xBF0, 11)                                                   # r3 -> f1: 1/65536 turns -> radians
    a.lab('number'); a.std(3, 0x40, 1); a.lfd(1, 0x40, 1); fp(63, 1, 0, 1, 0, 846); fp(63, 1, 0, 1, 0, 12); fp(59, 1, 1, 0, 0, 25); a.e(0x4E800020)      # fcfid, frsp, fmuls
    a.lab('at'); a.e(0x7C0802A6); a.stw(0, SAVED, 1); a.stw(4, SAVED + 4, 1); m(); call(0x82607EF0); m(); a.lwz(4, SAVED + 4, 1); call(0x826075D8); go('back')      # r4 a place in the world -> the matrix there
    a.lab('area'); a.e(0x7C0802A6); a.stw(0, SAVED, 1); a.stw(5, SAVED + 4, 1); lha(3, 0x24, 31); call('hundredth'); a.lwz(5, SAVED + 4, 1); a.mr(3, 31); call(0x821D6748); a.lwz(3, 0x9C, 31); a.stw(3, HANDLE, 30); call(0x8218D4B0); go('back')      # a hit area at r5 for the place r30, switched on
    a.lab('drop'); a.e(0x7C0802A6); a.stw(0, SAVED, 1); a.lwz(3, HANDLE, 30); call(0x8218D330); a.ld(3, LIGHT, 30); a.li(4, 1); call(0x821A5168); a.li(11, -1); a.stw(11, HANDLE, 30); a.std(11, LIGHT, 30)      # the place r30 given back
    a.lab('back'); a.lwz(0, SAVED, 1); a.e(0x7C0803A6); a.e(0x4E800020)
    a.lab('move'); a.e(0x7C0802A6); a.stw(0, SAVED, 1); a.lwz(3, HANDLE, 30); a.stw(3, 0x9C, 31); a.li(4, 0); a.addi(5, 31, 0x84); a.li(6, 0); call(0x8218D8E0)      # the place's hit area to +0x84, and its hits
    a.mr(3, 31); a.mr(4, 30); a.li(5, 0); a.li(6, 1); call(0x821D7A68); go('back')
    # ---- the cast: 821D5610 with a sixth kind. r29 the row, r31 the weapon, r27 the button
    a.lab('cast'); a.cmplwi(10, 6); beq('cast1'); go(0x821D5888)
    a.lab('cast1'); a.li(3, SIZE); call(0x8219CE10); a.cmplwi(3, 0); bne('cast2'); go(0x821D5840)
    a.lab('cast2'); a.rlwinm(6, 27, 0, 24, 31); a.mr(5, 29); a.mr(4, 31); call(0x821EC500); a.addr(11, L('table')); a.stw(11, 0, 3); a.li(11, -1); a.li(10, 0)
    for i in range(3): a.stw(11, SLOT + STEP * i + HANDLE, 3); a.std(11, SLOT + STEP * i + LIGHT, 3); a.stw(10, SLOT + STEP * i + MASK, 3)
    a.stw(10, ANGLE, 3); a.stw(10, COUNT, 3); a.lbz(9, 0x73, 3); a.cmplwi(9, FOVERSE); bne('cast4')
    a.lis(9, 0x8290); a.lwz(9, 0x878C, 9); a.lwz(8, 0x480, 9); a.addi(9, 9, 0x484); a.li(10, 1); a.lwz(5, 0x50, 3)                      # a new ring ends the caster's old one
    a.lab('cast3'); a.cmplw(8, 9); beq('cast4'); a.lwz(7, 8, 8); a.lwz(8, 4, 8); a.cmplw(7, 3); beq('cast3'); a.lwz(6, 0x50, 7); a.cmplw(6, 5); bne('cast3')
    a.lbz(6, 0x73, 7); a.cmplwi(6, FOVERSE); bne('cast3'); a.stb(10, 0x78, 7); go('cast3')
    a.lab('cast4'); go(0x821D5840)
    # ---- the end, and the object given back
    a.lab('end'); a.li(4, -1)
    a.lab('gone'); enter(); a.mr(31, 3); a.mr(28, 4); a.addi(30, 31, SLOT); a.li(29, 3)
    a.lab('gone1'); call('drop'); a.addi(30, 30, STEP); a.e(0x37BDFFFF); bgt('gone1')                          # addic. r29,r29,-1
    a.li(11, -1); a.stw(11, 0x9C, 31); a.mr(3, 31); a.mr(4, 28); a.cmpwi(28, -1); beq('gone2'); call(0x821EE418); go('gone3')
    a.lab('gone2'); call(0x821D6158)
    a.lab('gone3'); leave()
    # ---- the start: +0x84 is the place, r5 the way from there
    a.lab('start'); enter(); a.mr(31, 3); a.mr(4, 5); a.addi(3, 31, 0x84); call(0x82606D78); a.addi(30, 31, SLOT); a.lbz(29, 0x1F, 31); a.lbz(11, 0x73, 31); a.cmplwi(11, FOVERSE); bne('start3')
    a.lab('start1'); a.addi(5, 31, 0x84); call('area'); a.li(11, HITS); a.stw(11, LEFT, 30); a.addi(30, 30, STEP); a.e(0x37BDFFFF); bgt('start1')
    lha(11, 0x26, 31); a.stw(11, COUNT, 31); a.lwz(11, 0x80, 31); a.rlwinm(11, 11, 0, 16, 31); a.stw(11, ANGLE, 31); a.li(6, 1); go('start5')
    a.lab('start3'); m(); call(0x82607EF0); a.e(58 << 26 | 3 << 21 | 31 << 16 | 0x80 | 2); call('turn'); m(); call(0x82607E70)      # lwa r3,0x80(r31)
    a.li(11, 0); a.stw(11, VEC, 1); a.stw(11, VEC + 4, 1); lha(3, 0x20, 31); call('hundredth'); stfs(1, VEC + 8, 1); a.addi(3, 31, AIM); a.addi(4, 1, MTX); a.addi(5, 1, VEC); call(0x82607570); a.addi(3, 31, AIM); a.addi(4, 31, 0x84); call(0x82606D78)
    a.addr(28, L('fan')); a.li(29, 3)
    a.lab('start4'); a.addi(3, 30, POS); a.addi(4, 31, 0x84); call(0x82606B68); a.addi(3, 30, WAY); a.addi(4, 1, MTX); a.mr(5, 28); call(0x82607570); a.addi(28, 28, 12); a.addi(30, 30, STEP); a.e(0x37BDFFFF); bgt('start4'); a.li(6, 0)
    a.lab('start5'); a.lis(11, 0x8200); a.lfs(1, 0xC64, 11); a.addi(4, 31, 0x84); a.mr(3, 31); call(0x821D6D38); a.lbz(11, 0x73, 31); a.cmplwi(11, FOVERSE); bne('start6'); call('sound')
    a.lab('start6'); a.li(11, -1); a.stw(11, 0x9C, 31); a.li(3, 1); leave()
    a.lab('sound'); a.mr(3, 31); a.li(4, 0); a.addi(5, 31, 0x84); go(0x821D6330)
    # ---- every tick
    a.lab('tick'); enter(); a.mr(31, 3); a.lbz(11, 0x78, 31); a.cmplwi(11, 0); bne('over')
    a.lwz(3, 0x50, 31); call(0x8222DC10); a.stw(3, 0x30, 31); a.mr(28, 3); a.cmplwi(28, 0); beq('over')                                 # the caster is there,
    a.lwz(11, 0, 28); a.lwz(11, 0x30, 11); a.e(0x7D6903A6); a.e(0x4E800421); truth(); beq('over'); a.lbz(11, 0x214, 28); a.cmplwi(11, 7); beq('over')      # on this map, and not down
    a.mr(3, 28); call(0x822334A8); truth(); beq('tick1'); a.mr(3, 31); a.li(4, 0); call(0x821D6090); truth(); beq('over')                          # one's own: the technic still on the weapon
    a.lab('tick1'); a.li(11, 1); a.stb(11, 0x71, 31); a.addi(30, 31, SLOT); a.li(29, 3); a.li(11, 0); a.stw(11, VEC + 0x14, 1); a.lbz(11, 0x73, 31); a.cmplwi(11, FOVERSE); bne('beams')
    # Foverse. The light's three balls lie round its z axis (its nodes: 7.5 along x, turned 0, 120, 240 about z) and Infinity hangs it on a point of the body and turns it about that z (08A938D4, 08D7B0D0), flat as the hits go
    # (08A93948). Here: turned about the world's y, then laid down by -90 degrees about x; from there a turn about z is one about the world's y, and the place on the x axis is the same as before.
    a.lwz(11, COUNT, 31); a.addi(11, 11, -1); a.stw(11, COUNT, 31); a.cmpwi(11, 0); ble('over')
    a.addi(3, 31, 0x84); a.addi(4, 28, 0x54); call(0x825F6798); a.addi(4, 31, 0x84); call('at'); m(); a.addr(4, L('up')); call(0x826075D8)
    a.lwz(11, ANGLE, 31); lha(3, 0x20, 31); a.add(3, 3, 11); a.rlwinm(3, 3, 0, 16, 31); a.stw(3, ANGLE, 31); a.cmplw(3, 11); bge('ring1'); a.li(11, 0); [a.stw(11, SLOT + STEP * i, 31) for i in range(3)]      # once round: each may be hit again
    a.lab('ring1'); call('turn'); m(); call(0x82607E70); a.lis(11, 0x8201); a.lfs(1, 0x8D90, 11); m(); call(0x82607E30); a.ld(3, 0x68, 31); a.addi(4, 1, MTX); call(0x821A5200); a.lbz(11, 0x1F, 31); a.lis(10, 1); a.x(28, 10, 11, 459)      # divwu r28 = 65536 / balls
    a.lab('ring2'); a.lwz(11, HANDLE, 30); a.cmpwi(11, -1); beq('ring3'); a.stw(11, VEC + 0x14, 1); a.addi(3, 31, 0x84); a.addi(4, 1, MTX); a.addr(5, L('out')); call(0x826074E8); call('move'); a.cmpwi(3, 0); beq('ring3')
    a.lwz(11, LEFT, 30); a.addi(11, 11, -1); a.stw(11, LEFT, 30); a.cmpwi(11, 0); bgt('ring3'); call('drop')
    a.lab('ring3'); a.mr(3, 28); call('turn'); m(); call(0x82607EB0); a.addi(30, 30, STEP); a.e(0x37BDFFFF); bgt('ring2')
    a.lab('any'); a.li(11, -1); a.stw(11, 0x9C, 31); a.lwz(11, VEC + 0x14, 1); a.cmpwi(11, 0); bne('tick2')      # nothing left of it
    a.lab('over'); a.mr(3, 31); call('end')
    a.lab('tick2'); leave()
    # Nagrants
    a.lab('beams'); a.lwz(11, COUNT, 31); a.lbz(10, 0x1F, 31); a.cmpw(11, 10); bge('beams2'); a.stw(10, VEC + 0x14, 1); a.lwz(9, ANGLE, 31); a.addi(9, 9, -1); a.stw(9, ANGLE, 31); a.cmpwi(9, 0); bgt('beams2')
    a.li(9, GAP); a.stw(9, ANGLE, 31); a.addi(10, 11, 1); a.stw(10, COUNT, 31); a.mulli(11, 11, STEP); a.add(30, 30, 11); a.li(11, LIFE); a.stw(11, LEFT, 30)
    a.addi(5, 30, POS); call('area'); a.addi(4, 30, POS); call('at'); a.lbz(3, 0x73, 31); a.lbz(4, 0x74, 31); a.li(5, 1); call(0x821D95C8); a.mr(4, 3); a.lis(3, 0x8290); a.lwz(3, 0x958C, 3); a.addi(5, 1, MTX); a.li(6, 0); a.li(7, 0); a.li(8, 0x40); call(0x821A5018); a.std(3, LIGHT, 30)
    a.addi(3, 31, 0x84); a.addi(4, 30, POS); call(0x82606B68); call('sound'); a.addi(30, 31, SLOT)
    a.lab('beams2'); a.lwz(11, HANDLE, 30); a.cmpwi(11, -1); beq('beams5'); a.stw(11, VEC + 0x14, 1); a.lwz(11, LEFT, 30); a.addi(11, 11, -1); a.stw(11, LEFT, 30); a.cmpwi(11, 0); ble('beams3'); a.ld(3, LIGHT, 30); call(0x821A51B8); truth(); beq('beams4')
    a.lab('beams3'); call('drop'); go('beams5')
    a.lab('beams4'); lha(3, 0x22, 31); call('hundredth'); a.addi(11, 30, WAY); a.li(10, 3); a.e(0x7D4903A6)                                # mtctr r10
    a.lab('go'); a.lfs(0, 0, 11); a.lfs(13, POS - WAY, 11); fp(59, 0, 0, 13, 1, 29); stfs(0, POS - WAY, 11); a.addi(11, 11, 4); a.e(0x42000000 | (a.L('go') - a.at()) & 0xFFFC)      # where += way x speed
    a.addi(3, 31, 0x84); a.addi(4, 30, POS); call(0x82606B68); call('move'); a.addi(4, 30, POS); call('at'); a.ld(3, LIGHT, 30); a.addi(4, 1, MTX); call(0x821A5200)
    a.addi(3, 1, VEC); a.addi(4, 31, AIM); a.addi(5, 30, POS); call(0x82606EF0); a.addi(3, 1, VEC); call(0x82606F48); lha(3, 0x26, 31); call('hundredth'); a.lis(11, 0x8200); a.lfs(2, 0x9FC, 11); fp(59, 2, 2, 1, 0, 20)      # f2 = 1 - f1
    a.addi(11, 30, WAY); a.addi(9, 1, VEC); a.li(10, 3); a.e(0x7D4903A6)
    a.lab('bend'); a.lfs(0, 0, 11); a.lfs(13, 0, 9); fp(59, 0, 0, 0, 2, 25); fp(59, 0, 13, 0, 1, 29); stfs(0, 0, 11); a.addi(11, 11, 4); a.addi(9, 9, 4); a.e(0x42000000 | (a.L('bend') - a.at()) & 0xFFFC); a.addi(3, 30, WAY); call(0x82606F48)
    a.lab('beams5'); a.addi(30, 30, STEP); a.e(0x37BDFFFF); bgt('beams2'); go('any')
    return a


def code():
    lab = {}; assemble(lab)
    for _ in range(3): a = assemble(lab)
    if a.at() > CODE_END: raise SystemExit('too long')
    return b''.join(struct.pack('>I', w) for w in a.w), lab


def rows():
    """[(id, address, value: an int or bytes, as it is, why)]"""
    b, lab = code(); h = 0x821D5720
    return [('ring-beams-code', CODE, b, bytes(len(b)), 'Foverse and Nagrants: start, tick, end (assemble)'),
            ('ring-beams-kind', h, 0x419A0018, 0x409A0168, '821D5610, the cast: the fifth kind goes on as before (beq cr6, 821D5738)'),
            ('ring-beams-cast', h + 4, branch(h + 4, lab['cast']), 0x554B063F, 'the same: any other kind is looked at in our piece, which turns all but the sixth away as before')]


if __name__ == '__main__':
    for r in rows(): print(r[0], '%08X' % r[1], len(r[2]) if isinstance(r[2], bytes) else '%08X' % r[2])
