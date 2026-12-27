"""The program with the two mag types against the program as it is (added 2026-12-26). Its own code runs twice in tools/ppc_emu.py, once with today's game patch and once with the rows of
tools/mag_types_patch.py on top, on the item files of a DATA folder that the program's own loader has loaded:
 1. every number of the 25 types x 4 makers x 15 through what reads a type, and with every class: the same answers, with the files as they are;
 2. the program's own hand-held things (a CAST's SUV weapons, what a player holds up): the same models in the same hand;
 3. 1A and 1B: refused with the files as they are; with files of their own (copies of the wands' and machineguns' under their names) they take the new ways;
 4. everything past 1B: refused, as before;
 5. in a DATA folder tools/mag_types.py has filled: the twelve mags of sheets/mag_types.json, with AOTI's rows, stars, names, texts, models and classes, the same as under their numbers of today.
 6. left_hand: every stance a weapon can have today is asked, taken, put away and turned into buttons as before; a left-handed technic weapon gets stance 11, counts as a wand where that is asked, stays the left
    hand's, and casts what is on buttons 3 and 4. With a folder filled for the left hand (tools/mag_types.py go --left) the T-Mags' own bytes too.
usage: python -X utf8 tools/mag_types_patch_test.py <DATA folder> [--mags | --left]      --mags: 5 only, --left: 6 only"""
import copy, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gen, mag_types_patch as M, patch_check, pc_items as P, ppc_emu, unused_weapons as U      # noqa: E401, E402

ITEMS, CODE, OUT, HOLD, OBJ, WHO, CLASSES, SHOTS, CATCH = 0x50000000, 0x50200000, 0x50210000, 0x50220000, 0x50230000, 0x50240000, 0x50250000, 0x50260000, 0x50270000
KNOCK, GUN, TECH = 0x8201860C, 0x8201879C, 0x8201892C      # the function tables of a blade, a gun and a rod or wand in the hand
MAKERS, NUMBERS, JOBS = range(4), range(15), range(16)
IMAGE = patch_check.image()
load = lambda n: json.load(open(os.path.join(P.SHEETS, n), encoding='utf-8'))


class Stop(Exception): pass


def put(E, r):
    v = r['value']; E.wr(int(r['address'], 16), bytes.fromhex(v) if r['type'] == 'bytes' else v.encode('ascii').ljust(r['max_len'] + 1, b'\0') if r['type'] == 'array' else struct.pack('>f', float(v)) if r['type'] == 'f32'
        else (int(str(v), 0) & (1 << 8 * patch_check.SIZES[r['type']]) - 1).to_bytes(patch_check.SIZES[r['type']], 'big'))


def lay(E, files, at):
    """The files where the game would have them, their pointers made addresses: {name: its root's address}."""
    roots = {}
    for f in files:
        d = bytearray(f.d)
        for p in f.ptrs: struct.pack_into('>I', d, p, struct.unpack_from('>I', d, p)[0] + at)
        E.wr(at, bytes(d)); roots[f.name] = at + f.root(); at = P.up(at + len(d), 0x100)
    return roots


def text(E, a): return E.rd(a, 64).split(b'\0')[0].decode('latin1')


def program(g, new, own, left=0):
    """A machine: today's patch, with the mag types (new) and with files of their own in the pack (own)."""
    E = ppc_emu.Emu(None); E.wr(0x82000000, IMAGE)
    for r in gen.patch_rows():
        if not r['id'].startswith('mag-types-'): put(E, r)
    if new: [put(E, r) for r in M.rows(load('mag_types.json'), 1, left)]
    files = [f for f in g.param if f.name not in M.NAMES] if own != 'real' else list(g.param)
    if own == 1:
        for name, like in zip(M.NAMES, ('itemWeaponParam_25', 'itemWeaponParam_23')):
            f = copy.deepcopy(next(x for x in files if x.name.startswith(like))); f.name = name; files.append(f)
    E.roots = lay(E, files, 0x60000000)
    if own == 1:      # and rows 27 and 28 of itemWeaponList, the wands' and the machineguns'
        a = E.roots['itemWeaponList.ynr']; b = E.rd(a, 1560 * 4); at = 0x68000000; E.wr(at, b + b[24 * 240:25 * 240] + b[22 * 240:23 * 240]); E.roots['itemWeaponList.ynr'] = at
    E.asked = []

    def find(e):
        n = text(e, e.g[4] & 0xFFFFFFFF); e.asked.append(n)
        for i in list(range(4, 13)): e.g[i] = 0xDEAD0000DEAD0000 + i      # what a call may change
        return e.roots.get(n, 0)
    E.hook[M.FIND] = find; E.w(0x828F8758, 0x58000000); E.w(0x828F8754, ITEMS)
    if not E.call(0x821CE950, ITEMS) & 0xFF: raise SystemExit('the item tables did not load')
    ranks = [r[('aoti_ranks' if load('weapon_ranks.json')['class_rules'] == 'aoti' else 'ranks')] for r in sorted(load('weapon_ranks.json')['rows'], key=lambda r: r['job'])]
    E.wr(CLASSES, bytes(sum(ranks, [])).ljust(400, b'\0')); E.w(ITEMS + 0x78, CLASSES)      # 82213168 makes it from the bag packet
    E.w(0x828F8744, WHO + 0x8000); E.w(WHO + 0x8000 + 0x9C, SHOTS)
    for i in range(10): E.wr(SHOTS + i * 0x1C, bytes([i + 14]) * 0x1C)
    return E


