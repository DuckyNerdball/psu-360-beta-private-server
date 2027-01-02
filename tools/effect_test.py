"""Effect files (YPD0 .dat) read and played by the beta's own code (added 2026-12-30, for the effects AOTI's weapons bring along). tools/ppc_emu.py runs the reader (82623B78: head, names, picture sheets, emitters), then
for every emitter its places for particles (82620398), births (8261E580) and steps (82620540) over its whole life. What the program asks of its drawing side is answered here: pictures by name and size from the weapon's own
pack or the shared packs, chance, sine, camera. Noted for each file: what it asks for that isn't there, kinds of parts the program leaves to a class of its own, picture cells outside their picture, room it takes.
usage: python -X utf8 tools/effect_test.py <pack.nbl> ...     all effects of these packs;   as a module: play(E, bytes, sizes) -> dict"""
import math, os, random, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, patch_check, ppc_emu      # noqa: E401, E402
HOOKS, MANAGER, TABLE, HEAP, FILE, NODE, STATE, ITEMS = 0x8F000000, 0x8E000000, 0x8E001000, 0x90000000, 0xA8000000, 0x8E002000, 0x8E003000, 0x8E004000
READ, ALLOC, FREE = 0x82623B78, 0x82934A50, 0x82934A54
KNOWN = {-2: 'a sound', -9: 'light or shake of a class of its own', -11: 'light or shake of a class of its own'}


