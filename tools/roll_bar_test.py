"""The stamina bar in the beta's own code (added 2026-12-29; dev tool, reads only): the roll's patch rows are laid over the program and the vital gauge's draw (822A9968) is run in tools/ppc_emu.py; every plain bar it hands to the game's quad routine (823A0FE8) is written down, with the colour the graphics chip gets (823A0C20).
usage: python -X utf8 tools/roll_bar_test.py [bars.json]     (bars.json: the bars of every case, for a drawing)"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, roll_patch, roll_stamina as R, unused_weapons as U      # noqa: E401, E402
IMG = open(os.path.expanduser(U.PROGRAM), 'rb').read(); bad = []; MAN, PEN, VT = 0x61000000, 0x82914A58, 0x61010000
SHEET = json.load(open(os.path.join(HERE, '..', 'sheets', 'roll.json'), encoding='utf-8')); V = {r['id']: r['value'] for r in SHEET['rows']}
FILL, BACK = int(V['stamina_bar_colour'], 16), int(V['stamina_bar_back_colour'], 16); HP, LOW, EXP = 0x5BD847FF, 0xFFFF00FF, 0xE6D93900
argb = lambda c: (c << 24 | c >> 8) & 0xFFFFFFFF
faded = lambda c, k=256: c & 0xFFFFFF00 | (c & 0xFF) * k >> 8


def ok(what, good, more=''):
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:600])); bad.extend([] if good else [what])


def program(sheet=SHEET):
    b = bytearray(IMG)
    for r in roll_patch.rows(sheet):
        d = bytes.fromhex(r['value']) if r['type'] == 'bytes' else struct.pack('>I', int(str(r['value']), 0)); o = int(r['address'], 16) - 0x82000000; b[o:o + len(d)] = d
    return bytes(b)


class Memory(ppc_emu.Emu):
    """the program's pages as they are asked for; only the gauge's own functions run, the rest answers 0"""
    OWN = [(0x822A7800, 0x822AAC80), (R.UPD, R.END), (0x823A0C20, 0x823A0CC4), (0x8263A550, 0x8263B400)]

    def __init__(s, img):
        super().__init__(None); s.img = img; me = s

        class Hooks(dict):
            def __contains__(h, pc): return dict.__contains__(h, pc) or not any(a <= pc < b for a, b in me.OWN)
            def __getitem__(h, pc): return dict.__getitem__(h, pc) if dict.__contains__(h, pc) else lambda e: 0
        s.hook = Hooks()

    def page(s, p):
        o = p * 0x1000 - 0x82000000
        if p not in s.pg and 0 <= o < len(s.img): s.pg[p] = bytearray(s.img[o:o + 0x1000].ljust(0x1000, b'\0'))
        return ppc_emu.Emu.page(s, p)


def draw(img, stamina, kind=1, hp=1.0, low=False, exp=0.5, fade=1.0, slot=0, local=0):
    """the plain bars of one picture, in the game's order: (x, y, width, height, RGBA in, ARGB out, depth)"""
    e = Memory(img); f4 = lambda a, *v: e.wr(a, struct.pack('>%df' % len(v), *v)); bars = []; at = MAN + 0x30 + slot * 0x68
    e.w(MAN + 0x24, 0x61020000); e.w(MAN + 0x28, 0x61030000); e.w(MAN + 0x2C, local, 1); f4(MAN + 0x2B4, exp)
    e.w(at, kind); e.w(at + 4, 1, 1); f4(at + 0x38, hp, hp); e.w(at + 0x40, LOW if low else HP); e.w(at + 0x44, 0xFD6EFF); f4(at + 0x50, fade); e.w(at + 0x28, 100); e.w(at + 0x2C, 100)
    f4(R.DATA + R.ST, stamina); e.w(R.DATA + R.INIT, 1); f4(R.DATA + R.MULT, 1.0); e.w(0x828F9F74, MAN)
    H = e.hook; H[0x8227CB70] = H[0x821F83C0] = lambda E: 1; H[0x822A7EE8] = H[0x822A80C8] = H[0x822A8298] = H[0x822A85C8] = lambda E: 0; H[R.UPD] = lambda E: 0      # words, numbers and pictures: not here; the stamina stays as set

    def quad(E):
        if E.g[5] == 4 and E.g[3] & 0xFFFFFFFF == PEN:
            v = [struct.unpack('>2fI', E.rd((E.g[4] & 0xFFFFFFFF) + 12 * i, 12)) for i in range(4)]; depth = E.fr[1]
            out = 0x61040000; g, fr = E.g, E.fr; was = list(g), list(fr); E.call(0x823A0C20, PEN, out, g[4], 4, 0, 0, fargs=(depth,)); g[:], fr[:] = was; E.g, E.fr = g, fr      # the run round this one keeps its registers
            xs, ys = [q[0] for q in v], [q[1] for q in v]; bars.append((min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), v[0][2], E.u(out + 0xC), round(depth, 3)))
        return 0
    H[0x823A0FE8] = quad; e.call(0x822A9968, MAN); return bars


