"""The planets behind Clad 6's mission counter: a file of its own, xa_planet_clad6.nbl (added 2026-12-27; the user: 'for pspi theres a planet select screen as well for the mission counter as well').

Portable 2 Infinity has the game's own planet screen (TLobbyCounterDisplayer, the beta's 82394070) behind its mission counter, with Clad 6 where the GUARDIANS Colony stands. The file holds the beta's Parum, Neudaiz,
Moatoob and sky (xa_planet_all.nbl, byte for byte but for where they stand) and Infinity's Clad 6 (center_g of its own xa_planet_all.nbl on the disc). The spaceport's file stays as it is.
The screen's code turns what stands in its four places in its own way, so what stands where is chosen for it: going down the counter's window (Parum, Moatoob, Neudaiz, Clad 6) the ring turns a quarter each time, as in Infinity:
  center_palm  -z, front at 8000: spins node 1, turns node 8 (the haze) to the eye                    Parum, as it is
  center_new   +x, front at C004: spins node 1, turns node 2 to the eye                               Moatoob; its tilt of 20 degrees, which the code gives another place, stands in the file, so that in front it looks as at the spaceport
  center_mot   +z, front at 0:    tilts node 1, spins node 2, turns node 5 to the eye                 Neudaiz, on a node 2 of its own beside the tilted one
  center_g     -x, front at 4000: tilts node 1 by 10 degrees, spins node 2                            Clad 6: node 2 lies along the wheel's axle, so the whole wheel turns on it as Infinity's own motion does (its parts no longer
                                                                                                        turn against each other: this screen plays no motion)
usage: python -X utf8 tools/infinity_counter.py build <the beta's xa_planet_all.nbl> <Infinity's disc image> <new folder>        makes <folder>/build/xa_planet_clad6.nbl
       python -X utf8 tools/infinity_counter.py check | go | undo <that folder> --data <the game's DATA folder>                    puts it in, takes it out again (a file of its own: nothing else is touched)"""
import hashlib, json, math, os, shutil, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pspi_enemies as P                                           # noqa: E402
FILE, SOURCE, KEPT, LIGHT = 'xa_planet_clad6.nbl', 'xa_planet_all.nbl', 'Infinity counter backup', 'clad6_light'
RING, SKY = 600., 1.45      # Infinity's ring is 60 wide and all in it a tenth of the beta's; the sky's plate is made wider, as this counter's camera looks further down (sheets/counter_menu.json scene)


def mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
def tr(a): return [list(r) for r in zip(*a)]
def turn(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return {'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]
def order1(m):      # the angles (65536 a turn) of a node of kind 1xx, y after z after x
    z = math.asin(max(-1, min(1, m[1][0]))); x = math.atan2(-m[1][2], m[1][1]); y = math.atan2(-m[2][0], m[0][0]); return [round(v * 32768 / math.pi) for v in (x, y, z)]
def of_order1(a): x, y, z = (v * 360 / 65536 for v in a); return mul(mul(turn('y', y), turn('z', z)), turn('x', x))
def four(r, t): return [r[0] + [t[0]], r[1] + [t[1]], r[2] + [t[2]], [0, 0, 0, 1]]
def at(m, v): return [sum(m[i][k] * v[k] for k in range(3)) + m[i][3] for i in range(3)]


class Model:
    """A 360 model's bytes with the pointers as places in the file, to change its nodes and where its parts stand."""
    def __init__(s, b, ptrs): s.b, s.ptrs = bytearray(b), sorted(ptrs)
    u = lambda s, o: struct.unpack_from('>I', s.b, o)[0]
    def fs(s, o, n): return struct.unpack_from('>%df' % n, s.b, o)
    def w(s, o, *v): struct.pack_into('>%dI' % len(v), s.b, o, *[x & 0xFFFFFFFF for x in v])
    def wf(s, o, *v): struct.pack_into('>%df' % len(v), s.b, o, *v)
    root = property(lambda s: s.u(8))
    def nodes(s): r = s.root; return [bytes(s.b[s.u(r + 48) + 0x90 * k:s.u(r + 48) + 0x90 * (k + 1)]) for k in range(s.u(r + 40))]
    def parts(s): r = s.root; return [s.u(s.u(r + 60) + 20 * g + 8) + 0x28 * j for g in range(s.u(r + 56)) for j in range(s.u(s.u(r + 60) + 20 * g + 4))]
    def insert(s, size):
        """Room before the points; returns its place."""
        x = s.u(0x14); size = P.up(size, 0x20)
        for p in s.ptrs:
            if s.u(p) >= x: s.w(p, s.u(p) + size)
        s.ptrs = [p + size if p >= x else p for p in s.ptrs]; s.b[x:x] = bytes(size); struct.pack_into('<I', s.b, 4, len(s.b) - 8); return x
    def set_nodes(s, rows, depth):
        r = s.root
        if len(rows) > s.u(r + 40): o = s.insert(0x90 * len(rows)); r = s.root; s.w(r + 48, o)
        o = s.u(r + 48); s.b[o:o + 0x90 * len(rows)] = b''.join(rows); s.w(r + 40, len(rows), depth)
    def move(s, d):
        """Everything's middle; the points themselves stay, their nodes bring them where they belong."""
        for o in [s.root] + s.parts(): s.wf(o, *[a + b for a, b in zip(s.fs(o, 3), d)])


def node(kind, mtx, parent, child, beside, place, angles, back, like=bytes(0x90)):
    """A node's row; back = from the points' places in the file to the node's own (16 numbers, a column a row); like: the row whose last words (its ball and box) it keeps."""
    return P.be(kind) + struct.pack('>4h', mtx, parent, child, beside) + struct.pack('>3f', *place) + P.be(*angles) + struct.pack('>3f', 1, 1, 1) + struct.pack('>16f', *[x for r in tr(back) for x in r]) + like[0x70:0x90]


PLAIN, TURNED, HOLD = 0x1C6, 0x184, 0x1CF      # a node with a place only; with a place and a turning; the root
ONE = four(turn('x', 0), (0, 0, 0))
def back_of(row): return tr([list(struct.unpack_from('>4f', row, 0x30 + 16 * k)) for k in range(4)])


def moatoob(m):
    """On to +x: node 1 tilted for good, haze on node 2, the rings on the planet."""
    n = m.nodes(); d = (RING, 0, 0); k = lambda i: struct.unpack_from('>I', n[i], 0)[0] & 0xFFF000
    t = lambda i: struct.unpack_from('>3f', n[i], 0xC); r5 = struct.unpack_from('>3i', n[5], 0x18)
    rows = [node(HOLD, -1, -1, 1, -1, (0, 0, 0), (0, 0, 0), ONE),
            node(k(2) | TURNED, 0, 0, 3, 2, d, order1(mul(turn('y', -270), mul(turn('x', -20), turn('z', -20)))), back_of(n[2]), n[2]), node(k(5) | TURNED, 3, 0, -1, -1, d, r5, back_of(n[5]), n[5]),
            node(k(3) | PLAIN, 1, 1, -1, 4, t(3), (0, 0, 0), back_of(n[3]), n[3]), node(k(4) | PLAIN, 2, 1, -1, -1, t(4), (0, 0, 0), back_of(n[4]), n[4]), node(PLAIN, -1, -1, -1, -1, (0, 0, 0), (0, 0, 0), ONE)]
    m.set_nodes(rows, 3); to = {2: 1, 3: 3, 4: 4, 5: 2}
    for o in m.parts(): m.w(o + 16, to[m.u(o + 16)])
    m.move((RING, 0, -RING))


def neudaiz(m):
    """On to +z: node 1 is empty (the code tilts it), the planet on node 2, haze on node 5."""
    n = m.nodes(); d = (0, 0, RING); k = lambda i: struct.unpack_from('>I', n[i], 0)[0] & 0xFFF000; r1, r2 = (struct.unpack_from('>3i', n[i], 0x18) for i in (1, 2))
    empty = lambda beside: node(PLAIN, -1, 0, -1, beside, d, (0, 0, 0), ONE)
    r1 = order1(mul(turn('y', 270), of_order1(r1)))      # in front it looks as it does in the beta's place, whose front is three quarters on
    m.set_nodes([node(HOLD, -1, -1, 1, -1, (0, 0, 0), (0, 0, 0), ONE), empty(2), node(k(1) | TURNED, 0, 0, -1, 3, d, r1, back_of(n[1]), n[1]), empty(4), empty(5), node(k(2) | PLAIN, 1, 0, -1, -1, d, r2, back_of(n[2]), n[2])], 2)
    for o in m.parts(): m.w(o + 16, {1: 2, 2: 5}[m.u(o + 16)])
    m.move((-RING, 0, RING))


def sky(m):
    """The four pieces of one picture, wider about their middle."""
    r = m.root; mid = m.fs(r, 3); done = set()
    for k in range(m.u(r + 24)):
        i = m.u(m.u(r + 28) + 8 * k + 4); stride, count, data = m.u(i + 8), m.u(i + 12), m.u(i + 16)
        for v in range(count): o = data + v * stride; p = m.fs(o, 3); m.wf(o, *[mid[j] + (p[j] - mid[j]) * (SKY if j < 2 else 1) for j in range(3)])
    for o in [r] + m.parts(): c = m.fs(o, 4); m.wf(o, *[mid[j] + (c[j] - mid[j]) * (SKY if j < 2 else 1) for j in range(3)], c[3] * SKY)


def clad6(f, names):
    """Infinity's Clad 6 -> .ynj, ten times as large, all on one node that turns about the wheel's axle."""
    b = bytearray(f.d); r = f.root(); n = f.u(r + 48); u = lambda o: struct.unpack_from('<I', b, o)[0]; put = lambda o, v: struct.pack_into('<I', b, o, v & 0xFFFFFFFF)
    held = of_order1(struct.unpack_from('<3i', b, n + 0x90 * 2 + 0x18)); old = struct.unpack_from('<3f', b, n + 0x90 + 0xC); assert u(n + 0x90 * 2) >> 8 & 0xF == 1 and [round(x) for x in old] == [0, 0, 60]
    axle = turn('x', -90); eye = turn('x', -22.5)      # the wheel's axle is its z; the code spins about y. In front it looks at the eye as Infinity turns it (node 1, 08882FC8 with 08E05684)
    stand = mul(mul(tr(mul(turn('y', 90), mul(turn('x', 10), turn('z', 10)))), mul(eye, held)), tr(axle))
    back = four(mul(axle, tr(held)), (0, 0, 0)); back = mul(back, four(turn('x', 0), (0, 0, -RING)))
    rows = [node(HOLD, -1, -1, 1, -1, (0, 0, 0), (0, 0, 0), ONE), node(PLAIN, -1, 0, 2, -1, (-RING, 0, 0), (0, 0, 0), ONE), node(0x600000 | TURNED, 0, 1, -1, -1, (0, 0, 0), order1(stand), back)]
    out = mul(mul(four(mul(turn('x', 10), turn('z', 10)), (-RING, 0, 0)), four(stand, (0, 0, 0))), back)      # where a point of the file (times ten) stands at first: only for the balls round the parts
    for g in range(u(r + 56)):
        for j in range(u(u(r + 60) + 20 * g + 4)): o = u(u(r + 60) + 20 * g + 8) + 0x24 * j; c = struct.unpack_from('<4f', b, o); struct.pack_into('<4f', b, o, *at(out, [10 * x for x in c[:3]]), 10 * c[3]); put(o + 16, 2); put(o + 20, 0)
    c = struct.unpack_from('<4f', b, r); struct.pack_into('<4f', b, r, *at(out, [10 * x for x in c[:3]]), 10 * c[3]); put(r + 40, 3); put(r + 44, 3); put(r + 52, 1)
    read, look, white = P.vertices, P.material, len(names)
    def larger(s, info):
        pts, strips, bones, hn, hc, ht, hw = read(s, info)
        for g in pts: g['p'] = [10 * v for v in g['p']]; ht or g.update(t=[.5, .5])
        return pts, strips, bones, hn, hc, True, hw
    def pictured(s, at): head, layers, tex, how = look(s, at); return head, layers, tex if tex[0] >= 0 else [white], how      # the light lines have only their points' colours; no model of the beta is drawn so: they get an all white picture
    P.vertices, P.material = larger, pictured
    try: d, ptrs = P.model(P.File(bytes(b), 0, []), 'center_g.unj')
    finally: P.vertices, P.material = read, look
    m = Model(d, ptrs); ball = max(math.dist(at(back, [10 * x for x in p]), (0, 0, 0)) for p in points(f)); rows[2] = rows[2][:0x70] + struct.pack('>8f', 0, 0, 0, ball, 0, ball, ball, ball)
    m.set_nodes(rows, 3); r = m.root
    for o in m.parts():      # points with colours of their own: the material says so (+10, as every such model of the beta)
        if m.u(m.u(m.u(r + 28) + 8 * m.u(o + 28) + 4) + 4) & 0x40: i = m.u(m.u(r + 20) + 8 * m.u(o + 24) + 4); m.w(i, m.u(i) | 0x10)
    if any(m.u(m.u(m.u(r + 20) + 8 * m.u(o + 24) + 4)) & 0x10 and not m.u(m.u(m.u(r + 28) + 8 * m.u(o + 28) + 4) + 4) & 0x40 for o in m.parts()): raise SystemExit('a material of points with and without colours')
    return bytes(m.b), m.ptrs


def longer(ynt, name):
    """A picture list with one more name."""
    b, ptrs = ynt; f = P.File(b, 0, []); u = lambda o: struct.unpack_from('>I', b, o)[0]; r = u(8); n, l = u(r), u(r + 4); rows = [(b[l + 20 * k:l + 20 * k + 4], f.s(u(l + 20 * k + 4)), b[l + 20 * k + 8:l + 20 * k + 20]) for k in range(n)]; rows.append((rows[-1][0], name, rows[-1][2]))
    o = P.Out(); o.b += bytes(16 + 20 * len(rows)); at = len(o.b); o.u(len(rows)); o.p(16)
    for k, (kind, name, rest) in enumerate(rows): o.b[16 + 20 * k:36 + 20 * k] = kind + P.be(len(o.b)) + rest; o.ptrs.append(20 + 20 * k); o.b += name.encode() + b'\0'
    o.align(); o.b[:4] = b'NYTL'; struct.pack_into('<I', o.b, 4, len(o.b) - 8); struct.pack_into('>I', o.b, 8, at); return bytes(o.b), sorted(o.ptrs)


def points(f):
    r = f.root(); return [g['p'] for k in range(f.i(r + 24)) for g in P.vertices(f, f.i(f.i(r + 28) + 8 * k + 4))[0]]


def uvr(d, sub):
    """A PSP picture's points (colour table or 16/32 bits, in blocks of 16 bytes by 8 rows), as (r, g, b, a) rows."""
    kind, form = sub[24], sub[25] & 0x7F; w, h = struct.unpack_from('<2H', sub, 28); fmt = {0: 1, 1: 0}.get(kind, kind); cb = 4 if fmt == 3 else 2; idx = 0 if form < 2 else 4 if form < 10 else 8; n = 16 if idx == 4 else 256 if idx == 8 else 0; bpp = idx or cb * 8
    def colour(v):
        if fmt == 3: return tuple(v)
        x = v[0] | v[1] << 8; f = lambda s, b: (x >> s & (1 << b) - 1) * 255 // ((1 << b) - 1)
        return (f(0, 5), f(5, 6), f(11, 5), 255) if fmt == 0 else (f(0, 5), f(5, 5), f(10, 5), 255 * (x >> 15)) if fmt == 1 else (f(0, 4), f(4, 4), f(8, 4), f(12, 4))
    pal = [colour(d[k * cb:k * cb + cb]) for k in range(n)]; o = n * cb; pitch = max(16, w * bpp // 8); out = []
    for y in range(h):
        row = b''.join(d[o + (y // 8 * pitch * 8) + c * 128 + y % 8 * 16:][:16] for c in range(pitch // 16)).ljust(pitch, b'\0')
        out.append([pal[row[x // 2] >> 4 * (x & 1) & 15] if idx == 4 else pal[row[x]] if idx == 8 else colour(row[x * cb:x * cb + cb]) for x in range(w)])
    return out


def disc(path):
    """Infinity's planet file from the disc image: only read as data (tools/quests360.py's reader for the disc's own index)."""
    sys.path.insert(0, os.path.join(os.path.expanduser('~'), 'psu-work', 'pspi')); import quests as Q
    D = Q.Disc(path); src, o, _ = D.lookup(SOURCE); a = D.base[src][0] + o; return bytes(D.m[a:a + Q.N.extent(D.m, a)])


def build(beta, image, folder):
    from PIL import Image
    raw = disc(image); a = nbl.part(raw); F = {f['name']: P.File(a['body'][f['pos']:f['pos'] + f['size']], f['pos'], [x - f['pos'] for x in a['ptrs'][f['ppos'] // 4:(f['ppos'] + f['psize']) // 4]]) for f in a['files']}
    files, key = P.unpack(open(beta, 'rb').read()); B = {f[1]: (f[2], f[3]) for f in files}; new = {}
    for to, frm, how in (('center_palm', 'center_palm', None), ('center_new', 'center_mot', moatoob), ('center_mot', 'center_new', neudaiz), ('space', 'space', sky)):
        m = Model(*B[frm + '.ynj']); how and how(m); new[to] = (bytes(m.b), m.ptrs), B[frm + '.ynt']
    t = P.texture_list(F['center_g.unt']); new['center_g'] = clad6(F['center_g.unj'], P.names_of(F['center_g.unt'])), longer(t, LIGHT + '.xvr')
    out = [P.entry(n + e, *new[n][k]) for n in ('center_g', 'center_mot', 'center_new', 'center_palm', 'space') for k, e in enumerate(('.ynj', '.ynt'))]
    want = []
    for n in new: f = P.File(new[n][1][0], 0, []); r = struct.unpack_from('>I', f.d, 8)[0]; c, l = struct.unpack_from('>2I', f.d, r); want += [f.s(struct.unpack_from('>I', f.d, l + 20 * j + 4)[0]).rsplit('.', 1)[0] for j in range(c)]
    pics = []; tex = nbl.textures(beta); have = {f['name'].rsplit('.', 1)[0]: (bytes(tex['body'][f['pos']:f['pos'] + f['size']]), bytes(f['sub'])) for f in tex['files']}
    with tempfile.TemporaryDirectory() as t:
        open(t + '/x.nbl', 'wb').write(raw); psp = nbl.textures(t + '/x.nbl')
        Image.new('RGBA', (64, 64), (255, 255, 255, 255)).save(t + '/p.png'); have[LIGHT] = P.picture(t + '/p.png')
        for f in psp['files']:
            n = f['name'].rsplit('.', 1)[0]
            if n not in want or n in have: continue
            rows = uvr(bytes(psp['body'][f['pos']:f['pos'] + f['size']]), f['sub']); im = Image.new('RGBA', (len(rows[0]), len(rows))); im.putdata([p for r in rows for p in r]); im.save(t + '/p.png'); have[n] = P.picture(t + '/p.png')
    for n in dict.fromkeys(want): pics.append((n, have[n]))
    d = P.pack(out, pics, key); os.makedirs(os.path.join(folder, 'build'), exist_ok=True); open(os.path.join(folder, 'build', FILE), 'wb').write(d)
    json.dump({'file': FILE, 'sha256': hashlib.sha256(d).hexdigest(), 'size': len(d), 'from': {'beta ' + SOURCE: hashlib.sha256(open(beta, 'rb').read()).hexdigest(), 'Infinity ' + SOURCE: hashlib.sha256(raw).hexdigest()}}, open(os.path.join(folder, 'build', 'made.json'), 'w'), indent=1)
    print(FILE, len(d), 'bytes, unpacked', len(nbl.part(d)['body']), '+', len(nbl.textures(os.path.join(folder, 'build', FILE))['body']), 'pictures', [n for n, _ in pics])


def install(what, folder, data):
    src, to, kept = os.path.join(folder, 'build', FILE), os.path.join(data, FILE), os.path.join(data, KEPT); made = json.load(open(os.path.join(folder, 'build', 'made.json'))); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None
    if not os.path.isfile(os.path.join(data, SOURCE)): raise SystemExit(data + ' is not the game\'s DATA folder')
    if sha(src) != made['sha256']: raise SystemExit(src + ' is not what the build made: nothing done')
    if what == 'check': return print(FILE + (': in, as built' if sha(to) == made['sha256'] else ': another one is in' if sha(to) else ': not in'))
    import pc_items
    if pc_items.game_running(): raise SystemExit('the game is running: close it first')
    def keep(): os.makedirs(kept, exist_ok=True); b = os.path.join(kept, sha(to)[:12] + ' ' + FILE); os.path.isfile(b) or shutil.copy2(to, b)      # one that isn't this build's
    if what == 'go':
        if sha(to) == made['sha256']: return print(FILE + ' is in already')
        if sha(to): keep()
        shutil.copyfile(src, to + '.new'); assert sha(to + '.new') == made['sha256']; os.replace(to + '.new', to); return print(FILE + ' is in')
    if sha(to) is None: return print(FILE + ' is not there')
    if sha(to) != made['sha256']: keep()
    os.remove(to); print(FILE + ' is out again: the counter shows its flat pictures')


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'build': build(*sys.argv[2:])
    elif len(sys.argv) == 5 and sys.argv[1] in ('check', 'go', 'undo') and sys.argv[3] == '--data': install(sys.argv[1], sys.argv[2], sys.argv[4])
    else: raise SystemExit(__doc__)
