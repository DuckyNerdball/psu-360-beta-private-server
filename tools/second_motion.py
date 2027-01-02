"""The weapons' files for the motion in the blow or shot (added 2026-12-30; the program's side is tools/second_motion_patch.py). The motions lie in the packs already, under AOTI's names; here they get the names the program
asks for: <model>.ynm with u (in use) or e (closing) for the w at its beginning. tools/second_motions.json says which, by AOTI's own table. Also:
- Robopitch Grenade, SEGA's own file: its one motion plays with the shot, once, as in AOTI, not at rest any more; Demolition Comet is closed at rest again, its opening gets AOTI's end back;
- Pretty Baton and Fraulein Rose get their effect (tools/aoti_weapon_effects.json 'second motion'), a byte of their row with it: without the program's side it would show at both ends all the time.
Names in the packs' lists and a few numbers change, no byte moves. It may go in before or after the effects (tools/weapon_effects.py), and either may go out first.

usage: python -X utf8 tools/second_motion.py release <folder>      from the files in the game: weapons.json with every byte before and after
       python -X utf8 tools/second_motion.py check|go|undo <folder> [--data <DATA>] [--locked]"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pc_items as P, pspi_clothes as C, unused_weapons as U, weapon_effects as E      # noqa: E401, E402
from weapon_motions import ENTRY, HEAD, NAME, ROOM      # noqa: E402

LIST, KEPT = os.path.join(HERE, 'second_motions.json'), 'Second motion backup'


def spec(): return {r['code']: r for r in json.load(open(LIST, encoding='utf-8'))['rows']}


def made(raw, r):
    """The weapon's pack with its motions under the names the program asks for."""
    q = nbl.part(raw); have = [f['name'] for f in q['files']]; out = bytearray(raw); cipher = nbl.Blew(q['key'], False) if q['key'] else None
    def turn(b):      # the way into an enciphered list
        o = bytearray(b)
        for i in range(0, len(b), 8): o[i:i + 8] = struct.pack('>II', *cipher.enc(*struct.unpack('>II', b[i:i + 8])))
        return bytes(o)
    for a, b in r['names'].items():
        if have.count(a) != 1 or b in have or len(b) >= ROOM: raise SystemExit('%s: %s cannot become %s' % (r['name'], a, b))
        i = have.index(a); at = HEAD + ENTRY * i + NAME; new = b.encode().ljust(ROOM, b'\0'); out[at:at + ROOM] = turn(new) if cipher else new
    for a, end in r.get('ends', {}).items():
        f = q['files'][have.index(a)]; body = raw.find(bytes(q['body'][:0x40])); o = body + f['pos']; d = bytes(raw[o:o + f['size']])
        if cipher or q['comp'] or d != bytes(q['body'][f['pos']:f['pos'] + f['size']]): raise SystemExit(r['name'] + ': a motion that cannot be written')
        out[o:o + f['size']] = ended(d, f['pos'], end)
    back = nbl.part(bytes(out))
    if len(out) != len(raw) or [f['name'] for f in back['files']] != [r['names'].get(x, x) for x in have] or (back['body'] != q['body']) != bool(r.get('ends')): raise SystemExit(r['name'] + ': read back wrong')
    return bytes(out)


def ended(d, pos, end):
    """A motion with another end, as aoti_missing.ends, but as it lies in a pack: its pointers count from the pack's body (pos: where the file begins there), only the first one from the file."""
    u = lambda a: struct.unpack_from('>I', d, a)[0]; out = bytearray(d); r = u(8); was = struct.unpack_from('>f', d, r + 8)[0]; n, p = u(r + 12), u(r + 16) - pos; struct.pack_into('>f', out, r + 8, end)
    for i in range(n):
        if struct.unpack_from('>f', d, p + i * 0x28 + 16)[0] == was: struct.pack_into('>f', out, p + i * 0x28 + 16, end)
    return bytes(out)


def given(code, raw):
    """For a batch made anew (tools/unused_weapons.py make)."""
    r = spec().get(code); return made(raw, r) if r else raw


def problems():
    """For tools/preflight.py: the sheet, the list and AOTI's own numbers agree."""
    import second_motion_patch as SP
    d = SP.sheet(); out, X = [], E.spec()
    for c, r in spec().items():
        a, t = r['aoti'], int(c[2:4], 16); new = sorted(r['names'].values()); shuts = any(x[0] == 'e' for x in new)
        if any(x[0] not in 'ue' for x in new) or len(set(new)) != len(new): out.append('second_motions.json %s: names %s' % (c, new))
        if shuts and d['close_after'].get(str(t)) != a['delay']: out.append('second_motion.json: type %d closes after %s, AOTI after %s (%s)' % (t, d['close_after'].get(str(t)), a['delay'], c))
    if not d.get('on') and any(r.get('release') == 'second motion' for r in X.values()): out.append('second_motion.json is off, but Pretty Baton and Fraulein Rose have their effect: it would show at both ends all the time (their glow to 0 as well)')
    return out


def release(to):
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    g = U.Game(P.DATA); datas = C.afs_read(g.raw[U.AFS])[0]; out, S = [], spec(); X = {c: r for c, r in E.spec().items() if r.get('release') == 'second motion'}
    for c in sorted({*S, *X}):
        name = (S.get(c) or X[c])['name']; slot = g.model(c[:4] + '%02x' % g.row(c)[2] + c[6:])[0]; raw = datas[slot]; new = raw
        if (g.text('AE', c) or '').strip() != name: raise SystemExit('%s is %r here' % (c, g.text('AE', c)))
        if c in S: new = made(new, S[c])
        if c in X: new = E.made(new, X[c])
        out.append({'code': c, 'name': name, **({'glow': X[c]['glow']} if c in X else {}), 'before': C.sha(raw), 'after': C.sha(new), 'size': len(raw), 'bytes': E.differing(raw, new)})
    os.makedirs(to); json.dump({'version': os.path.basename(to), 'weapons': out}, open(os.path.join(to, 'weapons.json'), 'w', encoding='utf-8'), indent=1); print(len(out), 'weapons in', to)


def main():
    a = sys.argv[1:]; what = a[0] if a else ''
    if what not in ('release', 'check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    folder = os.path.abspath(a[1]).replace('\\', '/')
    if what == 'release': return release(folder)
    E.run(what, folder, os.path.abspath(a[a.index('--data') + 1]).replace('\\', '/') if '--data' in a else P.DATA, '--locked' not in a, KEPT, 'moves in use', 'only at rest', 'batches 12, 13 and 15 come first')


if __name__ == '__main__': main()
