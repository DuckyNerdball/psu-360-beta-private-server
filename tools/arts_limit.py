"""How many photon arts a character can know: sheets/arts_limit.json, 36 (Sega's, also AOTI's: PSUC.exe 004CCC00) or 255 (added 2026-12-26, 'We want a character to have no limit for arts').
usage: python -X utf8 tools/arts_limit.py patch      the rows arts-limit-* of sheets/game_patch.json by the sheet's number (36: none); then tools/gen.py
       tools/arts_limit_test.py                      runs them in the game's own code beside the unchanged game

How the game keeps them (psu_demo.pe):
 - 0A0A (821CD9A8) copies a block of 0x9B4 bytes to a pool of its own (828F874C): counts +0 items, +1 arts, 36 arts of 8 bytes at +0x24, 60 items at +0x144; and 36 number rows of 0x30 beside it. The player's
   list (+0x5C4: counts, rooms, two addresses; 823DD460) only points into that block. So the arts move behind it, +0x9B4, 255 of them, and the pool, the block and the rows grow. 0A0A itself stays and brings the
   first 36; `first` copies them over.
 - 0A0B wrote rows from the first on and no count. Its count word is count | start << 16 | total << 24 now: `more` puts a part of 36 at most at its start and sets the total. With start and total 0 it is as it was. A game
   without these rows leaves such a packet alone (its count is above 36).
 - A place is a byte, and 0xFF as a place takes a link off, so 255 (places 0-254) is the most. 60 stood for 'not found' (823DCB58, 823DCBE0); it is 256 now.
 - The list and the link window (82291828, 822919E0) kept 36 places on the stack: their frames are 0x400 longer and the places stand at the new end. A window took 128 rows, 256 now.
 - Another player's block (821CDE50, 0A04) keeps its 36: the server sends 0 arts of another player."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, pc_items as P, unused_weapons as U      # noqa: E401, E402
MOST, SEGA, CODE, CODE_END, LIST = 255, 36, 0x82707800, 0x827078E8, 0x9B4
SRC = "request 2026-12-26 ('We want a character to have no limit for arts'); tools/arts_limit.py; psu_demo.pe; list and display only, no damage"
WORDS = [      # name, address, as it is, new, why
    ('pool', 0x821CD590, 0x6084C800, 0x6084FA00, "the bag's own pool, 51,200 bytes, is 64,000: 2 KB of places and 10.6 KB of rows more"),
    ('block', 0x821CD9D8, 0x388009B4, 0x388011B4, "0A0A's block with room for 256 arts behind it"),
    ('rows', 0x821CDA94, 0x388006C0, 0x38803000, "number rows for 256 arts"),
    ('first', 0x821CDA0C, 0x4820F255, None, "the first 36 arts of 0A0A are copied to the new place (then 823DCC60 as before)"),
    ('view-room', 0x823DD468, 0x39200024, 0x392000FF, "a list has room for 255 arts, so the game doesn't ask which one to give up"),
    ('view-place', 0x823DD470, 0x38E40024, 0x38E409B4, "a list's arts stand behind its block"),
    ('place-by-code', 0x823DCBE4, 0x39630024, 0x396309B4, "the same for the look-up in the block"),
    ('update-place', 0x821CCEB4, 0x3BEB0024, 0x3BEB09B4, "the same for 0A0B"),
    ('row-room', 0x821CCE18, 0x2B050024, 0x2B0500FF, "one art's numbers by its place (an art's new level)"),
    ('row-type', 0x821CCE40, 0x890B0028, 0x890B09B8, "the same: the art at that place"),
    ('row-family', 0x821CCE48, 0x88EB0029, 0x88EB09B9, "the same"),
    ('row-kind', 0x821CCE50, 0x896B002A, 0x896B09BA, "the same"),
    ('more', 0x82213228, 0x8083002C, None, "0A0B: a part of the list from its start place, and the count of all"),
    ('learn-byte', 0x82237034, 0x7D6B0774, 0x60000000, "a disk's answer: the place read without a sign"),
    ('learn-room', 0x82237038, 0x2F0B0024, 0x2F0B00FF, "the same: places to 254"),
    ('learn-place', 0x82237700, 0x7D5D0774, 0x7D5D5378, "the same where the art is written"),
    ('learn-count', 0x8223771C, 0x2B0A0024, 0x2B0A00FF, "the same: the count goes on to 255"),
    ('link-byte', 0x82237224, 0x7D640774, 0x7D645B78, "a link's answer: the place read without a sign"),
    ('link-none-1', 0x82237228, 0x7C8B0034, 0x216B00FE, "the same: 0xFF alone still means no art"),
    ('link-none-2', 0x8223722C, 0x7D6B0034, 0x7D6B5910, "the same"),
    ('link-none-3', 0x82237230, 0x556BDFFE, 0x556B07FE, "the same"),
    ('link-room', 0x82242A98, 0x2B1E0024, 0x2B1E00FF, "linking an art past the 36th place"),
    ('counts', 0x823DD678, 0x2B0B0024, 0x2B0B00FF, "the counts kept after an item changes (refused with more than 36 arts)"),
    ('none', 0x823DCBD4, 0x3860003C, 0x38600100, "'not found' was 60, a place now: 256"),
    ('none-block', 0x823DCC58, 0x3860003C, 0x38600100, "the same for the look-up in the block"),
    ('none-level', 0x82237B54, 0x2B1A003C, 0x2B1A0100, "the same where it is asked: an art's new level"),
    ('none-known', 0x823DDEC0, 0x3963FFC4, 0x3963FF00, "the same: is this disk's art known"),
    ('none-row', 0x821CCDC4, 0x2B03003C, 0x2B030100, "the same: an art's numbers"),
    ('none-offline-1', 0x823D8D8C, 0x2B03003C, 0x2B030100, "the same in the offline game"),
    ('none-offline-2', 0x823DA2E0, 0x2B03003C, 0x2B030100, "the same in the offline game"),
    ('none-offline-3', 0x823DA3A0, 0x2B03003C, 0x2B030100, "the same in the offline game"),
    ('none-offline-4', 0x823DA47C, 0x2B03003C, 0x2B030100, "the same in the offline game"),
    ('sort-room', 0x821D4804, 0x2B0B0023, 0x2B0B00FE, "the arts sorted for a window: its work place holds 1,000"),
    ('window-frame', 0x82291830, 0x9421FCE0, 0x9421F8E0, "the arts window: its places stood in 36 words of the stack; 0x400 bytes more, at the new end"),
    ('window-places-1', 0x82291894, 0x38810060, 0x388102D0, "the same"),
    ('window-places-2', 0x822918BC, 0x39410060, 0x394102D0, "the same"),
    ('window-places-3', 0x8229192C, 0x3B810060, 0x3B8102D0, "the same"),
    ('window-frame-end', 0x822919D4, 0x38210320, 0x38210720, "the same"),
    ('link-window-frame', 0x822919E8, 0x9421FC50, 0x9421F850, "the link window, the same way"),
    ('link-window-places-1', 0x82291A4C, 0x388100D0, 0x38810340, "the same"),
    ('link-window-places-2', 0x82291A74, 0x394100D0, 0x39410340, "the same"),
    ('link-window-places-3', 0x82291B90, 0x3BA100D0, 0x3BA10340, "the same"),
    ('link-window-frame-end', 0x82291C54, 0x382103B0, 0x382107B0, "the same"),
    ('window-rows', 0x821CD654, 0x38C00080, 0x38C00100, "a list window has 256 rows, not 128"),
]


def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def assemble(lab):
    a = mag_patch.Asm(CODE, lab)
    a.lab('first'); a.li(9, SEGA * 2); a.x(9, 9, 0, 467); a.addi(11, 3, 0x20); a.addi(10, 3, LIST - 4)                                 # mtctr r9
    a.lab('copy'); a.d(33, 9, 11, 4); a.d(37, 9, 10, 4); a.e(0x42000000 | (a.L('copy') - a.at()) & 0xFFFC); a.e(branch(a.at(), 0x823DCC60))      # lwzu, stwu, bdnz
    a.lab('more'); a.lwz(4, 0x2C, 3); a.e(0x5485843F); a.e(0x40820008); a.e(branch(a.at(), 0x8221322C))                               # srwi. r5,r4,16: start and total; none: as it was
    a.e(0x5486463E); a.e(0x5485863E); a.e(0x5484043E)                                                     # r6 total, r5 start, r4 count
    a.e(0x28040000 | 1); a.e(0x4D800020); a.e(0x28040000 | SEGA); a.e(0x4D810020)                                                     # cmplwi r4,1 bltlr; cmplwi r4,36 bgtlr
    a.add(7, 5, 4); a.e(0x7C073040); a.e(0x4D810020)                                                                                  # cmplw r7,r6 bgtlr: a part past the end
    a.lis(11, 0x8290); a.lwz(8, 0x93C0, 11); a.e(0x28080000); a.e(0x41820014)                                                         # the player; none yet: go on
    a.lwz(9, 0x338, 8); a.lwz(10, 0x10, 3); a.e(0x7C095040); a.e(0x4C820020)                                                          # another's packet: leave it
    a.lwz(9, 0x8744, 11); a.e(0x28090000); a.e(0x4D820020); a.lwz(10, 0x90, 9); a.e(0x280A0000); a.e(0x4D820020); a.lwz(7, 0x98, 9); a.e(0x28070000); a.e(0x4D820020)
    a.stb(6, 1, 10); a.addi(10, 10, LIST); a.e(0x28080000); a.e(0x41820014); a.lwz(11, 0x5C8, 8); a.e(0x7C0B5040); a.e(0x40820008); a.stb(6, 0x5C5, 8)      # the block's count, and the player's where he looks into it
    a.e(0x7D8802A6); a.e(branch(a.at(), 0x8263A580, 1)); a.stwu(1, -0xA0, 1)                                                          # from here as 821CCE88, with a start
    a.mr(26, 9); a.e(0x54BF1838); a.add(31, 31, 10); a.d(7, 29, 5, 0x30); a.add(29, 29, 7); a.addi(3, 3, 0x30); a.e(branch(a.at(), 0x821CCEB8))      # r31 = start x 8 + list; r29 = start x 0x30 + rows
    return a


def code():
    lab = {}; assemble(lab); a = assemble(lab)
    if a.at() > CODE_END: raise SystemExit('the code is too long')
    return b''.join(struct.pack('>I', w) for w in a.w), lab


def rows():
    """[(id, address, value: an int or bytes, as it is, why)]"""
    b, lab = code(); out = [('code', CODE, b, bytes(len(b)), 'two pieces: %08X copies the first 36 arts of 0A0A, %08X writes a part of 0A0B (tools/arts_limit.py assemble)' % (lab['first'], lab['more']))]
    for n, at, was, new, why in WORDS: out.append((n, at, new if new is not None else branch(at, lab[n], n == 'first'), was, why))
    return out


def number(): return json.load(open(os.path.join(P.SHEETS, 'arts_limit.json'), encoding='utf-8'))['arts']


def patch():
    n = number()
    if n not in (SEGA, MOST): raise SystemExit('arts_limit.json: 36 or 255')
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + text[len(text.rstrip()):]
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    keep = [r for r in doc['rows'] if not r['id'].startswith('arts-limit-')]; at = max(i for i, r in enumerate(keep) if r['id'].startswith('arts-')) + 1; new = []; taken = {int(r['address'], 16) for r in keep}
    for name, a, v, was, why in rows() if n == MOST else []:
        o = a - 0x82000000; b = isinstance(v, bytes); now = pe[o:o + (len(v) if b else 4)]
        if now != (was if b else struct.pack('>I', was)): raise SystemExit('%08X is not what was read' % a)
        if a in taken: raise SystemExit('%08X: another row writes there' % a)
        new.append({'id': 'arts-limit-' + name, 'type': 'bytes' if b else 'be32', 'address': '0x%08X' % a, 'value': v.hex().upper() if b else '0x%08X' % v, 'max_len': len(now), 'original': now.hex().upper(), 'purpose': why, 'source': SRC})
    doc['rows'] = keep[:at] + new + keep[at:]
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(js())
    print(n, 'arts:', len(new), 'rows arts-limit-*')


if __name__ == '__main__':
    if sys.argv[1:] == ['patch']: patch()
    else: raise SystemExit(__doc__)
