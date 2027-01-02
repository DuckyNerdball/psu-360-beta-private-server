"""The blue chat bubble above a person the player should talk to (added 2026-12-30; sheets/weekly_jobs.json chat_mark; request 2026-12-30: 'kind of a blue chat icon above her'). usage: python -X utf8 tools/npc_mark_patch.py patch      the rows npc-mark-* of sheets/game_patch.json (none with on 0 or no job that marks), then tools/gen.py

What SEGA has: a list of icons for one picture, TIconManager (822D0D28 adds one of 30 bytes: number, colour, place, size; 822D1790 draws them all and empties the list), and in it the chat bubble with three dots. A person (TObjNpc) says where a bubble goes above
its head (its table of functions +44: 82125728), and 8229C3E8, the speech bubbles' own, turns that place into one on the screen. What is ours, called by every person's step (82125F28, at its end, 82125FE4) after SEGA's own:
  the talk number (+248) is the sheet's, the map flag is on (821B6598, +1C: the test SEGA's objects make of their lists, 82224120), the screen's own signs are shown (8227CB70), and the place lies before the eye, 10 to 700 away: one icon, blue
The flag is sent to one player alone (Lobby.ShowJobMark), so each sees the bubble or not by what they did. Without the flag nothing is drawn; a server that doesn't know it never sends it."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, pc_items as P, unused_weapons as U      # noqa: E401, E402
AT, ROOM, HOOK, WAS = 0x8270E720, 0x148, 0x82125FE4, 0x82226790
SAVE28, REST28 = 0x8263A588, 0x8263A5D8
NEAR, FAR = 0xC1200000, 0xC42F0000      # -10.0 and -700.0 as bits: both below zero, so the farther one is the greater number
FRAME, FLAG_AT, POS, XY, DEPTH, ICON = 0x100, 0x50, 0x60, 0x70, 0x78, 0x80
SRC = "request 2026-12-30: 'kind of a blue chat icon above her so that way players feel the need to talk to her for the first time'; tools/npc_mark_patch.py; psu_demo.pe"


def sheet(): return json.load(open(os.path.join(P.SHEETS, 'weekly_jobs.json'), encoding='utf-8'))
def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link
def bits(f): return struct.unpack('>I', struct.pack('>f', f))[0]


def width():
    """Half the icon as it is drawn: its piece of the picture is 18 points wide and high (ad_icon.ynr 127, times 256)."""
    return 18 * sheet()['chat_mark']['scale'] / 2


def code():
    m = sheet()['chat_mark']; lab = {}
    def write():
        a = mag_patch.Asm(AT, lab); yes = lambda r: a.clrlwi_(11, r, 24)
        def vcall(off): a.lwz(11, 0, 3); a.lwz(11, off, 11); a.mtctr(11); a.bctrl()
        a.mflr(12); a.bl(SAVE28); a.stwu(1, -FRAME, 1); a.mr(31, 3); a.bl(WAS)
        a.lhz(11, 0x248, 31); a.cmplwi(11, m['talk']); a.bne('out')
        a.bl(0x8227CB70); yes(3); a.beq('out')
        a.bl(0x821B6598); a.cmplwi(3, 0); a.beq('out'); vcall(0xC); yes(3); a.beq('out')      # is there a list of flags yet
        a.bl(0x821B6598); a.addi(5, 1, FLAG_AT); a.li(4, m['flag']); vcall(0x1C); yes(3); a.beq('out'); a.lbz(11, FLAG_AT, 1); a.cmplwi(11, 0); a.beq('out')
        a.addi(4, 1, POS); a.mr(3, 31); vcall(0x44)
        a.addi(6, 1, POS); a.addi(5, 1, DEPTH); a.addi(4, 1, XY); a.li(3, 0); a.bl(0x8229C3E8)
        a.lwz(11, DEPTH, 1); a.lis(10, NEAR >> 16); a.cmplw(11, 10); a.blt('out'); a.lis(10, FAR >> 16); a.cmplw(11, 10); a.bgt('out')
        a.addi(3, 1, ICON); a.bl(0x822D0DA0)
        a.li(11, m['icon']); a.stw(11, ICON, 1); a.word(11, int(m['colour'], 16)); a.stw(11, ICON + 4, 1)
        a.addr(10, lab.get('half', AT)); a.lfs(0, XY, 1); a.lfs(13, 0, 10); a.fsubs(0, 0, 13); a.d(52, 0, 1, ICON + 8)
        a.lfs(0, XY + 4, 1); a.lfs(13, 4, 10); a.fsubs(0, 0, 13); a.d(52, 0, 1, ICON + 12)
        a.lwz(11, 8, 10); a.stw(11, ICON + 0x10, 1); a.stw(11, ICON + 0x14, 1); a.lwz(11, 12, 10); a.stw(11, ICON + 0x28, 1)
        a.addi(3, 1, ICON); a.bl(0x822D0D28)
        a.lab('out'); a.addi(1, 1, FRAME); a.ba(REST28)
        a.lab('half'); [a.e(bits(x)) for x in (width(), m['lift'], m['scale'], m['z'])]
        return a
    for _ in range(3): a = write()
    b = b''.join(struct.pack('>I', w) for w in a.w)
    if len(b) > ROOM: raise SystemExit('%d bytes, %d fit' % (len(b), ROOM))
    return b


def rows():
    d = sheet()
    if not d['on'] or not any(r['mark'] != 'off' for r in d['rows']): return []
    b = code()
    return [('code', AT, b, bytes(len(b)), 'the chat bubble above a person the player should talk to'), ('hook', HOOK, branch(HOOK, AT, 1), branch(HOOK, WAS, 1), "82125F28, a person's step: the chat bubble above them")]


def patch():
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + (nl if text.endswith('\n') else '')
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    new = []
    for n, a, v, was, why in rows():
        b = isinstance(v, bytes); w = was if b else struct.pack('>I', was)
        if pe[a - 0x82000000:a - 0x82000000 + len(w)] != w: raise SystemExit('%08X is not what was read' % a)
        new.append({'id': 'npc-mark-' + n, 'type': 'bytes' if b else 'be32', 'address': '0x%08X' % a, 'value': v.hex().upper() if b else '0x%08X' % v, 'max_len': len(w), 'original': w.hex().upper(), 'purpose': why, 'source': SRC})
    doc['rows'] = [r for r in doc['rows'] if not r['id'].startswith('npc-mark-')] + new; open(path, 'w', encoding='utf-8', newline='').write(js()); print(len(new), 'rows npc-mark-*')


if __name__ == '__main__': patch() if sys.argv[1:] == ['patch'] else sys.exit(__doc__)
