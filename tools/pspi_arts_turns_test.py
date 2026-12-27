"""The rows arts-turns-* and arts-parts6-* of sheets/game_patch.json in the game's own code (added 2026-12-26): 821D38B8 (starts an art's effect) and 821D3398 (places it) run in tools/ppc_emu.py, the program as it is
beside the patched one, for every turn, for no turn, for a number past the table, at three places and with every flag. usage: python -X utf8 tools/pspi_arts_turns_test.py [<program>]"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, pspi_arts as G, unused_weapons as U, pc_items as P      # noqa: E401, E402
image = open(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else U.PROGRAM), 'rb').read(); ROWS = json.load(open(os.path.join(P.SHEETS, 'game_patch.json'), encoding='utf-8'))['rows']
PLAYER, OWNER, EVENT, WPN, TABLE, OUT, STUB, MAN = 0x50000000, 0x50010000, 0x50020000, 0x50030000, 0x50040000, 0x50050000, 0x50060000, 0x50070000


def machine(patched, parts6=True):
    E = ppc_emu.Emu(None); E.wr(0x82000000, image)
    for r in ROWS:
        if r['id'].startswith('arts-parts6-') and parts6 or r['id'].startswith('arts-turns-') and patched: E.wr(int(r['address'], 16), bytes.fromhex(r['value'][-8:]) if r['type'] == 'be32' else bytes.fromhex(r['value']))
    # the places' cache says no, a bone's place is a turned and moved matrix, a part's model is its number, a started effect gives its matrix away
    f = lambda *v: struct.pack('>%df' % len(v), *v); c, s = math.cos(.7), math.sin(.7); E.wr(WPN, f(c, -s, 0, 5, s, c, 0, 6, 0, 0, 1, 7, 0, 0, 0, 1))
    E.wr(0x821D3320, bytes.fromhex('386000004E800020')); E.wr(0x821D32C0, bytes.fromhex('4E800020')); E.wr(0x821C7CB0, struct.pack('>4I', 0x3C600000 | WPN >> 16, 0x60630000 | WPN & 0xFFFF, 0x4E800020, 0))
    E.wr(0x8218F1E0, bytes.fromhex('4E800020'))                            # the ground's height: none here
    E.wr(0x821D9550, bytes.fromhex('7CA32B784E800020')); E.wr(0x82709CE8, bytes.fromhex('7CA32B784E800020')) if parts6 else None      # mr r3,r5; blr: the part's number
    E.wr(0x821A5018, struct.pack('>4I', 0x3D600000 | OUT >> 16, 0x908B0000, 0x90AB0004, 0x4E800020))      # lis r11; stw r4,0(r11); stw r5,4(r11); blr: which part, which matrix
    E.wr(OWNER, bytes(0x400)); E.wr(OWNER + 0x54, f(1, 2, 3)); E.w(OWNER + 0x124, 0x2000); return E


def start(E, family, kind, event, place):
    """821D38B8: (part, the matrix it was started with, the record's flags, its number)"""
    E.wr(PLAYER, bytes(0x100)); [E.wr(PLAYER + 0x30 + 16 * i, b'\xff' * 8) for i in range(8)]; E.w(PLAYER + 0xC, family << 8 | kind, 2); E.wr(EVENT, event); E.w(OUT, 0); r = E.call(0x821D38B8, PLAYER, EVENT, place, OWNER, 0) & 0xFFFFFFFF
    m = E.u(OUT + 4); mat = [E.flt(m + 4 * i) for i in range(16)] if m else None; E.wr(TABLE, bytes(64)); E.call(0x821D3398, r, TABLE, OWNER, 0); again = [E.flt(TABLE + 4 * i) for i in range(16)]      # and again, as every tick
    return E.u(OUT), mat, again, E.u(r + 0xA, 1), E.u(r + 0xB, 1)


def turned(m, t):
    x, y, z = (math.radians(v) for v in t); c, s = math.cos, math.sin; mul = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    X = [[1, 0, 0, 0], [0, c(x), -s(x), 0], [0, s(x), c(x), 0], [0, 0, 0, 1]]; Y = [[c(y), 0, s(y), 0], [0, 1, 0, 0], [-s(y), 0, c(y), 0], [0, 0, 0, 1]]; Z = [[c(z), -s(z), 0, 0], [s(z), c(z), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    return [v for r in mul(mul(mul([m[4 * i:4 * i + 4] for i in range(4)], X), Y), Z) for v in r]


old, new, bad, n = machine(False), machine(True), [], 0; near = lambda a, b: all(abs(p - q) < 2e-5 for p, q in zip(a, b))
for place in (0, 1, 7):
    for flags in range(32):
        ev = lambda number, part=0: bytes([part << 5 | flags, number, 0xB, 0xC, 0xD, 0xF]) + bytes(24); base = start(old, 1, 0, ev(0), place)
        for number in range(len(G.TURNS) + 3):
            got = start(new, 1, 0, ev(number), place); want = turned(base[1], G.TURNS[number - 1]) if 0 < number <= len(G.TURNS) else base[1]; n += 1
            if not (near(got[1], want) and near(got[2], want) and got[0] == base[0] and got[3] == flags): bad.append((place, flags, number, got, want))
print('%d starts: turned as asked, flags kept, 0 and numbers past the table as the program has it: %s' % (n, 'ok' if not bad else 'BAD %d %r' % (len(bad), bad[0])))
six = {(r['family'], r['kind']) for r in G.sheet()['rows'] if r.get('six_parts')}; wrong = []
for r in G.sheet()['rows'] + [{'family': 13, 'kind': 1}, {'family': 1, 'kind': 1}]:
    k = r['family'], r['kind']; own = 6 if k in six or k == (13, 1) else 4
    for part in range(own):
        got = start(new, *k, bytes([part << 5, 0]) + bytes(28), 1)
        if got[0] != part or got[1] is None: wrong.append((k, part, got[0]))
print('parts of their own: six for %s, four for the others: %s' % (sorted(six | {(13, 1)}), 'ok' if not wrong else 'BAD %r' % wrong[:3])); print('ALL PASS' if not bad and not wrong else 'BAD'); sys.exit(bool(bad or wrong))
