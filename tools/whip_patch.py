"""The whips' lash, in the game (added 2026-12-29; sheets/whip_lash.json). usage: python -X utf8 tools/whip_patch.py [size]      the rows whip-* come through tools/gen.py (none with on: 0); tools/whip_patch_test.py checks them

A whip's model is only its handle, with a point named Whip_a. AOTI hangs a lash on it that no file holds: its program (PC, class TItemWpnWhip at 4DE970) moves nine points behind the hand and draws a strip
between them. The beta has the point in all its whip models (in four of them turned round, see frame) and the strip drawing (823A1200, 823A1300, 823A0CC8), but not the class. Written after AOTI's, with its numbers (E:/psu-work/whips/WHIPS.md):
  4DF780  how long the lash is: nothing at rest, 8.75 a piece in a blow, 6.25 and 12.5 in an art, by the hit times of the move; how stiff, how damped, how heavy
  4E0370  the nine points: free ones are pulled by the one before, in the moment of a hit they snap towards the line of the hand; a piece is held between 0.9 and 1.3 of its length
  4E06C0  the strip: from each point to where it was a thirtieth of a second ago, less and less towards the tip, the colour by the weapon's element, faded out at the far edge
  4DF2D0  nothing under the floor the player stands on
It is only looks: what a whip hits, and how far, is the row of its type (itemWeaponParam_12MKWhip), as in AOTI.
Places: a weapon of the hand (TItemWpnKnock, table of functions 8201860C) has empty functions where AOTI's has the lash. Of these two are taken: every frame (+148) and the end (+0). It is drawn with all weapons (TItemManage, 82016C30: +14,
the see-through layer 10h) and once more in the glow layer 22h (+18, empty; added to its list by its beginning 821CD408, taken out by its end 821CD4A8).
States: SLOTS of them in the game's changing values, found by the weapon's address; a weapon that is not moved for AGE frames is not drawn; no room left: no lash for that one."""
import itertools, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch                # noqa: E402
SHEET = os.path.join(HERE, '..', 'sheets', 'whip_lash.json'); PE = os.path.join(os.path.expanduser('~'), 'psu-work', 'xex', 'psu_demo.pe')
SAVE, REST = 0x8263A57C, 0x8263A5CC      # r25 to r31 and the way back
SIZE, POINTS, POS = 0x120, 9, 0x38       # a state; its points of {place, speed} from +38h
KEY, LEN, STATE, COLOUR, AGED, G, K, DAMP, HAND, WAS, FLOOR = 0, 4, 8, 0xC, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x2C, 0x110
FLOATS = ['zero', 'one', 'minus', 'huge', 'eps', 'tenth', 'long', 'short', 'smear', 'show', 'gravity', 'k_rest', 'd_rest', 'k_blow', 'd_blow', 'k_art', 'd_art', 'l_blow', 'l_art', 'l_hit', 'l_end',
          'r4', 'r8', 'r10', 'r24', 'f3_5', 'f7', 'f15', 'k1', 'k2', 'k3', 'k4', 's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7', 't8']


def sheet(): return json.load(open(SHEET, encoding='utf-8'))


def values(d):
    v = {k: x['value'] for k, x in d['values'].items()}
    f = dict(zero=0, one=1, minus=-1, huge=1e7, eps=1e-5, tenth=.1, long=v['stretch'], short=v['shrink'], smear=1 / 30, show=.05, gravity=v['weight'], r4=4, r8=8, r10=10, r24=24, f3_5=3.5, f7=7, f15=15)
    f.update(zip(('k_rest', 'k_blow', 'k_art'), v['pull'])); f.update(zip(('d_rest', 'd_blow', 'd_art'), v['damping'])); f.update(zip(('l_blow', 'l_art', 'l_hit', 'l_end'), v['length']))
    f.update(zip(('k1', 'k2', 'k3', 'k4'), v['pull_by_rate'])); f.update(('s%d' % i, x) for i, x in enumerate(v['snap'])); f.update(('t%d' % i, x) for i, x in enumerate(v['width']))
    return [float(f[k]) for k in FLOATS], [int(c[1:], 16) << 8 | 0xFF for c in v['colours']], v