def code(E, c): E.wr(CODE, bytes.fromhex(c)); return CODE
def hold(E, c, table, kind=0):
    """A weapon object with this number, as far as the readers here look: +0 its functions, +0x30 the bag's item, +0x34 the number."""
    E.wr(HOLD, bytes(0x90)); E.w(HOLD, table); E.wr(HOLD + 0x34, bytes.fromhex(c)); E.wr(HOLD + 0x46, bytes([kind])); return HOLD


def caught(E, at, regs, stops, sp=0x7010F000):
    """The program from the middle of a function to one of these addresses: which, with r3, r4 and r11."""
    got = []

    def stop(e, a): got.append((a, e.g[3] & 0xFFFFFFFF, e.g[4] & 0xFFFFFFFF, e.g[11] & 0xFFFFFFFF)); raise Stop()
    had = {a: E.hook.get(a) for a in stops}; keep = list(E.g), list(E.cr), E.lr
    for a in stops: E.hook[a] = lambda e, a=a: stop(e, a)
    E.g[1] = sp
    for r, v in regs.items(): E.g[r] = v
    try: E.run(at, 100000)
    except Stop: pass
    finally:
        for a, h in had.items(): E.hook.pop(a) if h is None else E.hook.__setitem__(a, h)
        E.g, E.cr, E.lr = keep
    return got[0]


f8 = lambda v: v & 0xFF
def out(E, fn, c, n, *more): E.wr(OUT, bytes(0x60)); r = f8(E.call(fn, ITEMS, OUT, code(E, c), *more)); return r, E.rd(OUT, n).hex()


def may(E, c, job, detail):
    """823E24E0 for a character of a class with every number high enough: 0 yes, -3 not this class."""
    E.wr(WHO, bytes(0x100)); E.wr(WHO + 0x40, bytes([0, 0, job])); E.wr(WHO + 0x100, b'\x27\x0F' * 0x20)
    if detail: E.wr(OUT, bytes(0x60)); E.call(0x823E1E28, ITEMS, OUT, code(E, c), 1)
    E.wr(WHO + 0x200, struct.pack('>6I', code(E, c), WHO, WHO + 0x100, OUT if detail else 0, 0, 0)); r = E.call(0x823E24E0, ITEMS, WHO + 0x200) & 0xFF
    return r - 256 if r > 127 else r


def menu(E, c, job):
    """822C7B10, the item window: 0, or the line that says why not (0x23: not this class)."""
    E.wr(OUT, bytes(0x60)); E.call(0x823E1E28, ITEMS, OUT, code(E, c), 1); d = E.rd(OUT, 0x18); W = OBJ; E.wr(W, bytes(0x300)); E.w(W + 0xE8, 1); E.wr(W + 0x1E9, bytes.fromhex(c)[1:2])
    E.wr(W + 0x1F8, d[0xC:0xF]); E.wr(W + 0x1FF, d[0x13:0x14]); E.w(0x828F93C0, WHO); E.wr(WHO + 0x4F0, bytes([0, 0, job])); E.wr(WHO + 0x5D4, b'\x27\x0F' * 12)
    keep = {a: E.hook.get(a) for a in (0x821BD018, 0x822C7A68)}; E.hook[0x821BD018] = E.hook[0x822C7A68] = lambda e: 0
    E.call(0x822C7B10, W, 0, 0); [E.hook.pop(a) if h is None else E.hook.__setitem__(a, h) for a, h in keep.items()]
    return E.u(W + 0x20C)


def moves(E, c):
    E.hook[0x821C7C60] = lambda e: 0; E.wr(OUT, bytes(0x40)); E.call(0x821DEF38, hold(E, c, GUN, 1), OUT); E.hook.pop(0x821C7C60); return E.u(HOLD + 0x5B, 1)


def shot(E, c): E.hook[0x825EAB98] = lambda e: 0; r = E.call(0x821E32B0, hold(E, c, GUN, 1), OUT) & 0xFFFFFFFF; E.hook.pop(0x825EAB98); return r


