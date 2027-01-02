"""A weapon model's own motion as the beta plays it (added 2026-12-30: Demolition Comet, whose blades have size 0 until its motion lets them grow). Runs the program's own code (tools/ppc_emu.py): the step that counts
frames and repeats (821FAE10, a weapon in the hand repeats without end: 821CB638) and the one that puts a node where the motion says (825C89F0, 825BA908).
usage: python -X utf8 tools/weapon_motion_test.py <UW_...nbl> [an older one, whose motion must fail]"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, patch_check, ppc_emu      # noqa: E401, E402
F = lambda b, o, n=1: struct.unpack_from('>%df' % n, b, o); U = lambda b, o: struct.unpack_from('>I', b, o)[0]
NODES, MOTION, OUT, STATE, STACK = 0x90000000, 0x91000000, 0x92000000, 0x92001000, 0x93000000


def files(path):
    q = nbl.part(open(path, 'rb').read()); out = {}
    for f in q['files']:
        b = bytearray(q['body'][f['pos']:f['pos'] + f['size']]); P = [p - f['pos'] for p in q['ptrs'] if f['pos'] <= p < f['pos'] + f['size']]
        for p in P: struct.pack_into('>I', b, p, U(b, p) - f['pos'])
        out[f['name']] = (bytes(b), P)
    return out


def machine():
    E = ppc_emu.Emu(None); im = patch_check.image()
    for a in range(0, len(im), 0x1000): E.wr(0x82000000 + a, im[a:a + 0x1000])
    E.hook[0x821FADC8] = lambda E: 1; return E


def load(E, at, b, P):
    d = bytearray(b)
    for p in P: struct.pack_into('>I', d, p, U(d, p) + at)
    E.wr(at, bytes(d)); return at + U(b, 8)


def frames(E, start, end, steps):
    """What frame the player stands at after so many pictures at 30 a second."""
    E.wr(STATE, bytes(0x40)); E.wr(STATE + 0x14, struct.pack('>4f', start, end, end - start, 1.)); E.w(STATE + 0x24, 0xFFFFFFFF); E.wr(STATE + 0x2C, struct.pack('>f', start)); out = []
    for _ in range(steps): E.call(0x821FAE10, STATE, 0, STATE + 0x38, fargs=(1.,)); out.append(E.flt(STATE + 0x2C))
    return out


def node(E, obj, mot, i, frame):
    """(place, size, turn as a quaternion) of node i at that frame of the motion, by the program."""
    b = struct.unpack('>f', E.rd(mot + 4, 4))[0], struct.unpack('>f', E.rd(mot + 8, 4))[0]; E.g[1] = STACK
    if not E.call(0x825C89F0, OUT, E.u(mot), fargs=(*b, frame)): return None      # no frame of it: the resting pose
    E.w(STACK + 0x54, i); E.w(STACK + 0x5C, mot); E.w(STACK + 0x64, 0); E.g[1] = STACK
    E.call(0x825BA908, OUT + 0x100, OUT + 0x104, OUT + 0x108, OUT + 0x10, OUT + 0x20, OUT + 0x30, 0, E.u(obj + 0x30) + i * 0x90, fargs=(frame,)); return struct.unpack('>3f', E.rd(OUT + 0x10, 12)), struct.unpack('>3f', E.rd(OUT + 0x20, 12)), struct.unpack('>4f', E.rd(OUT + 0x30, 16))


if __name__ == '__main__':
    E = machine(); bad = 0
    for p in sys.argv[1:]:
        fs = files(p); print(os.path.basename(p))
        for n, (b, P) in fs.items():
            if not n.endswith('.ynj') or n[:3] not in ('wp_', 'mp_'): continue
            obj = load(E, NODES, b, P); r = U(b, 8); k = U(b, r + 0x28); shut = [i for i in range(k) if min(map(abs, F(b, U(b, r + 0x30) + i * 0x90 + 0x24, 3))) < 1e-3]; m = fs.get(n[:-4] + '.ynm')
            if m is None: print('  %s: no motion the game asks for; %d parts of size 0 stay so' % (n, len(shut))); bad += bool(shut); continue
            mot = load(E, MOTION, *m); s, e = F(m[0], U(m[0], 8) + 4, 2); at = frames(E, s, e, 600); back = sum(y < x for x, y in zip(at, at[1:])); print('  %s: %g to %g; in 20 seconds it starts over %d times' % (n, s, e, back))
            show = [0., 5., 10., 14., 15., 16., 100., 5000., e - 1] if e > 1e5 else [s, (s + e) / 2, e - .01]
            for i in shut: print('    node %d size' % i, ' '.join('%g:%s' % (f, 'rest' if (x := node(E, obj, mot, i, f)) is None else '%.2f' % min(x[1])) for f in show))
            if shut: end = [node(E, obj, mot, i, e - 1) for i in shut]; bad += bool(back) or any(x is None or min(x[1]) < .99 for x in end)
    print('every part has its size, and grows once' if not bad else 'NOT RIGHT'); sys.exit(bool(bad))
