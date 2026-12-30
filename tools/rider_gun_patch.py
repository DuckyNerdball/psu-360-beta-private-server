"""The rider's gun, in the game (added 2026-12-28; sheets/rider_gun.json). usage: python -X utf8 tools/rider_gun_patch.py patch      the rows rider-gun-* of sheets/game_patch.json (none with on: 0), then tools/gen.py

What Sega has: X while riding asks the vehicle for its own weapon (82240264 -> 82233D90); the airboard has none. And before the game asks to get on, it puts both hands' weapons away (8223FF38 -> 822443D0, item action 2); after getting off the palette takes them out again
(8223F570 -> 82288648 -> 82244700, item action 1, only for what is not in the hand already, and only standing or walking: 82243D00). On foot a handgun is fired on the move by a message of its own, 010F kind 1 (82241010 -> 82245DF0), which every game answers with 8223E4D8. A
machinegun fires for as long as the player's mark 20h is set (+634 for one's own, told by 0104, +234 for everybody's): 8223A870 starts and ends its stream (TItemBulletMachine), and that shoots where the player looks. Neither is a change of state, so a rider can do both. The patch:
  mount   8223FF38: with one of the sheet's guns in the hand in use, on an airboard, only the other hand's weapon goes away
  board   8223086C, everybody's game: the riding moves are loaded beside that gun's own (8224E278 throws those out; nobody would load them again afterwards, for the gun is never taken out anew)
  frame   82240254, every frame of one's own ride: the target marks are on (mounting turns them off, 8224D138); a machinegun with X held (the pad's +1C) sets mark 20h, as 82241A40 does on foot, and sends the shot's message at its bullet's pace, for the aim and for the server
  fire    82240264, X: the vehicle's own weapon first, as ever; else, if the gun may (8223F280 -> 821E3B98, PP among it) and its pause is over (+71C, the game's own counter of the kind), a handgun's shot; +38 and +3C of the message, unused with kind 1, carry the aim
  aim     Sega's own picker (82249710): the nearest in the gun's own range and angle, else the nearest creature of the player's list (150 units, 60 degrees to each side, 822495C8); nobody: straight ahead
  shoot   82236C98, everybody's game: for a rider the handgun's heading (+124) and pitch (+224) are the aim's while the bullet is made (821C9198 takes them); the machinegun's aim is kept by seat; the aiming move nearest to it (MotTbl_40, five rows a gun: tools/rider_gun_moves.py) in
          place of the riding one's chest, head and left arm
  aimed   821E7070, 821E7368: a rider's stream takes that aim for the heading
  hud     82283FFC, 8228551C: the corner shows attack and accelerate, as for the tank, while such a gun is in hand
A mag that shoots by itself (R-Mag) carries the machinegun's number or one of its own, but it is another kind of object (tools/mag_patch.py, table of functions 8270AC00): only the left hand's guns (8201879C) count here."""
import json, os, random, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, pc_items as P, unused_weapons as U      # noqa: E401, E402
PLACES = ((0x82708BB0, 0x210), (0x8270BF54, 0xAC), (0x8270EDA0, 0x60), (0x82707794, 0x6C), (0x8270BC74, 0x4C), (0x8270AD90, 0x50), (0x8270B7A8, 0x58), (0x8270F0C4, 0x3C), (0x8270EFC4, 0x3C), (0x827003C8, 0x38), (0x8270BA54, 0x2C), (0x8270B5A4, 0xAC))      # ends of other parts' room (tools/patch_memory.py)
SRC = "coordinator 2026-12-29: 'leave it out, so it is really in the hand'; tools/rider_gun_patch.py; psu_demo.pe"; AIMS, GUNS, SEATS = 0x8297B900, 0x8201879C, 64      # one word a seat: where its machinegun points
HOOKS = (('mount', 0x8223FF38, 0x822443D0), ('board', 0x8223086C, 0x8224E278), ('frame', 0x82240254, 0x8224EC48), ('fire', 0x82240264, 0x82233D90), ('shoot', 0x82236C98, 0x8223E4D8), ('aimed', 0x821E7070, None), ('aimed2', 0x821E7368, None), ('hud', 0x82283FFC, None), ('hud2', 0x8228551C, None))
def sheet(): return json.load(open(os.path.join(P.SHEETS, 'rider_gun.json'), encoding='utf-8'))
def branch_to(at, d): w = int.from_bytes(d, 'big') & 0x3FFFFFC; return at + (w - 0x4000000 if w & 0x2000000 else w)
def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link
SAVE26, REST26, SAVE28, REST28 = 0x8263A580, 0x8263A5D0, 0x8263A588, 0x8263A5D8