def bullet(E, c):
    E.hook[0x821D9F58] = E.hook[0x821DF490] = lambda e: 0; E.wr(OUT, bytes(0x90)); E.call(0x821C9000, OUT, hold(E, c, GUN, 1), OUT + 0x90); [E.hook.pop(a) for a in (0x821D9F58, 0x821DF490)]; return E.rd(OUT, 0x34).hex()


def sounds(E, c): E.hook[0x821CC8E8] = lambda e: 0; r = E.call(0x821DEE40, hold(E, c, GUN, 1)) & 0xFFFFFFFF; E.hook.pop(0x821CC8E8); return r


def casts(E, c):
    """Does 821D5610 get past its look at the type? It asks for the owner then."""
    seen = []; E.hook[0x8222DC10] = lambda e: seen.append(1) or 0; h = hold(E, c, TECH, 3); E.wr(HOLD + 0x48, b'\1\1' * 4); E.wr(HOLD + 0x5A, b'\3'); E.call(0x821D5610, h, 0); E.hook.pop(0x8222DC10); return len(seen)


def link(E, c): h = hold(E, c, GUN, 1); return caught(E, 0x8227AB08, {30: h, 31: 7, 29: OBJ}, (0x8227DDA8, 0x822797B8))[:3] + (E.u(OBJ + 0x24, 1),)
def stance(E, c): E.wr(0x7010F051, bytes.fromhex(c)[1:2]); E.g[30] = 0; r = []; E.hook[0x822449F0] = lambda e: r.append(e.g[30] & 1) or (_ for _ in ()).throw(Stop()); keep = E.g[1], E.g[30]; E.g[1] = 0x7010F000; run(E, 0x822449DC); E.hook.pop(0x822449F0); E.g[1], E.g[30] = keep; return r[0]


def run(E, at):
    try: E.run(at, 10000)
    except Stop: pass


def room(E, c):
    """8228FC68 and 822AE7E0: does its icon take one place or a one-handed weapon's two?"""
    got = []; E.wr(OUT, bytes(0x100)); E.wr(OUT + 4, bytes.fromhex(c)); E.wr(OBJ, bytes(0x100)); E.hook[0x8228E428] = lambda e: got.append((e.g[4], e.g[5] & 0xFFFF)) or 0; E.call(0x8228FC68, OBJ, OUT); E.hook.pop(0x8228E428)
    E.wr(0x7010F055, bytes.fromhex(c)[1:2]); return got[0], caught(E, 0x822AE87C, {}, (0x822AE898, 0x822AE8A4))[0]


def icon(E, c): a = code(E, c); return E.call(0x822D0F50, a, a + 1, a + 2) & 0xFFFFFFFF, E.call(0x82282990, int(c, 16)) & 0xFFFF
def hand(E, c): E.wr(OBJ, bytes(0x60)); E.wr(OBJ + 0x14, bytes.fromhex(c)); return tuple(E.call(0x821CA410, OBJ, i) & 0xFF for i in (0, 1))


def shown(E, c):
    """821CAF78: a weapon's record filled from its entry; +0 one or two models, the number, the glow."""
    E.wr(OBJ, bytes(0x100)); E.wr(OUT, bytes(0x40)); E.call(0x821CB638, OUT, code(E, c)); E.wr(OBJ + 0x200, bytes(0x20)); E.call(0x821CAF78, OBJ, OUT, OBJ + 0x200, 5); return E.rd(OBJ, 0x94).hex()


def model(E, c): E.wr(OUT, bytes(0x20)); r = f8(E.call(0x821CB638, OUT, code(E, c))); return r, struct.unpack('>hh', E.rd(OUT + 8, 4)), E.rd(OUT + 4, 4).hex()
def made(E, c, kind, side):
    """821DEA20: which of the program's weapon classes is made for it."""
    E.wr(OUT, bytes(0x20)); E.wr(OUT + 4, bytes.fromhex(c)); E.wr(OUT + 0x16, bytes([kind, side])); E.wr(OBJ, bytes(0x90)); E.hook[0x8226A328] = lambda e: OBJ; r = E.call(0x821DEA20, OUT) & 0xFFFFFFFF; E.hook.pop(0x8226A328)
    return (r, E.u(OBJ), E.rd(OBJ + 0x54, 8).hex(), E.rd(OUT, 0x20).hex()) if r else 0


