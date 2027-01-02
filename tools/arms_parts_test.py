"""The parts of Gawik's shop (tools/arms_parts.py) as the game itself sees them (added 2026-12-30): the program's own code (tools/ppc_emu.py) loads the item tables of a DATA folder, makes each part (823E17D8), reads its stars
(823E0CC8), its picture (822D0F50), the place of its name (821C7A60) and its explanation (821DA4D8), beside a part SEGA had in the game all along; metals that are no items stay refused; what stood beside them is as it was.
usage: python -X utf8 tools/arms_parts_test.py <DATA folder with the parts in it> <DATA folder without them>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import arms_parts as A, mag_types_patch_test as M      # noqa: E401, E402

LIKE, PICTURE = {'0707': '07070000', '070e': '070f0000'}, {'0707': 0x132, '070e': 0x68}      # Neta Note, Brahde; the program has a picture of its own for the metals' group


def main():
    data, before = sys.argv[1:3]; bad = 0
    def say(ok, what):
        nonlocal bad; bad += not ok; print('PASS' if ok else 'FAIL', what)
    g, h = A.Game(data), A.Game(before); E, F = M.program(g, 1, 'real', 1), M.program(h, 1, 'real', 1)
    make = lambda e, c: (e.wr(M.OUT, bytes(0x40)), e.wr(M.OUT + 4, bytes.fromhex(c)), e.w(M.OUT + 8, 1), e.call(0x823E17D8, M.ITEMS, M.OUT) & 0xFF, e.rd(M.OUT, 0x20))[3:]
    stars = lambda e, c: M.READS['stars'](e, c); expl = lambda e, c: M.READS['explanation'](e, c)
    line = lambda l, c: g.groups(l)[A.place(c)[0]][A.place(c)[1]]
    for c, (name, many, price, bound) in A.ITEMS.items():
        like = LIKE[c[:4]]; ok, item = make(E, c); was, _ = make(F, c); _, other = make(E, like)
        s = stars(E, c); n = expl(E, c); words = g.words('AE', n)
        say(ok == 1 and s[0] == 1, '%s %s: made (before: %s), %d stars shown of %d' % (c, name, 'refused' if stars(F, c)[0] != 1 or stars(F, c)[1] == 0 else 'made', (s[1] & 0x1F) + 1, many))
        say((s[1] & 0x1F) == A.rarity(many), '   its stars in the table')
        say(item[0xC:0x13] + item[0x14:] == other[0xC:0x13] + other[0x14:] and item[0x13] == A.rarity(many), '   its own bytes are those of any part, but for the stars'); say(M.icon(E, c)[0] == PICTURE[c[:4]], '   its picture is that of its kind (%X)' % M.icon(E, c)[0])
        say(n == g.first(A.place(c)[0]) + A.place(c)[1] and bool(words), '   explanation %d: %s' % (n, (words or '').replace('\n', ' ')))
    for k in range(22):
        c = '070e%02x00' % k
        if c not in A.ITEMS and (stars(E, c)[0] == 1 and stars(E, c)[1] & 0x1F): say(False, c + ' became an item')
    say(stars(E, '07075300')[0] != 1 and stars(E, '070e1600')[0] != 1, 'the numbers past them are refused')
    same = diff = 0
    for t, groups in ((7, 16), (3, 4), (8, 4), (0x0F, 1), (0x0D, 9), (0x0B, 1)):
        for gr in range(1, groups + 1):
            for i in range(0, 250):
                c = '%02x%02x%02x00' % (t, gr, i)
                if c in A.ITEMS or stars(F, c)[0] != 1: continue
                a = stars(E, c), make(E, c), g.words('AE', expl(E, c)); b = stars(F, c), make(F, c), h.words('AE', expl(F, c)); same += a == b; diff += a != b
                if a != b and diff < 4: print('     ', c, a, b)
    say(diff == 0 and same > 800, '%d other items: stars, bytes and explanation as before, %d changed' % (same, diff))
    print('%d things wrong' % bad if bad else 'all right'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
