"""The effects of AOTI's weapons (tools/weapon_effects.py) tried with the program's own code (tools/effect_test.py): the weapon's own pack, the loader, the effect manager, the player. added 2026-12-30
For every weapon of the release: a model without the effect shows none; with it the program finds each file, every picture and every shape it names; it is played: one of a blow or a flash comes to its end by itself, one
that is always there doesn't; the room it takes; every request for memory refused from the k-th on: nothing may be read at 0 (the console would stop); its place is AOTI's.
Then: a SEGA weapon that uses the same name keeps its own file, both loaded at once; and a shot counts as one with an effect of its own only when the file is there (game patch row gun-own-effect-there).
usage: python -X utf8 tools/weapon_effects_test.py <release folder> <DATA with the effects in it> [--as-aoti: the blows' files without the end we give them, must fail]"""
import json, os, random, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pc_items as P, unused_weapons as U, unused_numbers as N, effect_test as T, weapon_effects as W      # noqa: E401, E402
ONE = [1. if i % 5 == 0 else 0. for i in range(16)]


def play(raw, glow, secs, room=0x100000, refuse=None, ticks=None):
    """([(nodes, seconds until it is over or None, their first place)] of effect and flash, bytes for the files, the most bytes in use, requests for memory, pictures not found)"""
    E = T.whole(room); n = [0]; real = E.hook[0x82626380]
    def ask(E):
        n[0] += 1; return 0 if refuse is not None and n[0] > refuse else real(E)
    E.hook[0x82626380] = ask; E.hook[T.HOOKS + 0x4000] = ask; r = T.begin(E, T.lay(E, raw), glow); load = room - E.free; out, low = [], E.free
    for i, x in enumerate(r):
        q = T.start(E, x, ONE) if x else None
        if not q: out.append(None); continue
        at = struct.unpack('>16f', E.rd(q[0] + 8, 64)); k, over = 0, None
        while k < (ticks or int(secs[i] * 60)):
            d = T.run(E, q, 6); k += 6; low = min(low, E.free)
            if d == len(q): over = k / 60; break
        out.append((len(q), over, at))
    return out, load, room - low - load, n[0], E.log['tex']


def mark(row, there, slot=1, entry=1, sega=False, glow=65):
    """821C90F8, where a shot is told whether it has an effect of its own"""
    E = T.whole(); G, O, S, F, X = 0xB2000000, 0xB2001000, 0xB2002000, 0xB2003000, 0xB2004000
    if not sega: E.wr(int(row['address'], 16), bytes.fromhex(row['value']))
    for a in (G, O, S, F, X): E.wr(a, bytes(0x300))
    E.w(G + 0x7C, S if slot else 0); E.w(S + 0xC, F if entry else 0); E.w(F, there); E.w(G, O); E.w(O + 0x150, T.HOOKS + 0x6000); E.w(X + 0x31, 0xAA, 1)
    def numbers(E): E.wr(E.g[4] & 0xFFFFFFFF, bytes(0xE) + bytes([glow, 0])); return 1
    def out(E): E.lr = 0xDEAD0000; return 0
    E.hook[T.HOOKS + 0x6000] = numbers; E.hook[0x821C913C] = out; E.g[30], E.g[31], E.g[29], E.g[1], E.g[3] = G, X, 0, 0x7018D000, 1; E.lr = 0xDEAD0000; E.run(0x821C90F8, 1000); return E.u(X + 0x31, 1)


