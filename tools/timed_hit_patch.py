"""The game patch 'timed-hits' (added 2026-12-29; sheets/timed_hits.json on 1): AOTI's timed hits in the beta. AOTI's own: PC program 00539200 (the attack buttons),
0053B560 (the window), 0053B440 (sign and sound as the blow starts), 0053B5F0 (out of a block), 0053BE20 (the mark on the blow). The beta's: 822410A0 (the same button
handler without the window), 82244920 (which presses are allowed), 82233B28 (what the game says of a blow; it goes into C2S 0E00).
As in AOTI only the attack buttons outside the aiming view count, and only the player's own blows: partners and other players never get here.
  PRESS   instead of two bl 8223F280, a button that was accepted: the moment fits -> armed
  START   instead of bl 82246A30, the blow starts: armed and not spoiled -> timed, AOTI's sign on bone 2 and its sound; and the six in a row
  EARLY   instead of bl 82240740 and bl 822448E8, a button was pressed: not allowed yet -> too early, this blow is spoiled
  BLOCK   82244BB4: from after frame 5 to frame 12 of a block the attack buttons are allowed; and outside a blow and a block everything is forgotten
  FLAG    82233B4C: the mark 200000 on a timed blow's words, while the blow lasts
The sign: effect list entry 80 (ef_th_hikaridama, which nothing in the game plays) gets AOTI's name; without the new file in su_ParticleCommonSu.nbl the call answers -1
and neither sign nor sound comes. Files: tools/timed_hit_files.py. Checked by tools/timed_hit_test.py in tools/ppc_emu.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roll_stamina import A
CODE, END, STATE = 0x8270EBC0, 0x8270EDA0, 0x82974E90
FLAG_AT, FLAG_END, NAME_AT, NAME_END = 0x8270B600, 0x8270B650, 0x8270FF60, 0x8270FF80      # two small ends of older parts
TIMED, EARLY, ARMED, ROW = (STATE + 4 * i & 0xFFFF for i in range(4))      # the player whose blow is timed, or 0; a press too early; one in the window; the last blows, a bit each
HIGH = STATE >> 16
NAME = b'eff_com_critical.dat\0\0\0\0'; ENTRY = 0x8274CAC0 + 80 * 4
TWO, MINUS_SIX, FIVE, TWELVE = 0x8200F078, 0x8200F094, 0x82008210, 0x8200F088      # the game's own constants; all within reach of 82010000
SOUND, MARK, KIND = 0x40FB0064, 0x200000, 0x214
BLOCK_OF, FRAME_OF, SAY, GO, EFFECT, PLAY, MAY, MAY_ART = 0x822398D8, 0x82247A00, 0x8223F280, 0x82246A30, 0x82237FA0, 0x825EA1E0, 0x82240740, 0x822448E8
HOOKS = [(0x82241190, 'PRESS', 1, 0x4BFFE0F1), (0x822411D0, 'PRESS', 1, 0x4BFFE0B1), (0x8224126C, 'START', 1, 0x480057C5), (0x8224117C, 'EARLY', 1, 0x4BFFF5C5), (0x822411BC, 'EARLY_ART', 1, 0x4800372D),
         (0x82244BB4, 'BLOCK', 0, 0x81610054), (0x82233B4C, 'FLAG', 1, 0x817F0330)]      # where, what, with return, the game's word


def jump(a, to, link=0): a.raw(0x48000000 | (to - a.at()) & 0x03FFFFFC | link)
def back(a, size): a.addi(1, 1, size); a.lwz(12, -8, 1); a.mtlr(12)
def frame(a, size): a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -size, 1)
def bgt6(a, n): a.bc(12, 25, n)


def code():
    """({name: address}, the large part's words, FLAG's words)"""
    at = {}; a = A(CODE)
    at['PRESS'] = a.at(); frame(a, 0x60); a.stw(4, 0x50, 1)      # r3 and r31 the player, r4 the button's kind
    a.lis(11, HIGH); a.lwz(10, ROW, 11); a.clrlwi(10, 10, 26); a.cmplwi6(10, 0x3F); a.beq6('no')
    a.lbz(11, KIND, 31); a.cmplwi6(11, 4); a.beq6('arm')
    a.bl(BLOCK_OF); a.lwz(11, 0xC, 3); a.d(11, 6 << 2, 11, 0); a.ble6('no')      # the mark: -1 has no window
    a.stw(11, 0x54, 1); a.mr(3, 31); a.bl(FRAME_OF); a.lfs(0, 0x54, 1); a.fsubs(0, 1, 0)
    a.lis(11, 0x8201); a.lfs(13, TWO & 0xFFFF, 11); a.fcmpu6(0, 13); bgt6(a, 'no'); a.lfs(13, MINUS_SIX & 0xFFFF, 11); a.fcmpu6(0, 13); a.ble6('no')
    a.lab('arm'); a.li(10, 1); a.b('put')
    a.lab('no'); a.li(10, 0)
    a.lab('put'); a.lis(11, HIGH); a.stw(10, ARMED, 11); a.lwz(4, 0x50, 1); a.mr(3, 31); back(a, 0x60); jump(a, SAY)
    at['START'] = a.at(); frame(a, 0x60)      # r3 and r31 the player, r30 the kind, r29 the direction
    a.lis(10, HIGH); a.lwz(9, ARMED, 10); a.lwz(8, EARLY, 10); a.lwz(7, ROW, 10); a.li(11, 0); a.stw(11, EARLY, 10); a.stw(11, TIMED, 10)
    a.add(7, 7, 7); a.stw(7, ROW, 10); a.cmplwi6(8, 0); a.bne6('go'); a.cmplwi6(9, 0); a.beq6('go')
    a.ori(7, 7, 1); a.stw(7, ROW, 10); a.stw(31, TIMED, 10)
    a.li(5, 2); a.lis(4, NAME_AT + 0x8000 >> 16); a.addi(4, 4, NAME_AT & 0xFFFF); a.bl(EFFECT)
    a.d(11, 6 << 2, 3, -1); a.beq6('go')      # no sign (the file is missing): no sound either, it would hold one of the 32 places for sounds
    a.li(5, 1); a.li(4, 0x7F); a.lis(3, SOUND >> 16); a.ori(3, 3, SOUND & 0xFFFF); a.bl(PLAY)
    a.lab('go'); a.mr(5, 29); a.mr(4, 30); a.mr(3, 31); back(a, 0x60); jump(a, GO)
    at['EARLY_ART'] = a.at(); a.lwz(11, 0x630, 31); a.rlwinm(11, 11, 0, 28, 28); a.cmplwi6(11, 0); a.beq6('spoil'); jump(a, MAY_ART)      # r3, r31 the player, r4 3
    at['EARLY'] = a.at(); a.lwz(11, 0x630, 31); a.rlwinm(11, 11, 0, 29, 29); a.cmplwi6(11, 0); a.beq6('spoil'); jump(a, MAY)
    a.lab('spoil'); a.lis(11, HIGH); a.stw(31, EARLY, 11); a.li(3, 0); a.blr()
    at['BLOCK'] = a.at(); a.lbz(10, KIND, 31); a.lis(11, HIGH); a.addi(10, 10, -2); a.cmplwi6(10, 1); a.ble6('home')      # r31 the player, r26 what is allowed; a blow
    a.cmplwi6(10, 2); a.beq6('ward'); a.li(10, 0); a.stw(10, TIMED, 11); a.stw(10, EARLY, 11); a.b('home')
    a.lab('ward'); a.lwz(10, EARLY, 11); a.cmplwi6(10, 0); a.bne6('home')
    a.mr(3, 31); a.bl(FRAME_OF); a.lis(11, 0x8201); a.lfs(13, FIVE & 0xFFFF, 11); a.fcmpu6(1, 13); a.ble6('home'); a.lfs(13, TWELVE & 0xFFFF, 11); a.fcmpu6(1, 13); bgt6(a, 'home'); a.ori(26, 26, 0xC)
    a.lab('home'); a.lwz(11, 0x54, 1); jump(a, 0x82244BB8)
    w = a.done(); b = A(FLAG_AT)
    at['FLAG'] = b.at(); b.lwz(11, 0x330, 31); b.lis(10, HIGH); b.lwz(10, TIMED, 10); b.cmpld6(10, 31); b.raw(0x4C9A0020)      # bnelr cr6
    b.lbz(10, KIND, 31); b.addi(10, 10, -2); b.cmplwi6(10, 1); b.raw(0x4D990020); b.raw(0x656B0000 | MARK >> 16); b.blr()      # bgtlr cr6; oris r11, r11
    v = b.done()
    if CODE + 4 * len(w) > END or FLAG_AT + 4 * len(v) > FLAG_END or NAME_AT + len(NAME) > NAME_END: raise SystemExit('timed_hit_patch: too long (%d of %d)' % (4 * len(w), END - CODE))
    return at, w, v


def rows(sheet):
    if not sheet['on']: return []
    import struct
    at, w, v = code(); say = 'AOTI\'s timed hits (timed_hits.json): '; out = []; big = lambda ws: b''.join(struct.pack('>I', x) for x in ws).hex().upper()
    for i, where, value, what in (('timed-hits-code', CODE, big(w), 'the window, the sign and sound, a press too early, out of a block'), ('timed-hits-flag', FLAG_AT, big(v), 'the mark on a timed blow'), ('timed-hits-name', NAME_AT, NAME.hex().upper(), 'the name of AOTI\'s sign')):
        out.append({'id': i, 'type': 'bytes', 'address': '0x%08X' % where, 'value': value, 'max_len': len(value) // 2, 'purpose': say + what, 'source': 'tools/timed_hit_patch.py; free code room', 'original': '00' * (len(value) // 2)})
    for n, (where, to, link, was) in enumerate(HOOKS):
        out.append({'id': 'timed-hits-hook-%d' % (n + 1), 'type': 'be32', 'max_len': 4, 'address': '0x%08X' % where, 'value': '0x%08X' % (0x48000000 | (at[to] - where) & 0x03FFFFFC | link), 'original': '%08X' % was, 'purpose': say + 'goes through ' + to, 'source': 'tools/timed_hit_patch.py'})
    out.append({'id': 'timed-hits-entry', 'type': 'be32', 'max_len': 4, 'address': '0x%08X' % ENTRY, 'value': '0x%08X' % NAME_AT, 'original': '8204A45C', 'purpose': say + 'effect 80, which nothing plays, is AOTI\'s sign', 'source': 'tools/timed_hit_patch.py'})
    return out