def blocks(v, guns):
    """[(name, writer)]: pieces that may stand anywhere; from one to another only by b and bl"""
    shot, stream = [next(g for g in guns if g['stream'] == k) for k in (0, 1)]
    def seat(a, at): a.lwz(11, 0x30, at); a.rlwinm(11, 11, 2, 24, 29); a.lis(10, AIMS + 0x8000 >> 16 & 0xFFFF); a.add(10, 10, 11); a.stw(29, AIMS & 0xFFFF, 10)      # r29 kept for the seat at +30: the player's own number, the message's sender
    def fire(a, call, go, yes):      # r3 the player: X was pressed
        a.lab('fire'); a.mflr(12); call(SAVE26); a.stwu(1, -0xE0, 1); a.mr(31, 3); call(0x82233D90); yes(3); a.bne('out'); a.mr(3, 31); call('armed'); a.cmplwi(3, 0); a.beq('out'); a.mr(28, 4)
        a.li(4, 2); a.mr(3, 31); call(0x8223F280); yes(3); a.bne('out'); a.cmplwi(28, stream['type']); a.beq('out'); a.lwz(11, 0x71C, 31); a.li(26, shot['frames']); a.cmpwi(11, 0); a.bne('out'); a.b('aim')
        # held(r3 the player, r4 the gun): a machinegun's button is down
        a.lab('held'); a.mflr(12); call(SAVE26); a.stwu(1, -0xE0, 1); a.mr(31, 3); a.mr(27, 4); a.li(4, 2); a.li(5, 1); a.vcall(27, 0x84); yes(3); a.beq('out'); a.li(4, 0x20); a.li(5, 1); a.mr(3, 31); call(0x82243B10)
        a.addi(4, 1, 0x50); a.li(5, 0); a.vcall(27, 0x8C); a.lbz(26, 0xC, 3)
        # r31 the player, r26 the pause in thirtieths: r29 yaw, r30 pitch
        a.lab('aim'); a.lwz(29, 0x124, 31); a.li(30, 0); a.lwz(28, 0x264, 31); a.cmplwi(28, 0); a.beq('send'); a.li(5, 1); a.lis(11, 0x8200); a.lfs(1, 0xC3C, 11); a.fmr(2, 1); a.addi(4, 1, 0x50); a.mr(3, 28); call(0x82249710)      # hand 1, these guns' own; 150.0, as far as the player's list goes (822495C8); the marks ask with 80
        a.addi(10, 1, 0x50); yes(3); a.beq('send')      # then from the gun (14 over the rider's place: 82022710 is 14.0) to its middle: across, up, ahead
        for k, (off, at) in enumerate(((0x20, 0x114), (0x24, 0x118), (0x28, 0x11C))): a.lfs(0, off, 10); a.lfs(13, at, 31); a.fsubs(0, 0, 13); a.d(52, 0, 1, 0x90 + 4 * k)
        a.lis(11, 0x8202); a.lfs(13, 0x2710, 11); a.lfs(0, 0x94, 1); a.fsubs(0, 0, 13); a.d(52, 0, 1, 0x94); a.lfs(1, 0x90, 1); a.lfs(2, 0x98, 1); call(0x8263A788); call('turns'); a.mr(29, 3)
        a.lfs(0, 0x90, 1); a.lfs(13, 0x98, 1); a.fmuls(0, 0, 0); a.fmadds(1, 13, 13, 0); call(0x825B6608); a.fmr(2, 1); a.lfs(1, 0x94, 1); call(0x8263A788); call('turns'); a.neg(30, 3)
        a.lab('send'); seat(a, 31); a.lwz(11, 0x71C, 31); a.cmpwi(11, 0); a.bne('out'); a.lis(11, 0x8271); a.lwz(11, 0x4404, 11); a.mullw(11, 11, 26); a.li(10, 30); a.x(11, 11, 10, 491); a.stw(11, 0x71C, 31); a.mr(6, 30); a.mr(5, 29); a.li(4, 1); a.mr(3, 31); call(0x82245DF0)
        a.lab('out'); a.addi(1, 1, 0xE0); go(REST26)
    def turns(a, call, go, yes): a.lab('turns'); a.lis(11, 0x8200); a.lfs(0, 0xE60, 11); a.fmuls(1, 1, 0); a.fctiwz(1, 1); a.stfd(1, -0x10, 1); a.lwz(3, -0xC, 1); a.blr()      # radians -> 65536ths of a turn
    def armed(a, call, go, yes):      # r3 a player: r3 one of these guns in the hand in use, on an airboard, r4 its type; else r3 0
        a.lab('armed'); a.mflr(12); call(SAVE28); a.stwu(1, -0x80, 1); a.mr(31, 3); a.lwz(3, 0x394, 31); call(0x82224B50); a.cmplwi(3, 0); a.beq('done'); a.lwz(11, 0x1F0, 3); a.cmplwi(11, v['vehicle']); a.bne('other'); a.b('worn')
        a.lab('gun'); a.mflr(12); call(SAVE28); a.stwu(1, -0x80, 1); a.mr(31, 3)      # the same, whatever they ride
        a.lab('worn'); a.mr(3, 31); call(0x82233748); a.mr(4, 3); a.addi(3, 31, 0x2D8); call(0x8224B160); a.mr(30, 3); a.cmplwi(3, 0); a.beq('done'); a.lhz(10, 2, 3); a.cmplwi(10, GUNS & 0xFFFF); a.bne('other')      # its table of functions, the lower half: a mag's is another
        call(0x821C7BD0); a.lbz(4, 1, 3); a.mr(3, 30)
        for g in guns: a.cmplwi(4, g['type']); a.beq('done')
        a.lab('other'); a.li(3, 0); a.lab('done'); a.addi(1, 1, 0x80); go(REST28)
    def frame(a, call, go, yes):      # r3 the pad, r31 the player: then what stood there
        a.lab('frame'); a.mflr(12); call(SAVE28); a.stwu(1, -0x80, 1); a.mr(30, 3); a.mr(3, 31); call('armed'); a.cmplwi(3, 0); a.beq('plain'); a.lwz(11, 0x26C, 31); a.cmplwi(11, 0); a.beq('button'); a.li(10, 1); a.stb(10, 9, 11)
        a.lab('button'); a.cmplwi(4, stream['type']); a.bne('plain'); a.lbz(11, 0x1C, 30); a.mr(4, 3); a.cmplwi(11, 0); a.beq('plain'); a.mr(3, 31); call('held')
        a.lab('plain'); a.mr(3, 30); call(0x8224EC48); go('done')
    def mount(a, call, go, yes):      # r3 the player, about to get on what stands at +6A8 (82243320 has just put it there: 8223FE90 asks for its kind first)
        a.lab('mount'); a.mflr(12); call(SAVE28); a.stwu(1, -0x80, 1); a.mr(31, 3); a.lwz(11, 0x6A8, 3); a.lwz(11, 0x1F0, 11); a.cmplwi(11, v['vehicle']); a.bne('both'); call('gun'); a.cmplwi(3, 0); a.beq('both'); go('mount2')
        a.lab('both'); a.mr(3, 31); call(0x822443D0); go('done')
    def mount2(a, call, go, yes):      # as 822443D0, but only the right hand (0)
        a.lab('mount2'); call(0x82238BC0); yes(3); a.beq('kept'); a.li(11, 0); a.stb(11, 0x610, 31); a.stb(11, 0x618, 31); a.mr(3, 31); call(0x8222D1F0); a.cmplwi(3, 0); a.beq('kept'); a.li(5, 0); a.addi(4, 1, 0x50); call(0x8224B548); yes(3); a.beq('kept'); a.lwz(4, 0x50, 1); a.li(5, 0); a.mr(3, 31); call(0x822463F0)
        a.lab('kept'); go('done')
    def board(a, call, go, yes):      # r3 the player's move sets, r4 the riding set: as 8224E278, but a gun that stays keeps its own set
        a.lab('board'); a.mflr(12); call(SAVE28); a.stwu(1, -0x80, 1); a.mr(31, 3); a.mr(30, 4); a.addi(3, 3, -0x1F0); call('armed'); a.cmplwi(3, 0); a.bne('stays'); a.mr(4, 30); a.mr(3, 31); call(0x8224E278); go('done')
        a.lab('stays'); a.addi(3, 31, 0x10); call(0x8224E160); a.addi(3, 31, 0x10); a.mr(4, 30); call(0x8224E0E0); go('done')      # 8224E160 does nothing without a set there
    def hud(a, call, go, yes):      # r3 the vehicle; r31 in the second place: r11 its kind, the tank's for the corner while a gun is in hand
        a.lab('hud2'); a.mr(3, 31); a.lab('hud'); a.lwz(11, 0x1F0, 3); a.cmplwi(11, v['vehicle']); a.e(0x4C820020); a.mflr(12); a.stw(12, -8, 1); a.stwu(1, -0x60, 1); a.lis(3, 0x8290); a.lwz(3, -0x6C40, 3); call('armed'); a.li(11, v['vehicle']); a.cmplwi(3, 0); a.beq('own'); a.li(11, 2)
        a.lab('own'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.mtlr(12); a.blr()
    def shoot(a, call, go, yes):      # r3 the player, r31 the message: a rider's shot as everybody's game shows it; anybody else's as ever
        a.lab('shoot'); a.lbz(11, 0x214, 3); a.cmplwi(11, 0xF); a.beq('rider'); go(0x8223E4D8); a.lab('rider'); go('rides')
    def rides(a, call, go, yes):
        a.lab('rides'); a.mflr(12); call(SAVE26); a.stwu(1, -0x80, 1); a.mr(30, 3); a.lwz(29, 0x38, 31); seat(a, 31); call('armed'); a.mr(27, 3); a.mr(26, 4); go('shoot2')
    def shoot2(a, call, go, yes):
        a.lab('shoot2'); a.cmplwi(27, 0); a.beq('over2'); a.lwz(28, 0x124, 30); a.cmplwi(26, stream['type']); a.beq('move'); a.lhz(11, 0x224, 30); a.stw(11, 0x50, 1); a.lwz(11, 0x3C, 31); a.d(44, 11, 30, 0x224); a.stw(29, 0x124, 30); a.li(5, 1); a.li(6, 0); a.li(4, 2); a.vcall(27, 0x130); a.stw(28, 0x124, 30); a.lwz(11, 0x50, 1); a.d(44, 11, 30, 0x224)
        a.lab('move'); go('move2'); a.lab('over2'); go('over')
    def move2(a, call, go, yes):      # which of the five: 30 degrees (0x1555) each, the middle one ahead
        a.lab('move2'); a.subf(11, 28, 29); a.extsh(11, 11); a.addi(11, 11, 0x3555); a.li(10, 0x1555); a.x(4, 11, 10, 491); a.cmpwi(4, 0); a.bge('low'); a.li(4, 0)
        a.lab('low'); a.cmpwi(4, 4); a.ble('high'); a.li(4, 4)
        a.lab('high'); go('move3')
    def move3(a, call, go, yes):
        a.lab('move3'); a.addi(4, 4, shot['first_aim_row']); a.cmplwi(26, stream['type']); a.bne('row'); a.addi(4, 4, stream['first_aim_row'] - shot['first_aim_row']); a.lab('row'); a.li(3, 0x2A); call(0x8230EB90); go('lay')
    def lay(a, call, go, yes):      # as 82248348 -> 8225A788, but the move stands in place of the riding one's arm (way 0 of 825BAF18) instead of being added to it (2): the steering moves hold the arm three ways
        a.lab('lay'); a.lwz(31, 0x168, 30); a.mr(30, 3); a.cmplwi(31, 0); a.beq('over')
        for part, off in ((4, 0x80), (0x1C, 0xA4), (0x20, 0xA4)): a.lwz(3, part, 31); a.li(5, off); call('one')
        a.lab('over'); a.addi(1, 1, 0x80); go(REST26)
    def one(a, call, go, yes): a.lab('one'); a.cmplwi(3, 0); a.e(0x4D820020); a.add(3, 3, 5); a.mr(4, 30); a.li(5, 0); a.li(6, 0); go(0x821F9F80)
    def aimed(a, call, go, yes):      # r11 the stream's owner: r11 where it points, as lwa r11, 124(r11); only r9 and r12 besides
        a.lab('aimed'); a.lbz(9, 0x214, 11); a.cmplwi(9, 0xF); a.bne('walks'); a.lwz(9, 0x30, 11); a.rlwinm(9, 9, 2, 24, 29); a.lis(12, AIMS + 0x8000 >> 16 & 0xFFFF); a.add(9, 9, 12); a.e(58 << 26 | 11 << 21 | 9 << 16 | AIMS & 0xFFFC | 2); a.blr()
        a.lab('walks'); a.e(0xE96B0126); a.blr()
    return [(f.__name__, f) for f in (fire, turns, armed, frame, mount, mount2, board, hud, shoot, rides, shoot2, move2, move3, lay, one, aimed)]


def code():
    """(each place's bytes, labels, values): the pieces laid into the places, the longest first, each into the fullest place that still has room, else in another order that fits"""
    d = sheet(); v = {k: x['value'] for k, x in d['values'].items()}; B = blocks(v, d['weapons']); lab = {}
    def write(f, at):
        a = mag_patch.Asm(at, lab); to = lambda t: (t if isinstance(t, int) else lab.get(t, at)); f(a, lambda t: a.e(branch(a.at(), to(t), 1)), lambda t: a.e(branch(a.at(), to(t))), lambda r: a.clrlwi_(11, r, 24)); return a
    size = {n: 4 * len(write(f, PLACES[0][0]).w) for n, f in B}; luck = random.Random(1)
    def lay_out(order):
        put, left = {}, [room for _, room in PLACES]
        for n in order:
            k = min((i for i, x in enumerate(left) if x >= size[n]), key=lambda i: left[i], default=None)
            if k is None: return None
            put[n] = (k, PLACES[k][0] + PLACES[k][1] - left[k]); left[k] -= size[n]
        return put
    order = sorted(size, key=lambda n: -size[n]); put = lay_out(order); tries = 0
    while put is None:      # the same tries every time
        tries += 1; put = lay_out(sorted(size, key=lambda n: -size[n] * luck.uniform(.6, 1.4)))
        if tries > 200000: raise SystemExit('no room: %d bytes in %d; %s' % (sum(size.values()), sum(r for _, r in PLACES), size))
    for _ in range(3): done = {n: write(f, put[n][1]) for n, f in B}
    out = [bytearray() for _ in PLACES]
    for n in sorted(put, key=lambda n: put[n][1]): out[put[n][0]] += b''.join(struct.pack('>I', w) for w in done[n].w)
    return [bytes(b) for b in out], lab, v, put


def rows():
    if not sheet()['on']: return []
    parts, lab, v, put = code(); out = [('code-%d' % (k + 1), at, b, bytes(len(b)), "the rider's gun: " + ', '.join(n for n in sorted(put, key=lambda n: put[n][1]) if put[n][0] == k)) for k, ((at, room), b) in enumerate(zip(PLACES, parts)) if b]
    why = {'mount': '8223FE90, getting on: these guns stay in the hand', 'board': '82230840, on the vehicle: their moves stay loaded', 'frame': "82240238, every frame of a rider's pad: the target marks, a machinegun's held button", 'fire': '82240238, X while riding: the gun where the vehicle has no weapon', 'shoot': "82236C10, 010F kind 1: a rider's shot",
           'aimed': "821E7018, a machinegun's stream begins: a rider's points at the target", 'aimed2': '821E72D8, and goes on', 'hud': '82283F98: the corner names the attack', 'hud2': '82285480: the corner shows it'}
    pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    for n, at, was in HOOKS:
        old = struct.unpack('>I', pe[at - 0x82000000:at - 0x81FFFFFC])[0]
        if was is not None and old != branch(at, was, 1): raise SystemExit('%08X is not what was read' % at)
        out.append(('hook-' + n, at, branch(at, lab[n.rstrip('2') if n == 'aimed2' else n], 1), old, why[n]))
    return out


def patch():
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read(); js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + text[len(text.rstrip()):]
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    keep = [r for r in doc['rows'] if not r['id'].startswith('rider-gun-')]; at = max(i for i, r in enumerate(keep) if r['id'].startswith('arts-disc-')) + 1; new = []
    for n, a, v, was, why in rows():
        b = isinstance(v, bytes); w = was if b else struct.pack('>I', was)
        if pe[a - 0x82000000:a - 0x82000000 + len(w)] != w: raise SystemExit('%08X is not what was read' % a)
        new.append({'id': 'rider-gun-' + n, 'type': 'bytes' if b else 'be32', 'address': '0x%08X' % a, 'value': v.hex().upper() if b else '0x%08X' % v, 'max_len': len(w), 'original': w.hex().upper(), 'purpose': why, 'source': SRC})
    doc['rows'] = keep[:at] + new + keep[at:]; open(path, 'w', encoding='utf-8', newline='').write(js()); print(len(new), 'rows rider-gun-*')


if __name__ == '__main__': patch() if sys.argv[1:] == ['patch'] else sys.exit(__doc__)