READS = {'is it an item': lambda E, c: f8(E.call(0x823DEE10, code(E, c))), 'has it a row': lambda E, c: f8(E.call(0x823DE898, code(E, c))), 'numbers': lambda E, c: out(E, 0x823E2C20, c, 0x3C), 'row': lambda E, c: E.call(0x823E2D30, ITEMS, code(E, c)) & 0xFFFFFFFF,
         'detail': lambda E, c: out(E, 0x823E1E28, c, 0x18, 1), 'in the hand': lambda E, c: out(E, 0x823E2398, c, 0x10), 'grinds': lambda E, c: E.call(0x823E2DD8, ITEMS, code(E, c)) & 0xFF,
         'stars': lambda E, c: (f8(E.call(0x823E0CC8, ITEMS, OUT + 0x80, code(E, c))), E.u(OUT + 0x80, 1)), 'explanation': lambda E, c: E.call(0x821DA4D8, 0, code(E, c)) & 0xFFFF, 'model': model, 'record': shown, 'hand': hand, 'moves': moves, 'shot': shot, 'bullet': bullet,
         'sounds': sounds, 'casts': casts, 'link window': link, 'rod or wand stance': stance, 'charger': None, 'icon': icon, 'icon room': room,
         'made': lambda E, c: [made(E, c, k, s) for k, s in ((0, 0), (0, 1), (1, 0), (1, 2), (2, 2), (3, 0), (3, 1))]}


def ask(E, name, c):
    if name == 'charger':      # r28 after the clamp
        E.hook[0x82388068] = lambda e: (_ for _ in ()).throw(Stop()); keep = E.g[28]; E.g[28] = int(c[2:4], 16); run(E, 0x82388058); r = E.g[28] & 0xFF; E.g[28] = keep; E.hook.pop(0x82388068); return r
    return READS[name](E, c)


def name(E, c):
    """821C7A60: the maker's text file, group and line it takes an item's name from."""
    got = []; E.hook[0x8226CDA0] = lambda e: got.append(tuple(x & 0xFF for x in e.g[3:6])) or 1; E.hook[0x821BD450] = lambda e: 0; E.call(0x821C7A60, code(E, c)); [E.hook.pop(a) for a in (0x8226CDA0, 0x821BD450)]; f, group, line = got[0]; return {6: 0, 7: 1, 8: 2, 14: 3}[f], group, line      # the makers' places in the text pack


def twelve(g):
    """5: every mag under AOTI's number answers as under today's."""
    left = any(f.name == M.NAMES[0] and f.d[f.root() + 0x51] == 2 for f in g.param)      # filled for the left hand: a T-Mag's hand is 2 there, the wand's it was 1, and nothing else differs
    E, wrong, asked = program(g, 1, 'real', left), 0, 0; maps = P.MAKERS; texts = {f.name: P.text_groups(bytes(f.d)) for f in g.texts['AE']}; entries = len(P.read_afs(g.raw[U.EXPL['AE']])[0])
    for r in load('mag_types.json')['mags']:
        c, o, bad = r['code'], r['old'], []
        def eq(what, x, y):
            nonlocal asked
            asked += 1
            if x != y: bad.append('%s %s, not %s' % (what, x, y))
        if not ask(E, 'is it an item', c) or not ask(E, 'has it a row', c): bad.append('no item')
        for n in ('detail', 'grinds', 'stars', 'sounds', 'casts', 'link window', 'rod or wand stance', 'hand', 'shot'):
            x, y = ask(E, n, c), ask(E, n, o)
            if left and c[2:4] == '1a':
                if n == 'detail': y = (y[0], y[1][:34] + '02' + y[1][36:]) if y[1][34:36] == '01' else 'the wand is not right-handed'
                if n == 'hand': y = ask(E, n, '011b0000')      # the left hand's bone, as an R-Mag's
            eq(n, x, y)
        x, y = ask(E, 'in the hand', c), ask(E, 'in the hand', o); eq('in the hand', (x[0], x[1][:30]), (y[0], y[1][:30])); eq('its number', x[1][30:], c[4:6])
        x, y = ask(E, 'numbers', c), ask(E, 'numbers', o); y = (*y[:1], y[1][:-8] + '02' + y[1][-6:], *y[2:]) if left and c[2:4] == '1a' and len(y) == 2 else (*y[:2], y[2][:-8] + '02' + y[2][-6:]) if left and c[2:4] == '1a' else y; eq('numbers', (x[0], x[1][8:28], x[1][30:]), (y[0], y[1][8:28], y[1][30:]))
        x, y = model(E, c), model(E, o); eq('model', x[:2], y[:2]); eq('moves', moves(E, c), 0x19)
        for job in JOBS:
            for d in (0, 1): eq('class %d' % job, may(E, c, job, d) == 0, bool(int(ask(E, 'detail', o)[1][24:28], 16) >> job & 1))
            eq('class %d, the window' % job, menu(E, c, job) == 0, may(E, c, job, 0) == 0)
        k = (3, 1) if c[2:4] == '1a' else (2, 2); x, y = made(E, c, *k), made(E, o, *k); eq('made', x and x[:3], y and y[:3])
        f, gr, line = name(E, c); eq('name', texts[maps[f]][gr][line].strip(), r['name'])
        e = ask(E, 'explanation', c); eq('text', [g.explain(l, c) for l in U.LANGS] if e == g.entry(c) else e, [g.explain(l, o) for l in U.LANGS]); wrong += bool(bad); print('ok ' if not bad else 'BAD', c, r['name'], 'as', o, 'entry', e, 'model', model(E, c)[1], '; '.join(bad[:5]))
    for t in (0x1A, 0x1B):      # no number of the two types is looked up behind a file's end
        for m in MAKERS:
            for i in range(14):
                c = '01%02x%02x%02x' % (t, i, m); f, gr, line = name(E, c); asked += 2
                if gr >= len(texts[maps[f]]) or line >= len(texts[maps[f]][gr]): wrong += 1; print('BAD', c, 'its name is past the end', f, gr, line)
                if ask(E, 'explanation', c) >= entries: wrong += 1; print('BAD', c, 'its text is past the end')
    print('5. twelve mags under AOTI\'s numbers: %d answers' % asked); return wrong


