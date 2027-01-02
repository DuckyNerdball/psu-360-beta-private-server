"""The Xbox 360's vector instructions for tools/ppc_emu.py (added 2026-12-30: the game's matrix and skeleton code needs them). ppc_vmx.fit(E) gives them to an Emu; what isn't here still stops with its number.
The 128 registers' form (op 4 loads, 5, 6): D = bits 6-10 + 32 x bits 28-29, A = bits 11-15 + 32 x bit 26 + 64 x bit 21, B = bits 16-20 + 32 x bits 30-31."""
import math, struct
F, I, S, H = struct.Struct('>4f'), struct.Struct('>4I'), struct.Struct('>4i'), struct.Struct('>8H')
MAX = 3.4028234663852886e38


def one(x):
    if x != x: return x
    if abs(x) > MAX: return math.copysign(math.inf, x)
    return x


def pack(v): return F.pack(*(one(x) for x in v))
def div(a): return math.copysign(math.inf, a) if a == 0 else 1. / a
def root(a): return math.inf if a == 0 else math.nan if a < 0 else 1. / math.sqrt(a)


def vmx(E, w, op, pc):
    v, g = E.v, E.g; M = 0xFFFFFFFF; d, a, b = w >> 21 & 31, w >> 16 & 31, w >> 11 & 31; D, A, B = d | (w >> 2 & 3) << 5, a | (w >> 5 & 1) << 5 | (w >> 10 & 1) << 6, b | (w & 3) << 5
    def bad(): raise SystemExit('vmx %08x (op %d, x %d) at %x' % (w, op, w & 0x7FF, pc))
    f, u = lambda r: F.unpack(v[r]), lambda r: I.unpack(v[r]); each = lambda fn, x, y: pack(fn(p, q) for p, q in zip(x, y)); bits = lambda fn, x, y: bytes(fn(p, q) & 255 for p, q in zip(x, y))
    def test(res, x, y, fn, rc):
        t = [fn(p, q) for p, q in zip(x, y)]; v[res] = I.pack(*(M if k else 0 for k in t))
        if rc: E.cr[24:28] = [int(all(t)), 0, int(not any(t)), 0]
    if op == 4:
        x = w & 0x7FF
        if w & 3 == 3 and w & 0x3F not in (43, 47, 35, 39):      # loads and stores of the 128
            x = w & 0x7F3; ea = ((g[a] if a else 0) + g[b]) & M; q = ea & ~15; k = ea & 15
            if x in (195, 707): v[D] = E.rd(q, 16)
            elif x in (451, 963): E.wr(q, v[D])
            elif x == 131: v[D] = E.rd(q, 16)
            elif x == 387: E.wr(ea & ~3, v[D][k & 12:(k & 12) + 4])
            elif x in (1027, 1539): v[D] = E.rd(ea, 16 - k) + bytes(k)
            elif x in (1091, 1603): v[D] = bytes(16 - k) + (E.rd(q, k) if k else b'')
            elif x in (1283, 1795): E.wr(ea, v[D][:16 - k])
            elif x in (1347, 1859): E.wr(q, v[D][16 - k:]) if k else None
            elif x == 3: v[D] = bytes(range(k, k + 16))
            elif x == 67: v[D] = bytes(range(16 - k, 32 - k))
            else: bad()
            return
        if w & 0x30 == 0x10: n = w >> 6 & 15; v[D] = (v[A] + v[B])[n:n + 16]; return
        c = w >> 6 & 31; y = w & 63
        if y == 46: v[d] = pack(p * r + q for p, q, r in zip(f(a), f(b), f(c))); return
        if y == 47: v[d] = pack(q - p * r for p, q, r in zip(f(a), f(b), f(c))); return
        if y == 43: t = v[a] + v[b]; v[d] = bytes(t[k & 31] for k in v[c]); return
        if y == 42: v[d] = bytes(p & ~k & 255 | q & k for p, q, k in zip(v[a], v[b], v[c])); return
        if y == 44: v[d] = (v[a] + v[b])[c & 15:(c & 15) + 16]; return
        sx = a - 32 if a > 15 else a
        if x == 10: v[d] = each(lambda p, q: p + q, f(a), f(b))
        elif x == 74: v[d] = each(lambda p, q: p - q, f(a), f(b))
        elif x == 1034: v[d] = each(max, f(a), f(b))
        elif x == 1098: v[d] = each(min, f(a), f(b))
        elif x == 266: v[d] = pack(map(div, f(b)))
        elif x == 330: v[d] = pack(map(root, f(b)))
        elif x == 1028: v[d] = bits(lambda p, q: p & q, v[a], v[b])
        elif x == 1092: v[d] = bits(lambda p, q: p & ~q, v[a], v[b])
        elif x == 1156: v[d] = bits(lambda p, q: p | q, v[a], v[b])
        elif x == 1220: v[d] = bits(lambda p, q: p ^ q, v[a], v[b])
        elif x == 1284: v[d] = bits(lambda p, q: ~(p | q), v[a], v[b])
        elif x == 908: v[d] = I.pack(*[sx & M] * 4)
        elif x == 844: v[d] = H.pack(*[sx & 0xFFFF] * 8)
        elif x == 780: v[d] = bytes([sx & 255]) * 16
        elif x == 652: v[d] = v[b][4 * (a & 3):4 * (a & 3) + 4] * 4
        elif x == 588: v[d] = v[b][2 * (a & 7):2 * (a & 7) + 2] * 8
        elif x == 524: v[d] = v[b][a & 15:(a & 15) + 1] * 16
        elif x == 140: p, q = v[a], v[b]; v[d] = p[:4] + q[:4] + p[4:8] + q[4:8]
        elif x == 396: p, q = v[a], v[b]; v[d] = p[8:12] + q[8:12] + p[12:] + q[12:]
        elif x == 128: v[d] = I.pack(*((p + q) & M for p, q in zip(u(a), u(b))))
        elif x == 1152: v[d] = I.pack(*((p - q) & M for p, q in zip(u(a), u(b))))
        elif x == 388: v[d] = I.pack(*(p << (q & 31) & M for p, q in zip(u(a), u(b))))
        elif x == 644: v[d] = I.pack(*(p >> (q & 31) for p, q in zip(u(a), u(b))))
        elif x == 900: v[d] = S.pack(*(p >> (q & 31) for p, q in zip(S.unpack(v[a]), u(b))))
        elif x == 260: v[d] = bytes(p << (q & 7) & 255 for p, q in zip(v[a], v[b]))
        elif x == 842: v[d] = pack(p / (1 << a) for p in S.unpack(v[b]))
        elif x == 778: v[d] = pack(p / (1 << a) for p in u(b))
        elif x == 970: v[d] = S.pack(*(max(-2 ** 31, min(2 ** 31 - 1, int(p * (1 << a)))) if p == p else 0 for p in f(b)))
        elif x == 714: v[d] = pack(math.floor(p) for p in f(b))
        elif x == 522: v[d] = pack(round(p) for p in f(b))
        elif x == 586: v[d] = pack(math.trunc(p) for p in f(b))
        elif x & 0x3FF == 198: test(d, f(a), f(b), lambda p, q: p == q, x >> 10)
        elif x & 0x3FF == 454: test(d, f(a), f(b), lambda p, q: p >= q, x >> 10)
        elif x & 0x3FF == 710: test(d, f(a), f(b), lambda p, q: p > q, x >> 10)
        elif x & 0x3FF == 134: test(d, u(a), u(b), lambda p, q: p == q, x >> 10)
        else: bad()
    elif op == 5:
        if not w & 0x210: t = v[A] + v[B]; v[D] = bytes(t[k & 31] for k in v[w >> 6 & 7]); return
        x = w & 0x3D0
        if x == 16: v[D] = each(lambda p, q: p + q, f(A), f(B))
        elif x == 80: v[D] = each(lambda p, q: p - q, f(A), f(B))
        elif x == 144: v[D] = each(lambda p, q: p * q, f(A), f(B))
        elif x == 208: v[D] = pack(p * q + r for p, q, r in zip(f(A), f(B), f(D)))
        elif x == 272: v[D] = pack(p * r + q for p, q, r in zip(f(A), f(B), f(D)))
        elif x == 336: v[D] = pack(r - p * q for p, q, r in zip(f(A), f(B), f(D)))
        elif x == 400: v[D] = pack([sum(p * q for p, q in zip(f(A)[:3], f(B)[:3]))] * 4)
        elif x == 464: v[D] = pack([sum(p * q for p, q in zip(f(A), f(B)))] * 4)
        elif x == 528: v[D] = bits(lambda p, q: p & q, v[A], v[B])
        elif x == 592: v[D] = bits(lambda p, q: p & ~q, v[A], v[B])
        elif x == 656: v[D] = bits(lambda p, q: ~(p | q), v[A], v[B])
        elif x == 720: v[D] = bits(lambda p, q: p | q, v[A], v[B])
        elif x == 784: v[D] = bits(lambda p, q: p ^ q, v[A], v[B])
        elif x == 848: v[D] = bytes(p & ~k & 255 | q & k for p, q, k in zip(v[A], v[B], v[D]))
        else: bad()
    else:
        x, imm = w & 0x7F0, a; si = a - 32 if a > 15 else a
        if w & 0x630 == 0x210: n = a | (w >> 6 & 7) << 5; t = v[B]; v[D] = b''.join(t[4 * (n >> s & 3):4 * (n >> s & 3) + 4] for s in (6, 4, 2, 0)); return
        if w & 0x730 == 0x710: n = w >> 6 & 3; t = (v[B] * 2)[4 * n:4 * n + 16]; k = v[D]; v[D] = b''.join((t if a >> 3 - i & 1 else k)[4 * i:4 * i + 4] for i in range(4)); return
        if x == 2032:      # unpack a packed kind: 0 a colour, 1 two shorts, 3 two half floats, 5 four of them; the game makes its 0 and 1 this way
            t = v[B]; k = a >> 2; half = lambda i: struct.unpack('>e', t[i:i + 2])[0]
            if k == 0: v[D] = I.pack(*(0x3F800000 | t[i] for i in (13, 14, 15, 12)))
            elif k == 1: v[D] = I.pack(*(0x40400000 + struct.unpack('>h', t[i:i + 2])[0] & M for i in (12, 14)), 0, 0x3F800000)
            elif k == 3: v[D] = F.pack(half(12), half(14), 0., 1.)
            elif k == 5: v[D] = F.pack(*map(half, (8, 10, 12, 14)))
            else: bad()
        elif x == 1840: v[D] = v[B][4 * (a & 3):4 * (a & 3) + 4] * 4
        elif x == 1904: v[D] = I.pack(*[si & M] * 4)
        elif x == 1584: v[D] = pack(map(div, f(B)))
        elif x == 1648: v[D] = pack(map(root, f(B)))
        elif x == 816: v[D] = pack(math.floor(p) for p in f(B))
        elif x == 880: v[D] = pack(round(p) for p in f(B))
        elif x == 1008: v[D] = pack(math.trunc(p) for p in f(B))
        elif x == 560: v[D] = S.pack(*(max(-2 ** 31, min(2 ** 31 - 1, int(p * (1 << a)))) if p == p else 0 for p in f(B)))
        elif x == 688: v[D] = pack(p / (1 << a) for p in S.unpack(v[B]))
        elif x == 752: v[D] = pack(p / (1 << a) for p in u(B))
        else:
            x = w & 0x3F0; y = w & 0x390
            if x == 640: v[D] = each(max, f(A), f(B))
            elif x == 704: v[D] = each(min, f(A), f(B))
            elif x == 768: p, q = v[A], v[B]; v[D] = p[:4] + q[:4] + p[4:8] + q[4:8]
            elif x == 832: p, q = v[A], v[B]; v[D] = p[8:12] + q[8:12] + p[12:] + q[12:]
            elif x == 208: v[D] = I.pack(*(p << (q & 31) & M for p, q in zip(u(A), u(B))))
            elif x == 464: v[D] = I.pack(*(p >> (q & 31) for p, q in zip(u(A), u(B))))
            elif y == 0: test(D, f(A), f(B), lambda p, q: p == q, w >> 6 & 1)
            elif y == 128: test(D, f(A), f(B), lambda p, q: p >= q, w >> 6 & 1)
            elif y == 256: test(D, f(A), f(B), lambda p, q: p > q, w >> 6 & 1)
            elif y == 512: test(D, u(A), u(B), lambda p, q: p == q, w >> 6 & 1)
            else: bad()


def fit(E):
    """Gives them to an Emu; also the loads and stores up to and from a boundary of 16 (op 31), which read a missing right half as the left one before."""
    old = E.vls
    def vls(x, rt, ea, w):
        ea &= 0xFFFFFFFF; q, k = ea & ~15, ea & 15
        if x in (519, 775): E.v[rt] = E.rd(ea, 16 - k) + bytes(k)
        elif x in (551, 807): E.v[rt] = bytes(16 - k) + (E.rd(q, k) if k else b'')
        elif x in (647, 903): E.wr(ea, E.v[rt][:16 - k])
        elif x in (679, 935): E.wr(q, E.v[rt][16 - k:]) if k else None
        else: old(x, rt, ea, w)
    E.vls = vls; E.vmx = lambda w, op, pc: vmx(E, w, op, pc); return E