def machine():
    E = ppc_emu.Emu(None); im = patch_check.image(); E.log = None
    for a in range(0, len(im), 0x1000): E.wr(0x82000000 + a, im[a:a + 0x1000])
    E.w(MANAGER, TABLE); E.w(MANAGER + 8, 1); E.w(MANAGER + 0xC, 60); hook = {}

    def alloc(E):
        n = (E.g[3] & 0xFFFFFFFF) + 31 & ~31; a = E.heap; E.heap += n; E.log['bytes'] += n; return a
    def place(k, f): hook[k] = f
    def ret(E, x): E.fr[1] = x; return None
    def text(E, a): return E.rd(a, 0x40).split(b'\0')[0].decode('latin1')
    def picture(E):
        n = text(E, E.g[5] & 0xFFFFFFFF) if E.g[5] & 0xFFFFFFFF else ''; E.log['asked'].append(n); s = E.sizes.get(n.rsplit('.', 1)[0].lower()); E.pics.append(s or (64, 64))
        if s is None: E.log['missing'].append(n)
        return 0x70000000 + len(E.pics) * 16
    def size(E): w, h = E.pics[((E.g[4] & 0xFFFFFFFF) - 0x70000000) // 16 - 1]; E.w(E.g[5], w); E.w(E.g[6], h); return 0
    def circle(E): a = E.fr[1]; E.wr(E.g[5], struct.pack('>f', math.sin(a))); E.wr(E.g[6], struct.pack('>f', math.cos(a))); return 0
    def eye(E): E.wr(E.g[4], struct.pack('>16f', *[1. if i % 5 == 0 else 0. for i in range(16)])); return E.g[4]
    def planes(E): E.wr(E.g[4], struct.pack('>f', 1e5)); E.wr(E.g[5], struct.pack('>f', 1e6)); return 0
    def other(E): E.log['kinds'].append(E.g[5]); return 0
    for k in range(0, 0xD0, 4): place(k, lambda E: 0)
    place(0x1C, lambda E: ret(E, random.random())); place(0x24, circle); place(0x4C, eye); place(0x5C, picture); place(0x68, size); place(0x70, lambda E: 0x71000000); place(0x74, lambda E: 0x71000000); place(0xB8, other); place(0xBC, other); place(0xC0, planes); place(0x80, lambda E: 0x72000000)
    for k, f in hook.items(): E.w(TABLE + k, HOOKS + k * 4); E.hook[HOOKS + k * 4] = f
    E.w(ALLOC, HOOKS + 0x4000); E.w(FREE, HOOKS + 0x4004); E.hook[HOOKS + 0x4000] = alloc; E.hook[HOOKS + 0x4004] = lambda E: 0; return E


def walk(d):
    """(names of bones, of pictures, sheets, emitters): {kind, place, length}"""
    U = lambda o: struct.unpack_from('>i', d, o)[0]; n, names = 0x10, []
    for _ in range(2): t = n + 4 + 4 * U(n); q = t + 4; names.append([d[q + U(n + 4 + 4 * i):d.index(b'\0', q + U(n + 4 + 4 * i))].decode('latin1') for i in range(U(n))]); n = q + U(t)
    L = []
    for _ in range(2):
        c, l = U(n), []; n += 4
        for _ in range(c): l.append((U(n), n + 8, U(n + 4))); n += 8 + U(n + 4)
        L.append(l)
    return (*names, *L)


def play(E, d, sizes, steps=12):
    E.heap = HEAP; E.sizes = sizes; E.pics = []; E.log = log = dict(bytes=0, asked=[], missing=[], kinds=[], odd=[], room=0, most=0); random.seed(1); U = lambda o: struct.unpack_from('>i', d, o)[0]; F = lambda o: struct.unpack_from('>f', d, o)[0]
    if d[:4] != b'YPD0' or len(d) % 4: log['odd'].append('not an effect'); return log
    E.wr(FILE, d); obj = E.heap; E.heap += 0x60; r = E.call(READ, obj, MANAGER, FILE, 0, 0) & 0xFFFFFFFF; _, pics, sheets, emit = walk(d)
    if E.u(obj + 0x44) != len(sheets) or E.u(obj + 0x48) != len(emit) or r != obj: log['odd'].append('the reader made %d of %d sheets, %d of %d emitters' % (E.u(obj + 0x44), len(sheets), E.u(obj + 0x48), len(emit)))
    end = E.u(obj + 0x2C) - FILE + 0x40 * E.u(obj + 0x28)      # the tree: 0x40 bytes a node
    if end != len(d): log['odd'].append('it ends at %X, the file at %X' % (end, len(d)))
    used = {}
    for i, (kind, o, n) in enumerate(emit):
        if kind == 0:
            for q in [U(o + 0x20)] + [U(o + 0xB8 + 0x7C * k + 0x74) for k in range(U(o + 0x9C)) if U(o + 0xB8 + 0x7C * k) == 13]: used.setdefault(U(o + 0x1C), set()).add(q)
    for i, (kind, o, n) in enumerate(sheets):
        if kind: continue
        c, m = U(o + 4), U(o + 8); w, h = sizes.get(pics[U(o)].rsplit('.', 1)[0].lower(), (0, 0))
        for j in range(m):
            a, b = U(o + 12 + 16 * j), U(o + 16 + 16 * j)
            if j in used.get(i, ()) and w and c > 0 and b >= (w // c) * (h // c): log['odd'].append('cell %d of %s (%d x %d, cells of %d)' % (b, pics[U(o)], w, h, c))
    log['load'] = log['bytes']
    for i, (kind, o, n) in enumerate(emit):
        e = E.u(E.u(obj + 0x24) + i * 4)
        if kind: continue
        before = log['bytes']; vt = E.u(e); st = E.call(E.u(vt + 4), e) & 0xFFFFFFFF; log['room'] += log['bytes'] - before; cap = E.u(e + 0x28); log['most'] += cap; E.wr(NODE, bytes(0x140))
        E.wr(NODE + 0x48, struct.pack('>16f', *[1. if k % 5 == 0 else 0. for k in range(16)])); E.wr(NODE + 0x11C, struct.pack('>f', 1.)); E.w(NODE + 0x104, 1000000); E.wr(STATE, struct.pack('>6I', NODE, 0, st, 0, 0, 0)); life = F(o + 0x8C) + F(o + 0x90)
        dt = max(1, int(life * 60 * 1.5 / steps)); seen = 0
        for s in range(steps if cap <= 40 else max(3, steps * 40 // cap)):
            E.w(STATE + 0x10, dt); E.w(STATE + 0x14, dt); E.call(E.u(vt + 0x14), e, STATE, limit=60000000); c = E.u(st + 4); seen = max(seen, c)
            if c > cap: log['odd'].append('emitter %d: %d particles, room for %d' % (i, c, cap)); break
            P = [struct.unpack('>3f', E.rd(E.u(st + 8) + k * 0x110 + 0xB0, 12)) for k in range(c)]
            if any(not all(map(math.isfinite, p)) or max(map(abs, p)) > 1e5 for p in P): log['odd'].append('emitter %d: a particle flies off' % i); break
        log.setdefault('seen', []).append(seen)
    return log


# ---------------------------------------------------------------- the whole way: the weapon's own pack, the program's own loader (821CA090, 821CA118 -> 821A5B90) and its own manager (table 8201329C)

PACK, ROWS, NAMES, THINGS, TYPE, BODY, SLOT, MAT, TASK, LOOK = 0xB0000000, 0xB0001000, 0xB0010000, 0xB0020000, 0xB0030000, 0xB1000000, 0xB0040000, 0xB0041000, 0xB0042000, HOOKS + 0x5000
OWNER, HEAPS = 0xB0050000, 0x828F7C1C


def whole(room=0x100000):
    """The program with its real effect manager; room: how many bytes its memory for effects has (821A6650: 1 MB; AOTI's program 2 MB). Pictures, sound and the screen are left out."""
    E = ppc_emu.Emu(None); im = patch_check.image(); E.log = dict(bytes=0, most=0, no=0, odd=[], tex=[]); E.free = room; E.size = {}
    for a in range(0, len(im), 0x1000): E.wr(0x82000000 + a, im[a:a + 0x1000])
    for a in range(0x828E0000, 0x82940000, 0x1000): E.wr(a, bytes(0x1000)) if a - 0x82000000 >= len(im) else None

    def alloc(E):
        n = ((E.g[3] & 0xFFFFFFFF) + 7 & ~7) + 8
        if n > E.free: E.log['no'] += 1; return 0
        a = E.heap; E.heap += n + 15 & ~15; E.free -= n; E.size[a] = n; E.log['bytes'] += n; E.wr(a, bytes(n)); return a
    def free(E): E.free += E.size.pop(E.g[3] & 0xFFFFFFFF, 0); return 0
    def find(E):
        i = ((E.g[3] & 0xFFFFFFFF) - THINGS) // 0x10; n, at, raw = E.files[i]; r = E.u(at + 8); return at if raw else r if r >= BODY else at + r
    def pictures(E):      # the list of a .ynt: names from the file, sizes from the pack or the shared packs
        lst, ynt = E.g[3] & 0xFFFFFFFF, E.g[4] & 0xFFFFFFFF; at = E.u(lst + 4)
        for i in range(E.u(ynt)):
            p = E.u(E.u(ynt + 4) + i * 0x14 + 4); n = E.rd(p, 0x40).split(b'\0')[0].decode('latin1'); s = E.sizes.get(n.rsplit('.', 1)[0].lower())
            if s is None: E.log['tex'].append(n)
            E.w(at + i * 0x60 + 0x1C, (s or (64, 64))[0], 2); E.w(at + i * 0x60 + 0x1E, (s or (64, 64))[1], 2)
        return 0
    def task(E): E.wr(TASK, bytes(0xC0)); return TASK
    def fill(E):
        n, v = E.g[5] & 0xFFFFFFFF, E.g[4] & 0xFF
        for i in range(0, n, 0x1000): E.wr((E.g[3] & 0xFFFFFFFF) + i, bytes([v]) * min(0x1000, n - i))
        return E.g[3]
    for a in (0x823ED748, 0x8263A600, 0x825EB400): E.hook[a] = fill
    def copy(E): E.wr(E.g[3] & 0xFFFFFFFF, E.rd(E.g[4] & 0xFFFFFFFF, E.g[5] & 0xFFFFFFFF)); return E.g[3]
    E.hook[0x823EDF68] = copy; E.wr(0x828E8248, struct.pack('>16f', *[1. if i % 5 == 0 else 0. for i in range(16)]))
    E.w(ALLOC, HOOKS + 0x4000); E.w(FREE, HOOKS + 0x4004); E.hook[HOOKS + 0x4000] = alloc; E.hook[HOOKS + 0x4004] = free; E.hook[0x82626380] = alloc; E.hook[0x826263A8] = free; E.hook[LOOK] = find
    E.hook[0x825F0568] = pictures; E.hook[0x821AFF70] = task
    for a in (0x822D93C0, 0x822D93D8, 0x822D93E8, 0x821B52F8, 0x821A53E8, 0x821B33A8, 0x825F0598, 0x821B0600, 0x825BE808): E.hook[a] = lambda E: OWNER
    E.hook[0x821B52F8] = E.hook[0x821A53E8] = lambda E: 0; E.wr(OWNER, bytes(0x100)); E.wr(TYPE, struct.pack('>4I', *[LOOK] * 4)); E.w(0x828E8458, 0x3F800000)
    for k in range(5): E.w(0x828E8458 + 4 * k, 0x3F800000)
    def eye(E): E.wr(E.g[4] & 0xFFFFFFFF, struct.pack('>16f', *[1. if i % 5 == 0 else 0. for i in range(16)])); return 0
    def planes(E): E.wr(E.g[4] & 0xFFFFFFFF, struct.pack('>f', 1e5)); E.wr(E.g[5] & 0xFFFFFFFF, struct.pack('>f', 1e6)); return 0
    E.hook[0x8263AA80] = lambda E: random.randrange(0x8000); E.hook[0x821AF138] = eye; E.hook[0x821B0510] = planes; random.seed(1); page = E.page
    def guarded(p):
        if not p: raise MemoryError('the program reads at 0 (pc %X)' % E.pc)      # nothing lies there on the console
        return page(p)
    E.page = guarded; E.wr(MANAGER + 0x800, bytes(0x40)); E.call(0x821AEC50, MANAGER + 0x800, 300, 60); E.wr(OWNER + 0x80, struct.pack('>4I', MANAGER + 0x800, 0, OWNER, 0)); E.w(HEAPS, OWNER + 0x80); E.w(MANAGER + 0x808, 5); E.w(MANAGER + 0x80C, 60); E.heap = HEAP; return E


def lay(E, raw, k=0):
    """A weapon's pack where the program would have it: k = its place in memory"""
    q = nbl.part(raw); at, pk = BODY + k * 0x400000, PACK + k * 0x100000; b = bytearray(q['body'])
    for p in q['ptrs']: struct.pack_into('>I', b, p, struct.unpack_from('>I', b, p)[0] + at)
    E.wr(at, bytes(b)); E.wr(pk, bytes(0x100)); t = pk + NAMES - PACK; rows, things = pk + ROWS - PACK, THINGS + k * 0x1000
    E.files = getattr(E, 'files', []) + [None] * (0x100 * (k + 1) - len(getattr(E, 'files', [])))
    for i, f in enumerate(q['files']):
        E.wr(t, f['name'].encode() + b'\0'); E.wr(rows + i * 0x14, bytes(0x14)); E.w(rows + i * 0x14, things + i * 0x10); E.w(rows + i * 0x14 + 0x10, t - pk - NAMES + PACK + 1, 2); E.w(things + i * 0x10, TYPE); t += len(f['name']) + 1
        E.files[k * 0x100 + i] = (f['name'], at + f['pos'], f['name'].endswith('.dat'))
    E.w(pk + 0x5C, rows); E.w(pk + 0x60, pk + NAMES - PACK - 1); E.w(pk + 0x70, len(q['files'])); E.sizes = {**getattr(E, 'sizes', {}), **shared(), **sizes_of(raw)}; return pk


def begin(E, pack, glow, k=0):
    """What a weapon of this number has by the program's own loader: [its effect, the flash], 0 = none"""
    s = SLOT + k * 0x20; E.wr(s, bytes(0x20)); E.w(s + 8, pack)
    if glow >= 0x40: E.call(0x821CA118, s, glow - 0x40, limit=9000000)
    elif glow: E.call(0x821CA090, s, E.u(0x82717600 + glow * 4 - 4), 0, limit=9000000)
    return E.u(s), E.u(s + 4)


def start(E, eff, matrix, seconds=0., wait=1):
    """One more of this effect, as 821A5018 starts it: its nodes [(object, its matrix)]; played on for so long. None = nothing could start."""
    E.wr(MAT, struct.pack('>16f', *matrix)); it = E.u(OWNER + 0x84); nodes = []
    while it and E.u(it + 4) != eff: it = E.u(it + 0x10)
    if not it: return None
    real = E.hook.get(0x821AFF70); at = [TASK]
    def task(E): a = at[0]; at[0] += 0xC0; E.wr(a, bytes(0xC0)); E.w(a + 0x20, E.g[6]); nodes.append(E.g[6] & 0xFFFFFFFF); return a
    E.hook[0x821AFF70] = task; E.wr(TASK - 0x100, bytes(0xC0)); E.call(0x82624210, E.u(it), TASK - 0x100, MAT, 0, 0, limit=9000000); E.hook[0x821AFF70] = real; return nodes


STEP, DONE = 0x8261CD08, 0x8261C7E8


def run(E, nodes, ticks):
    """The nodes moved on by so many 1/60 s. -> how many of them are over"""
    for _ in range(ticks):
        for n in nodes: E.w(n + 0xF8, 1); E.call(STEP, n, 0, limit=90000000)
    return sum(bool(E.call(DONE, n) & 0xFF) for n in nodes)


def shared(cache={}):
    if not cache:
        import pc_items as P
        for n in ('ga_tbl.nbl', 'ga_ParticleCommonGa.nbl', 'su_ParticleCommonSu.nbl'): cache.update(sizes_of(open(os.path.join(P.DATA, n), 'rb').read()))
    return cache


def sizes_of(raw):
    """{picture: (width, height)} of a pack"""
    q = nbl.part(raw); t = raw.find(b'TMLB', 0x30); out = {}
    if t < 0: return out
    p = nbl.part(raw, t, q['key'], False)
    for f in p['files']:
        g = f['sub'].find(b'PVRT')
        if g >= 0: out[f['name'].rsplit('.', 1)[0].lower()] = struct.unpack('<HH', f['sub'][g + 12:g + 16])
    return out


def effects(raw): q = nbl.part(raw); return {f['name']: bytes(q['body'][f['pos']:f['pos'] + f['size']]) for f in q['files'] if f['name'].endswith('.dat')}


if __name__ == '__main__':
    E = machine()
    for p in sys.argv[1:]:
        raw = open(p, 'rb').read(); own = {**shared(), **sizes_of(raw)}
        for n, d in effects(raw).items(): print(os.path.basename(p), n, play(E, d, own))