def pieces(d):
    data, states = int(d['data_address'], 16), int(d['state_address'], 16); fl, colours, v = values(d); slots = v['slots']
    F = {k: 4 * i for i, k in enumerate(FLOATS)}; COL = 4 * len(FLOATS); NAME = COL + 4 * len(colours); HOOK = states + SIZE * slots      # after the states: the number of the glow layer's entry + 1 (the game gives out 0 to 7FF, and -1 for none)
    ha = lambda x: x + 0x8000 >> 16 & 0xFFFF
    e59 = lambda a, t, x, y, c, o: a.e(59 << 26 | t << 21 | x << 16 | y << 11 | c << 6 | o << 1)
    sub, add, mul, div = (lambda a, t, x, y: a.fsubs(t, x, y)), (lambda a, t, x, y: a.fadds(t, x, y)), (lambda a, t, x, y: a.fmuls(t, x, y)), (lambda a, t, x, y: e59(a, t, x, y, 0, 18))
    sqrt = lambda a, t, x: e59(a, t, 0, x, 0, 22); madd = lambda a, t, x, c, y: a.fmadds(t, x, c, y); nmsub = lambda a, t, x, c, y: e59(a, t, x, y, c, 30)      # x*c+y; y-x*c
    stfs = lambda a, f, o, r: a.d(52, f, r, o)

    def frame(a, call, go):      # r3 the weapon, every frame: what the game does, then the lash. r31 the state, r30 the weapon, r29 the player, r28 the numbers
        a.lab('frame'); a.mflr(12); call(SAVE); a.stwu(1, -0x130, 1); a.mr(30, 3); call(0x821DF250)
        a.lbz(11, 0x35, 30); a.cmplwi(11, 12); a.bne('out'); a.lwz(11, 0x7C, 30); a.cmplwi(11, 0); a.beq('out')
        a.mr(3, 30); call(0x821C7C60); a.mr(29, 3); a.cmplwi(3, 0); a.beq('out'); a.addr(28, data)
        a.li(25, 0); a.addr(11, states); a.li(31, 0); a.li(10, slots); a.mtctr(10)
        a.lab('find'); a.lwz(9, KEY, 11); a.cmplw(9, 30); a.beq('found'); a.cmplwi(9, 0); a.bne('next'); a.mr(31, 11)
        a.lab('next'); a.addi(11, 11, SIZE); a.bc(16, 0, 'find'); a.li(25, 1); a.x(31, 11, 31, 444, 1); a.beq('out')
        a.lab('found'); a.mr(31, 11); a.lwz(3, 0x7C, 30); a.li(4, 0); a.addi(5, 1, 0x50); a.addi(6, 28, NAME); call(0x821CB1B0); a.clrlwi_(11, 3, 24); a.beq('out')
        a.lwz(3, 0x7C, 30); a.li(4, 0); a.addi(5, 1, 0x90); a.addi(6, 28, NAME + 8); call(0x821CB1B0); a.clrlwi_(11, 3, 24); a.beq('right')      # Whip_b lies ahead of Whip_a on the lash's line. In four of the beta's models (Vish Feara, Vish Diraga and
        a.lfs(4, F['zero'], 28); a.fmr(3, 4)                                                                     # Kubara's copies) Whip_a looks the other way, in AOTI's in none: then the line is turned
        for m in (0x50, 0x60, 0x70): a.lfs(0, m + 0x4C, 1); a.lfs(13, m + 12, 1); sub(a, 0, 0, 13); a.lfs(13, m + 8, 1); madd(a, 3, 0, 13, 3)
        a.fcmpu(3, 4); a.bge('right')
        for m in (0x58, 0x68, 0x78): a.lfs(0, m, 1); sub(a, 0, 4, 0); stfs(a, 0, m, 1)
        a.lab('right')
        a.lwz(11, 0x118, 29); a.stw(11, FLOOR, 31); a.li(11, 0); a.stw(11, AGED, 31)
        a.lbz(11, 0x44, 30); a.cmplwi(11, len(colours)); a.blt('colour'); a.li(11, 0); a.lab('colour'); a.rlwinm(11, 11, 2, 0, 29); a.add(11, 11, 28); a.lwz(11, COL, 11); a.stw(11, COLOUR, 31)
        a.cmplwi(25, 0); a.beq('old')      # a new one: everything in the hand
        a.stw(30, KEY, 31); a.li(11, 0); a.stw(11, LEN, 31); a.stw(11, STATE, 31)
        for m, o in ((0x5C, 0), (0x6C, 4), (0x7C, 8)): a.lwz(11, m, 1); a.stw(11, HAND + o, 31)
        a.addi(9, 31, POS); a.li(10, POINTS); a.mtctr(10); a.li(8, 0)
        a.lab('fresh')
        for o in (0, 4, 8): a.lwz(11, HAND + o, 31); a.stw(11, o, 9); a.stw(8, 12 + o, 9)
        a.addi(9, 9, 24); a.bc(16, 0, 'fresh')
        a.lab('old'); a.mr(3, 31); a.mr(4, 29); a.mr(5, 28); call('length')
        for m, o in ((0x5C, 0), (0x6C, 4), (0x7C, 8)): a.lwz(10, HAND + o, 31); a.lwz(11, m, 1); a.stw(10, WAS + o, 31); a.stw(11, HAND + o, 31)
        a.mr(3, 31); a.addi(4, 1, 0x50); a.mr(5, 28); call('points')
        a.lab('out'); a.addi(1, 1, 0x130); go(REST)

    def length(a, call, go):      # r3 the state, r4 the player, r5 the numbers: 4DF780
        a.lab('length'); a.mflr(12); call(SAVE); a.stwu(1, -0xA0, 1); a.mr(31, 3); a.mr(29, 4); a.mr(28, 5)
        a.lwz(11, 0x238, 29); a.andi_(11, 11, 2); a.li(27, 0); a.li(26, F['r10']); a.li(25, 1); a.lfs(0, F['zero'], 28); stfs(a, 0, 0x50, 1); a.bne('shrink')      # 50(1): where to; r26 how fast; r25 only shorter
        a.lbz(30, 0x214, 29); a.cmplwi(30, 2); a.beq('blow'); a.cmplwi(30, 3); a.beq('blow')
        a.lfs(1, F['gravity'], 28); a.lfs(2, F['k_rest'], 28); a.lfs(3, F['d_rest'], 28); a.b('set')
        a.lab('blow'); a.lwz(11, 0, 29); a.mr(3, 29); a.lwz(11, 0xC4, 11); a.mtctr(11); a.bctrl(); stfs(a, 1, 0x54, 1); a.mr(3, 29); call(0x822398D8)      # the frame of the move; its hit times
        a.lfs(4, F['zero'], 28); a.lfs(5, F['minus'], 28); a.lfs(6, F['huge'], 28); a.cmplwi(3, 0); a.beq('timed'); a.li(10, 4); a.mtctr(10)      # f5 the last, f6 the first
        a.lab('time'); a.lfs(0, 0x1C, 3); a.addi(3, 3, 8); a.fcmpu(0, 4); a.blt('late'); a.fcmpu(0, 5); a.ble('first'); a.fmr(5, 0)
        a.lab('first'); a.fcmpu(0, 6); a.bge('late'); a.fmr(6, 0); a.lab('late'); a.bc(16, 0, 'time')
        a.lab('timed'); a.lfs(7, 0x54, 1); a.cmplwi(30, 3); a.beq('art')      # f7 the frame
        a.lfs(1, F['zero'], 28); a.lfs(2, F['k_blow'], 28); a.lfs(3, F['d_blow'], 28); a.li(27, 3)
        a.lfs(0, F['f15'], 28); add(a, 0, 5, 0); a.fcmpu(7, 0); a.bgt('set'); a.li(27, 1); a.lfs(0, F['f3_5'], 28); add(a, 0, 5, 0); a.fcmpu(7, 0); a.bge('grow'); a.li(27, 2)
        a.lab('grow'); a.li(25, 0); a.li(26, F['r4']); a.lfs(8, F['l_blow'], 28); a.fcmpu(7, 6); a.bge('goal'); mul(a, 8, 8, 7); div(a, 8, 8, 6); a.b('goal')
        a.lab('art'); a.lfs(1, F['zero'], 28); a.lfs(2, F['k_art'], 28); a.lfs(3, F['d_art'], 28); a.li(27, 4); a.li(25, 0); a.li(26, F['r8']); a.lfs(8, F['l_art'], 28)
        a.lfs(0, F['r4'], 28); sub(a, 0, 5, 0); a.fcmpu(7, 0); a.ble('goal'); a.fcmpu(7, 5); a.bge('after'); a.li(27, 5); a.li(26, F['r4']); a.lfs(8, F['l_hit'], 28); a.b('goal')
        a.lab('after'); a.lfs(0, F['f7'], 28); add(a, 0, 5, 0); a.li(27, 6); a.fcmpu(7, 0); a.ble('goal')      # the last hit is over: weaker by the game's frame rate
        a.li(27, 4); a.li(25, 1); a.li(26, F['r24']); a.lfs(8, F['l_end'], 28); a.lis(11, 0x8271); a.lwz(11, 0x4404, 11); a.addi(10, 11, -1); a.cmplwi(10, 60); a.bge('goal'); a.li(10, 60); a.x(11, 10, 11, 491); a.cmpwi(11, 4); a.bgt('goal')
        a.rlwinm(11, 11, 2, 0, 29); a.add(11, 11, 28); a.lfs(0, F['k1'] - 4, 11); mul(a, 2, 2, 0)
        a.lab('goal'); stfs(a, 8, 0x50, 1)
        a.lab('set'); stfs(a, 1, G, 31); stfs(a, 2, K, 31); stfs(a, 3, DAMP, 31); a.stw(27, STATE, 31)
        a.lab('shrink'); a.lis(11, 0x8271); a.lfs(13, 0x4408, 11); a.add(11, 26, 28); a.lfs(12, 0, 11); a.lfs(8, 0x50, 1); a.lfs(9, LEN, 31); sub(a, 0, 8, 9); mul(a, 0, 0, 13); div(a, 0, 0, 12)      # (goal - length) x step / how fast
        a.cmplwi(25, 0); a.beq('move'); a.fcmpu(9, 8); a.ble('kept'); a.lab('move'); add(a, 9, 9, 0); a.cmplwi(25, 0); a.beq('store'); a.fcmpu(9, 8); a.bge('store'); a.fmr(9, 8)
        a.lab('store'); stfs(a, 9, LEN, 31); a.lab('kept'); a.addi(1, 1, 0xA0); go(REST)

    def points(a, call, go):      # r3 the state, r4 the hand's matrix, r5 the numbers: 4E0370 and 4E07A0. No calls: f0 to f13, and f25 to f31 put away
        a.lab('points')
        for i in range(25, 32): a.stfd(i, -8 * (32 - i), 1)
        a.lwz(12, STATE, 3); a.lis(11, 0x8271); a.lfs(31, 0x4408, 11); a.lfs(0, 0x4400, 11); a.lfs(30, F['one'], 5); div(a, 30, 30, 0); a.lfs(29, LEN, 3)      # f31 the step (1 at 60 a second), f30 a frame in seconds, f29 a piece's length
        a.lfs(0, K, 3); div(a, 28, 0, 31); a.lfs(0, DAMP, 3); div(a, 27, 0, 31); a.lfs(26, G, 3)
        for k in range(3): a.lfs(1 + k, HAND + 4 * k, 3); a.lfs(0, 8 + 16 * k, 4); mul(a, 4 + k, 0, 29)      # f1-3 the one before, f4-6 from it to where this one belongs
        a.addi(9, 3, POS); a.mr(8, 5); a.li(10, POINTS); a.mtctr(10)
        a.lab('point')
        for k in range(3): a.lfs(7 + k, 4 * k, 9)
        a.cmplwi(12, 2); a.beq('snap'); a.cmplwi(12, 5); a.beq('snap')
        for k in range(3):
            a.lfs(10 + k, 12 + 4 * k, 9); sub(a, 0, 1 + k, 7 + k); mul(a, 0, 0, 28)
            if k == 1: sub(a, 0, 0, 26)
            nmsub(a, 0, 10 + k, 27, 0); madd(a, 10 + k, 0, 30, 10 + k)
        a.cmplwi(12, 6); a.bne('free'); a.lfs(0, F['tenth'], 5); a.lfs(13, F['one'], 5); nmsub(a, 0, 31, 0, 13); mul(a, 10, 10, 0); mul(a, 12, 12, 0)
        a.lab('free')
        for k in range(3): madd(a, 7 + k, 10 + k, 30, 7 + k)
        a.b('hold')
        a.lab('snap'); a.lfs(0, F['one'], 5); sub(a, 0, 31, 0); a.lfs(13, F['s0'], 8); add(a, 0, 0, 13); div(a, 0, 0, 31)
        for k in range(3): add(a, 10 + k, 1 + k, 4 + k); sub(a, 10 + k, 10 + k, 7 + k); mul(a, 10 + k, 10 + k, 0); add(a, 7 + k, 7 + k, 10 + k); div(a, 10 + k, 10 + k, 30)
        a.lab('hold')
        for k in range(3): stfs(a, 10 + k, 12 + 4 * k, 9); sub(a, 4 + k, 7 + k, 1 + k)
        mul(a, 0, 4, 4); madd(a, 0, 5, 5, 0); madd(a, 0, 6, 6, 0); sqrt(a, 13, 0); a.lfs(0, F['eps'], 5); a.fcmpu(13, 0); a.bgt('far')
        a.lfs(4, F['zero'], 5); a.fmr(5, 4); a.fmr(6, 4); a.b('keep')
        a.lab('far'); div(a, 11, 29, 13)
        for k in range(3): mul(a, 4 + k, 4 + k, 11)
        a.lfs(0, F['long'], 5); mul(a, 12, 0, 29); a.fcmpu(13, 12); a.bgt('pull'); a.lfs(0, F['short'], 5); mul(a, 12, 0, 29); a.fcmpu(13, 12); a.bge('keep')
        a.lab('pull')
        for k in range(3): madd(a, 7 + k, 4 + k, 0, 1 + k)
        a.lab('keep')
        for k in range(3): stfs(a, 7 + k, 4 * k, 9); a.fmr(1 + k, 7 + k)
        a.addi(9, 9, 24); a.addi(8, 8, 4); a.bc(16, 0, 'point')
        for i in range(25, 32): a.lfd(i, -8 * (32 - i), 1)
        a.blr()

    def draw(a, call, go):      # r3 TItemManage: draws its weapons, then the lashes; glow: only the lashes
        a.lab('draw'); a.mflr(12); call(SAVE); a.stwu(1, -0x220, 1); call(0x821CD340); a.li(26, 1); a.b('all')
        a.lab('glow'); a.mflr(12); call(SAVE); a.stwu(1, -0x220, 1); a.li(26, 0)
        a.lab('all'); a.addr(31, states); a.addr(28, data); a.li(30, slots); a.li(29, 0); a.lis(25, 0x8291); a.addi(25, 25, 0x4A58)
        a.lab('slot'); a.lwz(11, KEY, 31); a.cmplwi(11, 0); a.beq('skip'); a.lwz(11, AGED, 31); a.add(11, 11, 26); a.stw(11, AGED, 31); a.cmplwi(11, v['age']); a.bgt('skip')
        a.lfs(0, LEN, 31); a.lfs(13, F['show'], 28); a.fcmpu(0, 13); a.ble('skip')
        a.cmplwi(29, 0); a.bne('begun'); a.li(29, 1); call(0x82184C78); a.mr(4, 3); a.addi(3, 1, 0x50); call(0x821847F0); a.addi(3, 1, 0x50); call(0x825B5C50); a.li(3, 1); call(0x825B5C08); call(0x821B0648)
        a.mr(3, 25); a.li(4, 2); a.li(5, 1); a.li(6, 1); a.li(7, 0); a.li(8, 0); call(0x823A1200)
        a.lab('begun'); a.addi(9, 1, 0xA0); a.lwz(8, COLOUR, 31); a.li(7, 0); a.lfs(11, FLOOR, 31); a.lfs(12, F['one'], 28); add(a, 12, 12, 11); a.lfs(10, F['smear'], 28)
        for o, at in ((0, HAND), (16, WAS)):
            for k in range(3): a.lfs(0, at + 4 * k, 31); stfs(a, 0, o + 4 * k, 9)
        a.addi(10, 31, POS); a.mr(11, 28); a.li(6, POINTS); a.mtctr(6); a.mr(6, 9)
        a.lab('strip'); a.addi(6, 6, 32); a.lfs(13, F['t0'], 11); mul(a, 13, 13, 10)
        for k in range(3): a.lfs(0, 4 * k, 10); a.lfs(9, 12 + 4 * k, 10); stfs(a, 0, 4 * k, 6); nmsub(a, 0, 9, 13, 0); stfs(a, 0, 16 + 4 * k, 6)
        a.addi(10, 10, 24); a.addi(11, 11, 4); a.bc(16, 0, 'strip'); a.li(6, POINTS + 1); a.mtctr(6); a.mr(6, 9)
        a.lab('floor'); a.stw(8, 12, 6); a.stw(7, 28, 6); a.lfs(0, 4, 6); a.fcmpu(0, 11); a.bge('above'); stfs(a, 11, 4, 6); a.lab('above'); a.lfs(0, 20, 6); a.fcmpu(0, 11); a.bge('above2'); stfs(a, 12, 20, 6)
        a.lab('above2'); a.addi(6, 6, 32); a.bc(16, 0, 'floor'); a.mr(3, 25); a.addi(4, 1, 0xA0); a.li(5, 2 * POINTS + 2); call(0x823A1300)
        a.lab('skip'); a.addi(31, 31, SIZE); a.d(13, 30, 30, -1); a.bne('slot'); a.cmplwi(29, 0); a.beq('drawn'); a.mr(3, 25); a.li(4, 0); call(0x823A0CC8)
        a.lab('drawn'); a.addi(1, 1, 0x220); go(REST)

    def end(a, call, go):      # r3 a weapon that goes: its state is free
        a.lab('end'); a.addr(11, states); a.li(10, slots); a.mtctr(10); a.li(9, 0)
        a.lab('look'); a.lwz(8, KEY, 11); a.cmplw(8, 3); a.bne('else'); a.stw(9, KEY, 11); a.lab('else'); a.addi(11, 11, SIZE); a.bc(16, 0, 'look'); go(0x821E2E10)

    def begin(a, call, go):      # the list of what is drawn: as asked, and TItemManage a second time in the glow layer
        a.lab('begin'); a.mflr(12); call(SAVE); a.stwu(1, -0x80, 1); a.mr(31, 3); call(0x82269D00); a.mr(30, 3); a.li(6, 0); a.li(5, 0x22); a.lis(4, 0x8227); a.addi(4, 4, -0x5D58); a.mr(3, 31); call(0x82269D00)
        a.addi(3, 3, 1); a.lis(11, ha(HOOK)); a.stw(3, HOOK & 0xFFFF, 11); a.mr(3, 30); a.addi(1, 1, 0x80); go(REST)

    def leave(a, call, go):      # and out of it again
        a.lab('leave'); a.mflr(12); call(SAVE); a.stwu(1, -0x80, 1); call(0x82269D88); a.lis(31, ha(HOOK)); a.lwz(3, HOOK & 0xFFFF, 31); a.cmplwi(3, 0); a.beq('gone'); a.addi(3, 3, -1); call(0x82269D88)
        a.lab('gone'); a.li(11, 0); a.stw(11, HOOK & 0xFFFF, 31); a.addi(1, 1, 0x80); go(REST)
    return [frame, length, points, draw, end] + ([begin, leave] if v['glow'] else [])