if __name__ == '__main__':
    img = program(); old = program(dict(SHEET, rows=[dict(r, value='0xF0C020FF') if r['id'] == 'stamina_bar_colour' else r for r in SHEET['rows']])); near = lambda a, b: abs(a - b) < 0.01; cases = {}
    for name, st in (('full', 100), ('half', 50), ('low', 10), ('empty', 0)):
        b = draw(img, st, low=name in ('low', 'empty')); cases[name] = {'new': b, 'old': draw(old, st, low=name in ('low', 'empty'))}; x, y, w, h = V['stamina_bar_layout'][1]
        mine = [q for q in b if q[4] in (faded(FILL), faded(BACK))]
        ok('%s: the back, then the fill, %g wide of %g' % (name, w * st / 100, w), len(mine) == 2 and mine[0][:4] == (x, y, w, h) and mine[1][:2] == (x, y) and near(mine[1][2], w * st / 100) and mine[1][3] == h, b)
        ok('%s: the fill reaches the graphics chip as ARGB %08X' % (name, argb(faded(FILL))), mine and mine[-1][5] == argb(faded(FILL)), b)
        ok('%s: only the fill\'s colour differs from before' % name, [q[:4] + q[6:] for q in b] == [q[:4] + q[6:] for q in cases[name]['old']] and [q[4] for q in b if q[4] != faded(FILL)] == [q[4] for q in cases[name]['old'] if q[4] != faded(0xF0C020FF)], (b, cases[name]['old']))
    for k in range(3): b = draw(img, 100, kind=k); ok('gauge type %d: at its place, HP bar green' % k, [q for q in b if q[4] == faded(FILL)][0][:4] == tuple(V['stamina_bar_layout'][k]) and any(q[4] == faded(HP) for q in b), b)
    b = draw(img, 100, fade=0.5); ok('it fades with the gauge', any(q[4] == faded(FILL, 128) for q in b), b)
    b = draw(img, 100, slot=1); ok('nobody else\'s gauge has it', b and not any(q[4] >> 8 == FILL >> 8 for q in b), b)
    d = {r['id']: bytes.fromhex(r['value']) for r in roll_patch.rows(SHEET) if r['type'] == 'bytes'}; o = {r['id']: bytes.fromhex(r['value']) for r in roll_patch.rows(dict(SHEET, rows=[dict(r, value='0xF0C020FF') if r['id'] == 'stamina_bar_colour' else r for r in SHEET['rows']])) if r['type'] == 'bytes'}
    diff = [(k, hex(i)) for k in d for i in range(len(d[k])) if d[k][i] != o[k][i]]; ok('in the patch only the colour\'s bytes at 82974D3C differ', diff and all(k == 'roll-stamina-data' and R.FILL <= int(i, 16) < R.FILL + 4 for k, i in diff), diff)
    if len(sys.argv) > 1: json.dump(cases, open(sys.argv[1], 'w'), indent=1)
    print('%d wrong' % len(bad)); sys.exit(1 if bad else 0)