def main():
    folder, data = sys.argv[1:3]; rel = json.load(open(os.path.join(folder, 'weapons.json'), encoding='utf-8'))['weapons']; S = W.spec(); g = U.Game(data); D = U.C.afs_read(g.raw[U.AFS])[0]; R = N.rows(g.param); bad, seen, say = [], {}, print; rel = [w for w in rel if w.get('glow') is not None]
    model = lambda c: D[g.model(c[:4] + '%02x' % R[c][2] + c[6:])[0]]; random.seed(3)
    for w in rel:
        c, r = w['code'], S[w['code']]; raw = model(c); plain = W.over(raw, w['bytes'], True)
        if R[c][1] != r['glow'] or W.holds(raw, w) != 1: bad.append((c, 'is not the release\'s')); continue
        if '--as-aoti' in sys.argv: raw = W.made(plain, {k: v for k, v in r.items() if k != 'end'})
        names = tuple(r['names']); shot = r['shows'] == 'shot and flash'; ends = [r['shows'] == 'with each blow', False] if not shot else [False, True]
        if play(plain, r['glow'], [0, 0])[0] != [None, None]: bad.append((c, 'the plain model shows something'))
        got, load, room, asks, tex = play(raw, r['glow'], [3 if e else 1.5 for e in ends])
        if (got[0] is None) or shot and got[1] is None: bad.append((c, 'a file is not found'))
        if tex: bad.append((c, 'pictures not found: %s' % tex))
        for x, e in zip(got, ends):
            if x and (x[1] is not None) != e: bad.append((c, 'it never ends' if e else 'it ends after %.1f s' % x[1]))
        if names in seen: say('%s %-18s as %s' % (c, w['name'], seen[names])); continue
        seen[names] = w['name']; ks = list(range(asks)) if asks < 60 else sorted(set(range(45)) | set(random.sample(range(asks), 15))); n = 0
        for k in ks:
            try: play(raw, r['glow'], [0, 0], refuse=k, ticks=12)
            except Exception as x: n += 1; bad.append((c, 'memory refused from request %d on: %s' % (k, x)))
        say('%s %-18s %-14s files %5d bytes, each one running %6d; %s; %d of %d ways to run out of memory go well' % (c, w['name'], r['shows'], load, room, ', '.join('over after %.1f s' % x[1] if x[1] else 'goes on' for x in got if x), len(ks) - n, len(ks)), flush=True)
    byname = {}
    for c, b in R.items():
        if b[1] and c not in S and 0 <= g.model(c[:4] + '%02x' % b[2] + c[6:])[0] < len(D): byname.setdefault(b[1], c)
    for gl in sorted({S[w['code']]['glow'] for w in rel}):      # SEGA's weapon with the very number, beside ours
        o = next(w['code'] for w in rel if S[w['code']]['glow'] == gl); c = byname.get(gl)
        if c is None: say('number %d: no weapon of SEGA\'s has it' % gl); continue
        E = T.whole(); a = T.begin(E, T.lay(E, model(c), 0), gl, 0); b = T.begin(E, T.lay(E, model(o), 1), gl, 1); mine = lambda x, k: x and T.BODY + k * 0x400000 <= x < T.BODY + (k + 1) * 0x400000; ok = (not a[0] or mine(a[0], 0)) and mine(b[0], 1) and (not a[1] or mine(a[1], 0)) and (not b[1] or mine(b[1], 1))
        say('number %d: %s %s, %s its own%s' % (gl, (g.text('AE', c) or '').strip(), 'has its own file' if a[0] else 'shows none: its file has another name than SEGA\'s program asks for', S[o]['name'], '' if ok else ' - NO: %r %r' % (a, b)))
        if not ok: bad.append((o, 'shares a file with ' + c))
    row = next((r for r in json.load(open(os.path.join(P.SHEETS, 'game_patch.json'), encoding='utf-8'))['rows'] if r['id'] == 'gun-own-effect-there'), None)
    t = [mark(row, 0xB0001234), mark(row, 0xB0001200), mark(row, 0), mark(row, 5, entry=0), mark(row, 5, slot=0), mark(row, 0, sega=True)]; say('a shot has an effect of its own: file there %d %d, no file %d, no list %d, no weapon %d; SEGA\'s program with no file %d (nothing to be seen)' % tuple(t))
    if t != [1, 1, 0, 0, 0, 1]: bad.append(('821C90F8', 'the mark is wrong'))
    say('%d weapons, %s' % (len(rel), 'all right' if not bad else '%d WRONG' % len(bad))); [say('  ', *b) for b in bad[:30]]; return bool(bad)


if __name__ == '__main__': sys.exit(main())