def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def code(d):
    """(each place's bytes, labels)"""
    B = pieces(d); places = [(int(p['address'], 16), p['size']) for p in d['places']]; lab = {}
    def write(f, at):
        a = mag_patch.Asm(at, lab); to = lambda t: t if isinstance(t, int) else lab.get(t, at)
        f(a, lambda t: a.e(branch(a.at(), to(t), 1)), lambda t: a.e(branch(a.at(), to(t)))); return a
    size = {f.__name__: 4 * len(write(f, places[0][0]).w) for f in B}; names = sorted(size, key=lambda n: -size[n]); put, left = {}, [r for _, r in places]
    how = next((h for h in itertools.product(range(len(places)), repeat=len(names)) if all(sum(size[n] for n, k in zip(names, h) if k == i) <= r for i, (_, r) in enumerate(places))), None)
    if how is None: raise SystemExit('whip_patch: no room: %s in %s' % (size, places))
    for n, k in zip(names, how): put[n] = (k, sum(places[k]) - left[k]); left[k] -= size[n]
    for _ in range(3): done = {f.__name__: write(f, put[f.__name__][1]) for f in B}
    out = [bytearray() for _ in places]
    for n in sorted(put, key=lambda n: put[n][1]): out[put[n][0]] += b''.join(struct.pack('>I', w) for w in done[n].w)
    return [bytes(b) for b in out], lab, size, put