def object_of(E, mode, at=OBJ, field=None):
    """A weapon object whose own stance (function +54) is this and that notes what else is asked of it."""
    T = at + 0x100; asked = []
    E.wr(at, bytes(0x400)); E.w(at, T)
    for k in range(0, 0x180, 4): E.w(T + k, 0x7F000000 + at % 0x1000000 + k)
    def note(e, k): asked.append((k, e.g[4] & 0xFFFFFFFF, e.g[5] & 0xFFFFFFFF)); return 1
    for k in range(0, 0x180, 4): E.hook[0x7F000000 + at % 0x1000000 + k] = (lambda e: mode) if k == 0x54 else lambda e, k=k: note(e, k)
    return at, asked


def left_hand(g):
    """6: the rows of the left hand against the same program without them."""
    old, new = program(g, 1, 0), program(g, 1, 0, 1); wrong = asked = 0
    def eq(what, x, y):
        nonlocal wrong, asked
        asked += 1
        if x != y: wrong += 1; print('BAD ', what, ':', x, 'not', y)
    # what asks for the stance in hand
    def ask6(E, fn, mode):
        seen = []; E.hook[0x82249DE8] = lambda e: seen.append(e.g[3] & 0xFFFFFFFF) or mode
        inner = {a: (lambda e, a=a: seen.append((hex(a), e.g[4] & 0xFF)) or 0) for a in (0x822387E8, 0x82239840, 0x82233748)}; E.hook.update(inner)
        E.wr(OBJ, bytes(0x800)); got = E.call(fn, OBJ, 0, 0) & 0xFF; [E.hook.pop(a) for a in [0x82249DE8, *inner]]; return got, seen
    for fn in (0x822348F0, 0x82234990, 0x82234A30, 0x82249F50, 0x82249FD0, 0x8224A018, 0x8224A050):
        for mode in range(11): eq('%08X stance %d' % (fn, mode), ask6(new, fn, mode), ask6(old, fn, mode))
        eq('%08X stance 11 as a wand' % fn, ask6(new, fn, 11), ask6(old, fn, 8))
    for fn in (0x82249ED8, 0x82249FA0): eq('%08X, a gun: stance 11 is none' % fn, ask6(new, fn, 11)[0], ask6(old, fn, 8)[0])
    # taking and putting away
    def hold_(E, fn, mode, right, left): E.wr(OBJ, bytes(0x40)); E.w(OBJ + 8, right); E.w(OBJ + 12, left); return E.call(fn, OBJ, mode) & 0xFF, E.u(OBJ + 8), E.u(OBJ + 12)
    for fn in (0x82249BE0, 0x82249C48):
        for mode in range(16):
            for r_, l_ in ((0, 0), (7, 9), (8, 10), (2, 0), (8, 11), (7, 11)):
                x = hold_(new, fn, mode, r_, l_)
                if mode != 11: eq('%08X stance %d over %d+%d' % (fn, mode, r_, l_), x, hold_(old, fn, mode, r_, l_))
                else: y = hold_(old, fn, 10, r_, {11: 10, 10: 9}.get(l_, l_)); eq('%08X stance 11 over %d+%d as a left gun' % (fn, r_, l_), x, (y[0], y[1], {10: 11, 9: 10 if l_ == 10 else 9}.get(y[2], y[2])))
    # a weapon's own stance, from its hand and kind
    def stance(E, hand, kind):
        E.wr(HOLD, bytes(0x90)); E.wr(CODE, bytes(0x40)); E.wr(CODE + 0x16, bytes([kind, hand])); got = {}
        for a, n in ((0x821C83E8, 'a'), (0x821C83F8, 'b'), (0x821C8408, 'stance')): E.hook[a] = lambda e, n=n: got.__setitem__(n, e.g[4] & 0xFF) or 1
        E.hook[0x821C80F0] = lambda e: 0; E.call(0x821DEA60, HOLD, 0, CODE); [E.hook.pop(a) for a in (0x821C83E8, 0x821C83F8, 0x821C8408, 0x821C80F0)]; return got
    for hand in range(5):
        for kind in range(6):
            if (hand, kind) != (2, 3): eq('hand %d kind %d' % (hand, kind), stance(new, hand, kind), stance(old, hand, kind))
    a, b = stance(new, 2, 3), stance(old, 2, 2); eq('a left-handed technic weapon', a, {**b, 'stance': 11}); eq('   none without the rows', stance(old, 2, 3), {})
    # the button of an action
    def button(E, mode, action, hand): o, _ = object_of(E, mode); return E.call(0x821E4B38, o, action, hand) & 0xFFFFFFFF
    for mode in range(11):
        for action in range(6):
            for hand in range(3): eq('stance %d action %d hand %d' % (mode, action, hand), button(new, mode, action, hand), button(old, mode, action, hand))
    eq('a left T-Mag: attack and art', [button(new, 11, a, 1) for a in (2, 3)], [2, 3]); eq('   without the rows: none', [button(old, 11, a, 1) for a in (2, 3)], [4, 4]); eq('   a wand beside it: its own two', [button(new, 8, a, 0) for a in (2, 3)], [0, 1])
    # the word a hit names its weapon by: the button 821E5210 casts with, above the item's id (823ABA90)
    def word(E, mode, action, hand):
        o, _ = object_of(E, mode); cast = []; E.wr(CATCH, bytes(0x40)); E.wr(CATCH + 0x18, b'\x29\x00' * 4); E.hook[0x8239E120] = lambda e: CATCH; E.hook[0x821D5610] = lambda e: cast.append(e.g[4] & 0xFF) or 1
        E.call(0x821E5210, o, action, hand); [E.hook.pop(a) for a in (0x8239E120, 0x821D5610)]
        if not cast: return None
        E.call(0x823ABA90, 0, OUT, 0x7001, cast[0]); return E.u(OUT)
    for mode in range(11):
        for action in (2, 3):
            for hand in (0, 1): eq('the hit\'s word, stance %d action %d hand %d' % (mode, action, hand), word(new, mode, action, hand), word(old, mode, action, hand))
    eq('a left T-Mag\'s hits', [word(new, 11, a, 1) for a in (2, 3)], [0x40007001, 0x60007001]); eq('   a wand\'s', [word(new, 8, a, 0) for a in (2, 3)], [0x7001, 0x20007001])
    # what the stance in hand can do
    def can(E, mode, armed):
        seen = []; o, asked_ = object_of(E, mode); E.wr(OBJ + 0x800, bytes(0x40)); E.w(OBJ + 0x804, WHO); hooks = {0x82249DE8: lambda e: mode, 0x82235D50: lambda e: 1, 0x8222CE60: lambda e: seen.append(('weapon of hand', e.g[4] & 0xFF)) or 5, 0x821C7B58: lambda e: o if armed else 0, 0x82233748: lambda e: 1 if mode in (9, 10, 11) else 0}
        E.hook.update(hooks)
        for a in (0x8224A0B8,): E.hook[a] = lambda e, a=a: seen.append((hex(a), e.g[4] & 0xFF)) or 0
        got = E.call(0x8224A1C0, OBJ + 0x800) & 0xFFFFFFFF; [E.hook.pop(a) for a in [*hooks, 0x8224A0B8]]; return got, seen, asked_
    for armed in (0, 1):
        for mode in range(11): eq('8224A1C0 stance %d armed %d' % (mode, armed), can(new, mode, armed), can(old, mode, armed))
        x, y = can(new, 11, armed), can(old, 8, armed); eq('8224A1C0 a left T-Mag, armed %d' % armed, (x[0], x[1], [q[:2] if q[0] != 0x80 else 0 for q in x[2]]), (y[0], [(n, 1) for n, _ in y[1]], [q[:2] if q[0] != 0x80 else 0 for q in y[2]])); eq('   its hand is the left', {q[2] for q in x[2] if q[0] == 0x84}, {1} if armed else set())
    # the names on the action palette
    for at, end, reg in ((0x82280ECC, 0x82280F04, 31), (0x82287B04, 0x82287B3C, 30)):
        for mode in range(12):
            def names(E): o, asked_ = object_of(E, mode); caught(E, at, {reg: o}, [end]); return [q[:2] for q in asked_]
            eq('%08X stance %d' % (at, mode), names(new), [(0x2C, 3), (0x2C, 2)] if mode == 11 else names(old))
            if mode != 11: eq('   as before', names(new), [(0x2C, 1), (0x2C, 0)])
    # the T-Mags themselves, in a folder filled for the left hand
    if any(f.name == M.NAMES[0] and f.d[f.root() + 0x51] == 2 for f in g.param):
        E = program(g, 1, 'real', 1); H = json.load(open(os.path.join(P.SHEETS, 'mag_types.json'), encoding='utf-8'))['mags']
        for r_ in H:
            x = ask(E, 'in the hand', r_['code']); eq('%s: hand' % r_['name'], ask(E, 'hand', r_['code']), ask(E, 'hand', r_['code'] if r_['code'][2:4] == '1b' else '011b0000'))
    print('6. the left hand: %d answers' % asked); return wrong


