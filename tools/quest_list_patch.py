"""The list of active quests at the right of the screen, in the game (added 2026-12-30; sheets/quest_list.json). usage: python -X utf8 tools/quest_list_patch.py patch      the rows quest-list-* of sheets/game_patch.json (none with on: 0), then tools/gen.py

  take   82216FD4, the second instruction of what handles S2C 0D04 (the first one leads to the casino's display, coin_patch.py, which sends every other kind on to here): a message of our kind is copied, up to 1024 bytes, and nothing else happens
  draw   the place of TBroadCast's drawing in its table of functions (82022AF4): SEGA's lines of news first (822A2BF0), then the list, if the screen's own signs are shown (8227CB70), the lines of news too (their +68) and the game is online (821BD450)
           a rectangle is a white square of SEGA's (icon 331, 8 by 8 points) stretched and coloured, through the game's list of icons (822D0D28); a line goes to the game's own text drawing (8227F428) with SEGA's soft shadow
           it comes in from the right: the way that is left gets shorter with every picture
What the server sends, from +48 on (the game's own turning of bytes ends before it), big-endian words: how many words in all; the way it slides, 0 to leave that as it is; how many rectangles (4 at most), how many lines (11); each rectangle: x, y, width and
height as multiples of 8 points, colour; each line: x, y, colour, 36 letters. Colours are red, green, blue, opacity, for text (+10: the marks' own, 821BBD30) and icons (+4: the stars' own, 822D10A0; seen in the real game 2026-12-30). A game without this
patch finds no script waiting for that kind and does nothing."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, pc_items as P, unused_weapons as U      # noqa: E401, E402
HOOK, HOOK_WORD, SLOT, NEWS = 0x82216FD4, 0x9181FFF8, 0x82022AF4, 0x822A2BF0
SAVE27, REST27 = 0x8263A584, 0x8263A5D4
DRAW_ROOM, TAKE_ROOM, WORDS, RECTS, LINES, LETTERS = 344, 152, 256, 4, 11, 36
RECT, LINE = 5 * 4, 12 + 2 * LETTERS
FRAME, THING = 0xD0, 0x50
BEHIND, TEXT, KEEP, SQUARE, SESSION = -15.2, -15.0, 0.86, 331, 0x82716BA0      # -15.0 is the news' own depth (82022BC4); what lies behind has the smaller number
SRC = "request 2026-12-30: 'display to the right kinda like a minecraft discplay that's see through hud'; tools/quest_list_patch.py; psu_demo.pe"


def sheet(): return json.load(open(os.path.join(P.SHEETS, 'quest_list.json'), encoding='utf-8'))
def values(d=None): return {r['id']: r['value'] for r in (d or sheet())['rows']}
def bits(f): return struct.unpack('>I', struct.pack('>f', f))[0]
def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def assemble(at, body):
    lab = {}
    for _ in range(3): a = mag_patch.Asm(at, lab); body(a, lab)
    return b''.join(struct.pack('>I', w) for w in a.w)


def code():
    v = values(); state, draw, take = (int(v[k], 16) for k in ('state_address', 'draw_address', 'take_address')); stfs = lambda a, f, o, r: a.d(52, f, r, o)
    def taking(a, lab):
        a.lbz(11, 0x3C, 3); a.cmplwi(11, v['kind']); a.beq('ours'); a.e(HOOK_WORD); a.ba(HOOK + 4)
        a.lab('ours'); a.lwz(9, 0x48, 3); a.cmplwi(9, WORDS); a.bgt('end'); a.cmplwi(9, 4); a.blt('end'); a.mtctr(9); a.addr(10, state); a.lwz(8, 4, 10); a.addi(11, 3, 0x44); a.addi(10, 10, -4)
        a.lab('word'); a.d(33, 9, 11, 4); a.stwu(9, 4, 10); a.bc(16, 0, 'word')      # lwzu, stwu, bdnz
        a.addr(10, state); a.lwz(9, 4, 10); a.cmplwi(9, 0); a.bne('end'); a.stw(8, 4, 10)      # still on its way
        a.lab('end'); a.blr()
    def drawing(a, lab):
        yes = lambda r: a.clrlwi_(11, r, 24)
        a.mflr(12); a.bl(SAVE27); a.stwu(1, -FRAME, 1); a.mr(31, 3); a.bl(NEWS); a.addr(30, state); a.lwz(11, 0, 30); a.cmplwi(11, 0); a.beq('out')
        a.bl(0x8227CB70); yes(3); a.beq('out'); a.mr(3, 31); a.lwz(11, 0, 3); a.lwz(11, 0x68, 11); a.mtctr(11); a.bctrl(); yes(3); a.beq('out')
        a.addr(3, SESSION); a.bl(0x821BD450); yes(3); a.beq('out')
        a.addr(29, lab.get('own', draw)); a.lfs(0, 4, 30); a.lfs(13, 0, 29); a.fmuls(0, 0, 13); stfs(a, 0, 4, 30)
        a.lwz(28, 8, 30); a.addi(27, 30, 0x10)
        a.lab('rect'); a.cmpwi(28, 0); a.ble('lines'); a.addi(3, 1, THING); a.bl(0x822D0DA0); a.li(11, SQUARE); a.stw(11, THING, 1); a.lwz(11, 16, 27); a.stw(11, THING + 4, 1)
        a.lfs(0, 0, 27); a.lfs(13, 4, 30); a.fadds(0, 0, 13); stfs(a, 0, THING + 8, 1)
        for k in (4, 8, 12): a.lwz(11, k, 27); a.stw(11, THING + 8 + k, 1)
        a.lwz(11, 4, 29); a.stw(11, THING + 0x28, 1); a.addi(3, 1, THING); a.bl(0x822D0D28); a.addi(27, 27, RECT); a.addi(28, 28, -1); a.b('rect')
        a.lab('lines'); a.lwz(28, 12, 30)
        a.lab('line'); a.cmpwi(28, 0); a.ble('out'); a.addi(3, 1, THING); a.bl(0x821B9D00); a.addi(11, 27, 12); a.stw(11, THING + 8, 1); a.lwz(11, 8, 29); a.stw(11, THING + 0xC, 1); a.lwz(11, 8, 27); a.stw(11, THING + 0x10, 1)
        a.lfs(0, 0, 27); a.lfs(13, 4, 30); a.fadds(0, 0, 13); stfs(a, 0, THING, 1); a.lwz(11, 4, 27); a.stw(11, THING + 4, 1)
        a.addi(3, 1, THING); a.bl(0x8227F428); a.addi(27, 27, LINE); a.addi(28, 28, -1); a.b('line')
        a.lab('out'); a.addi(1, 1, FRAME); a.ba(REST27)
        a.lab('own'); [a.e(bits(x)) for x in (KEEP, BEHIND, TEXT)]
    t, d = assemble(take, taking), assemble(draw, drawing)
    if len(t) > TAKE_ROOM or len(d) > DRAW_ROOM: raise SystemExit('no room: %d of %d, %d of %d bytes' % (len(t), TAKE_ROOM, len(d), DRAW_ROOM))
    return take, t, draw, d


def rows():
    if not values()['on']: return []
    take, t, draw, d = code()
    return [('take', take, t, bytes(len(t)), "the list of active quests as the server sends it (0D04, a kind of our own)"), ('take-hook', HOOK, branch(HOOK, take), HOOK_WORD, "S2C 0D04 looks for the list of quests behind the casino's display"),
            ('draw', draw, d, bytes(len(d)), "the list of active quests is drawn behind SEGA's lines of news"), ('draw-slot', SLOT, draw, NEWS, "TBroadCast's drawing in its table of functions: ours, which begins with SEGA's")]


def message(lines, slides=False, d=None):
    """What QuestList.Message (C#) sends, from +48 on; lines: (words, number, done). For the tests."""
    d = d or sheet(); v = values(d); f = lambda *x: struct.pack('>%df' % len(x), *x); c = lambda k: bytes.fromhex(v[k])
    left, first, r, t = v['right'] - v['wide'], v['top'] + 8 + v['line'] + 8, [], []
    text = lambda x, y, colour, s: t.append(f(x, y) + c(colour) + s[:LETTERS - 1].ljust(LETTERS, '\0').encode('utf-16-be'))
    if lines:
        r = [f(left, v['top'], v['wide'] / 8, (first - v['top'] + v['line'] * len(lines) + 6) / 8) + c('panel_colour'), f(left + 8, first - 4, (v['wide'] - 16) / 8, .125) + c('rule_colour')]
        text(left + 8, v['top'] + 6, 'heading_colour', v['heading'])
        for i, (w, n, done) in enumerate(lines):
            text(left + 8, first + v['line'] * i, 'done_colour' if done else 'text_colour', w)
            if n: text(v['right'] - 8 - width(n), first + v['line'] * i, 'done_colour' if done else 'number_colour', n)
    body = b''.join(r + t); return struct.pack('>IfII', 4 + len(body) // 4, v['slide'] if slides and lines else 0, len(r), len(t)) + body


def width(s):
    """As Casino.WidthOf: the game's letters at their usual size."""
    import re
    w = [int(x) for x in re.findall(r'\d+', re.search(r'byte\[\] Wide = \{([^}]*)\}', open(os.path.join(P.SHEETS, '..', 'server', 'Data', 'Casino.cs'), encoding='utf-8-sig').read()).group(1))]
    return sum(w[ord(c) - 32] + 2 for c in s)


def patch():
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + (nl if text.endswith('\n') else '')
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    new = []
    for n, a, v, was, why in rows():
        b = isinstance(v, bytes); w = was if b else struct.pack('>I', was)
        if pe[a - 0x82000000:a - 0x82000000 + len(w)] != w: raise SystemExit('%08X is not what was read' % a)
        new.append({'id': 'quest-list-' + n, 'type': 'bytes' if b else 'be32', 'address': '0x%08X' % a, 'value': v.hex().upper() if b else '0x%08X' % v, 'max_len': len(w), 'original': w.hex().upper(), 'purpose': why, 'source': SRC})
    doc['rows'] = [r for r in doc['rows'] if not r['id'].startswith('quest-list-')] + new; open(path, 'w', encoding='utf-8', newline='').write(js()); print(len(new), 'rows quest-list-*')


if __name__ == '__main__': patch() if sys.argv[1:] == ['patch'] else sys.exit(__doc__)
