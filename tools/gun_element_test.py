"""The game patch gun-own-element beside the game's own 821E38B8 (added 2026-12-29), both run in tools/ppc_emu.py: for every bullet of every gun at every level, and with no bullet, a gun without an element of its own must answer
word for word as before; one with an element answers the bullet's where it has another, the two together where it has the same (2026-12-30), else its own; and then 821DEBB8's window and 821DF3C0's flash get the same. usage: python -X utf8 tools/gun_element_test.py"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, unused_weapons as U, gun_element_patch as G      # noqa: E401, E402
image = open(os.path.expanduser(U.PROGRAM), 'rb').read(); new = G.code(); load = lambda n: json.load(open(os.path.join(HERE, '..', 'sheets', n + '.json'), encoding='utf-8'))
asm = lambda *w: b''.join(struct.pack('>I', v) for v in w); GUN, VT, ROW, LINK, OUT, FN, FLASH = (0x50A00000 + 0x1000 * i for i in range(7)); E = {}
for name in ('old', 'new'):
    e = E[name] = ppc_emu.Emu(None); e.wr(0x82000000, image)
    if name == 'new': e.wr(G.AT, new)
    e.w(GUN, VT); e.w(GUN + 0x7C, FLASH)
    for m, to in ((0x8C, FN), (0x88, FN + 0x20), (0xA0, G.AT)): e.w(VT + m, to)
    e.wr(FN + 0x20, asm(0x3C600000 | LINK >> 16, 0x60630000 | LINK & 0xFFFF, 0x4E800020))


def ask(e, row, level, own):
    give = ROW if row else 0; e.wr(FN, asm(0x3C600000 | give >> 16, 0x60630000 | give & 0xFFFF, 0x4E800020)); e.wr(ROW, (row or bytes(12))); e.wr(LINK, bytes([0x0E, 1, level]))
    e.w(GUN + 0x44, own[0], 1); e.w(GUN + 0x45, own[1], 1); e.w(OUT, 0x55555555); e.w(FLASH + 10, 0x77, 1)
    keep = (0x1111, 0x2222, 0x3333); e.g[29:32] = keep; e.g[1] = 0x7018D000; sp = e.g[1]
    got = e.call(G.AT, GUN, OUT) & 0xFFFFFFFF, e.u(OUT); assert tuple(e.g[29:32]) == keep and e.g[1] == sp
    e.call(0x821DF3C0, GUN); return got + (e.u(FLASH + 10, 1),)


rows = [None] + [bytes.fromhex(t['head']) for r in load('aoti_bullets')['rows'] for t in r['tiers']] + [bytes([0] * 6 + [el, p & 255, g & 255] + [0] * 3) for el in range(8) for p in (0, 1, 60, 126, 127) for g in (0, 1, 3, 20) if el or not p + g]
real = [bytes.fromhex(t['head']) for r in load('aoti_bullets')['rows'] for t in r['tiers']]; G_ = [b for b in real if b[7] > 127 or b[8] > 127 or not b[6] and b[7] + b[8]]; assert not G_, 'bullets the patch leaves out: %s' % G_[:3]
most = max(b[7] + 9 * b[8] for b in real); print('%d real bullets, at most %d percent' % (len(real), most)); assert most <= 50      # so with a gun's 50 never past 100, where the server stops
n = bad = 0
for row in rows:
    for level in range(30 if row else 1):
        old = ask(E['old'], row, level, (0, 0)); n += 1; bad += ask(E['new'], row, level, (0, 0)) != old
        for own in ((1, 5), (2, 49), (6, 50), (2, 50)):
            n += 1; want = (own[0], own[1], own[0]) if not old[0] else (old[0], min(127, old[1] + own[1]), old[2]) if old[0] == own[0] else old; got = ask(E['new'], row, level, own); bad += got != want
            if got != want and bad < 5: print('BAD', row and row.hex(), level, own, 'got', got, 'want', want)
            if ask(E['old'], row, level, own) != old: bad += 1
print('%s: %d answers, %d bytes of the function\'s %d, nothing outside' % ('PASS' if not bad else '%d wrong' % bad, n, len(new), G.END - G.AT)); sys.exit(bool(bad))