def main():
    g = U.Game(sys.argv[1]); filled = all(any(f.name == n for f in g.param) for n in M.NAMES)
    if '--left' in sys.argv: w = left_hand(g); print('all as they should be' if not w else '%d wrong' % w); sys.exit(bool(w))
    if '--mags' in sys.argv: w = twelve(g) if filled else 1; print('all as they should be' if not w else 'wrong, or tools/mag_types.py has not filled this folder'); sys.exit(bool(w))
    old, new = program(g, 0, 0), program(g, 1, 0); own = program(g, 1, 1); wrong = asked = 0; kinds = {}

    def bad(*a):
        nonlocal wrong
        wrong += 1; kinds[a[0]] = kinds.get(a[0], 0) + 1
        if kinds[a[0]] < 6: print('BAD', *a)
    if new.asked != old.asked[:25] + list(M.NAMES) + old.asked[25:] and [n for n in new.asked if n not in M.NAMES] != old.asked: bad('the loader asks for other files')
    a, b = old.rd(ITEMS, 0x200), new.rd(ITEMS, 0x200)
    if a != b: bad('the item tables object differs')
    print('the loader: %d files as before, then %s; the object it fills is the same' % (len(old.asked), ' and '.join(n for n in new.asked if n in M.NAMES)))
    files = int(M.values(load('mag_types.json'))['files_address'], 16); print('their addresses: %s with the files as they are, %s with files of their own' % (new.rd(files, 8).hex(), own.rd(files, 8).hex()))
    codes = ['01%02x%02x%02x' % (t, n, m) for t in range(1, 26) for m in MAKERS for n in NUMBERS]
    for name in READS:
        n = 0; kept = set()
        for c in codes:
            x, y = ask(old, name, c), ask(new, name, c); n += 1; kept.add(str(x))
            if x != y: bad(name, c, x, y)
        z = sum(ask(own, name, c) != ask(old, name, c) for c in codes[::7]) if name not in ('row', 'numbers') else 0
        if z: bad(name, 'with files of their own', z)
        asked += n; print('%-20s %d numbers, %d different answers' % (name, n, len(kept)))      # one answer only would mean the question asks nothing
    real = [c for c in codes if old.call(0x823E2D30, ITEMS, code(old, c)) & 0xFFFFFFFF]; n = yes = 0
    for c in real:
        for job in JOBS:
            for what, f in (('class', lambda E: may(E, c, job, 0)), ('class, with its numbers', lambda E: may(E, c, job, 1)), ('class, the window', lambda E: menu(E, c, job))):
                x, y = f(old), f(new); n += 1; yes += not x
                if x != y: bad(what, c, job, x, y)
    asked += n; print('%-20s %d: %d weapons with a row x 16 classes x 3 ways; %d yes' % ('class', n, len(real), yes))
    print('1. the 25 types: %d answers compared' % asked)

    n = 0
    for m, last in ((0, 14), (1, 14)):
        for i in range(last + 1):
            c, d = '011a%02x%02x' % (i, m), '011c%02x%02x' % (i, m); x, y = model(old, c), model(new, d); n += 1
            if x[:2] != y[:2] or hand(old, c) != hand(new, d): bad('held', c, x, y, hand(old, c), hand(new, d))
    held = []
    for E in (old, new):      # through the two functions that make them
        got = []
        for i in range(3):
            E.wr(OUT, bytes(0x40)); E.hook[0x821CA210] = lambda e: 0; E.wr(OBJ, bytes(0x90)); E.wr(OBJ + 0x34, bytes([0xC, 2, i, 0])); E.call(0x821DCA08, OBJ, OUT); E.hook.pop(0x821CA210); s, p = struct.unpack('>hh', E.rd(OUT + 8, 4)); got.append((s, p, text(E, E.u(0x82746AB0 + 4 * p))))
        for i in range(1, 7):
            seen = []; E.hook.update({0x8222DC10: lambda e: WHO, 0x821BD450: lambda e: 0, 0x823E32F0: lambda e: 1, 0x822334A8: lambda e: 1, 0x821DA438: lambda e: 1, 0x821D9F28: lambda e: 0, 0x821CC770: lambda e: seen.append(struct.unpack('>hh', e.rd((e.g[3] & 0xFFFFFFFF) + 8, 4))) or 0})
            E.wr(OBJ, bytes(0x200)); E.call(0x821DF940, OBJ, i); [E.hook.pop(k) for k in (0x8222DC10, 0x821BD450, 0x823E32F0, 0x822334A8, 0x821DA438, 0x821D9F28, 0x821CC770)]; s, p = seen[0]; got.append((s, p, text(E, E.u(0x82746AB0 + 4 * p))))
        held.append(got)
    if held[0] != held[1] or len({x[0] for x in held[0]}) != 9: bad('held things', held)
    print('2. the program\'s own held things: %d entries and hands the same; %s' % (n, ', '.join('%s %d' % (x[2].split('.')[0], x[0]) for x in held[1])))

    n = 0
    for t in (0x1A, 0x1B):
        for m in MAKERS:
            for i in range(14):      # a type's file has room for 14 numbers a maker
                c = '01%02x%02x%02x' % (t, i, m); like = '01%02x%02x%02x' % (0x19 if t == 0x1A else 0x17, i, m)
                for E, w in ((old, 'before'), (new, 'with the old files')):
                    if ask(E, 'is it an item', c) or ask(E, 'has it a row', c) or ask(E, 'numbers', c)[0] or ask(E, 'row', c): bad(c, 'is taken', w)
                if not ask(own, 'is it an item', c) or not ask(own, 'has it a row', c): bad(c, 'is refused with files of its own')
                for name in ('grinds', 'sounds', 'casts', 'link window', 'rod or wand stance', 'icon room', 'hand', 'shot'):
                    x, y = ask(own, name, c), ask(own, name, like)
                    if name == 'icon room': x, y = (x[0][0], x[1]), (y[0][0], y[1])
                    if x != y: bad(name, c, x, y)
                for name in ('numbers', 'detail', 'in the hand'):
                    if ask(own, name, c) != ask(own, name, like): bad(name, c)
                x, y = ask(own, 'row', c), ask(own, 'row', like); base = own.u(files + 4 * (t - 0x1A)); lb = own.u(ITEMS + (int(like[2:4], 16) + 4) * 4)
                if (x - base if x else 0) != (y - lb if y else 0): bad('row', c, hex(x), hex(y))
                x, y = model(own, c), model(own, like)
                if x[:2] != y[:2] or x[2] != c: bad('model', c, x, y)
                if moves(own, c) != 0x19: bad('moves', c, moves(own, c))
                if t == 0x1B and (bullet(own, c)[0x5C:0x5E] != like[2:4] or own.rd(OUT + 0x34, 4).hex() != c): bad('bullet', c, bullet(own, c))      # a T-Mag fires none
                if ask(own, 'icon', c)[1] != t or ask(own, 'charger', c) != 0x19: bad('icon or charger', c)
                k = (3, 1) if t == 0x1A else (1, 2); mk, ml = made(own, c, *k), made(own, like, *k)
                if not mk or mk[:3] != ml[:3]: bad('made', c, mk, ml)
                if ask(own, 'row', like):
                    for job in JOBS:
                        bits = int(ask(own, 'detail', c)[1][24:28], 16) >> job & 1; want = 0 if bits else -3
                        for r in (may(own, c, job, 0), may(own, c, job, 1), 0 if menu(own, c, job) == 0 else -3):
                            if r != want: bad('class', c, job, r, want)
                n += 1
    print('3. %d numbers of 1A and 1B: refused before and with the files as they are; with files of their own they are items, and count as said' % n)
    n = 0
    for t in range(0x1C, 0x100):
        for c in ('01%02x0000' % t, '01%02x0503' % t):
            n += 1
            for E in (old, new, own):
                if ask(E, 'is it an item', c) or ask(E, 'has it a row', c) or ask(E, 'numbers', c)[0] or ask(E, 'row', c) or any(ask(E, 'made', c)): bad('past 1B', c)
                if may(E, c, 0, 0) >= 0: bad('class past 1B', c)
            if t > 0x1C and model(new, c)[0]: bad('model past 1C', c)
            for name in ('explanation', 'stars'):
                if ask(old, name, c) != ask(new, name, c): bad(name, c)
    print('4. %d numbers past 1B: refused' % n)
    wrong += left_hand(g)
    if filled: wrong += twelve(g)
    print('all as they should be' if not wrong else '%d wrong: %s' % (wrong, kinds)); sys.exit(bool(wrong))


if __name__ == '__main__': main()