def rows(d):
    if not d['on']: return []
    fl, colours, v = values(d); parts, lab, _, put = code(d); out = []
    def row(id, at, b, why): out.append({'id': 'whip-' + id, 'type': 'bytes', 'address': '0x%08X' % at, 'value': b.hex().upper(), 'max_len': len(b), 'purpose': why, 'source': 'tools/whip_patch.py; AOTI PC 4DE970-4E0970'})
    row('data', int(d['data_address'], 16), struct.pack('>%df' % len(fl), *fl) + struct.pack('>%dI' % len(colours), *colours) + b'Whip_a\0\0Whip_b\0\0', "the lash's numbers and colours, AOTI's")
    for k, (p, b) in enumerate(zip(d['places'], parts)):
        if b: row('code-%d' % (k + 1), int(p['address'], 16), b, "the whips' lash: " + ', '.join(n for n in sorted(put, key=lambda n: put[n][1]) if put[n][0] == k))
    w = lambda x: struct.pack('>I', x)
    row('hook-frame', 0x82018754, w(lab['frame']), 'a weapon of the hand, every frame'); row('hook-end', 0x8201860C, w(lab['end']), 'a weapon of the hand goes'); row('hook-draw', 0x82016C44, w(lab['draw']), 'all weapons, see-through layer')
    if v['glow']:
        row('hook-glow', 0x82016C48, w(lab['glow']), 'all weapons, glow layer (empty in the beta)'); row('hook-begin', 0x821CD408, w(branch(0x821CD408, lab['begin'], 1)), 'the weapons come into the glow layer'); row('hook-leave', 0x821CD4A8, w(branch(0x821CD4A8, lab['leave'], 1)), 'and leave it')
    if os.path.exists(PE):
        pe = open(PE, 'rb').read()
        for r in out: at = int(r['address'], 16) - 0x82000000; r['original'] = (pe[at:at + r['max_len']] if at + r['max_len'] <= len(pe) else bytes(r['max_len'])).hex().upper()
    return out


if __name__ == '__main__':
    d = sheet(); parts, lab, size, put = code(d); print(size, sum(size.values()), 'of', [(p['address'], p['size'], len(b)) for p, b in zip(d['places'], parts)])
