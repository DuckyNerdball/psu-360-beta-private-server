"""Effects of their own for AOTI's weapons (added 2026-12-30). A weapon's row says by its second byte (glow number) which effect lies beside its model: 1-35 one of the names at 827175FC (ef_it_rera_<name>.dat), 64 + k one
at 82717690 (ef_it_<name>.dat, for the shot, and with a companion _muzzle or _m for the flash). AOTI's packs have the same kind of file under names of their own, which the beta never asks for. The program finds the file
in the weapon's own pack only (821A5B90, its list of running effects goes by the file's place in memory), so a file can bear a name SEGA's weapons use too: theirs keep theirs.
What changes: the file's name in the pack's list, two or three numbers inside the effect file, one byte of the weapon's row. No byte moves. Which number:
- where the effect sits: the byte table 82016917 (0 Tgen_b, 1 Tgen_a, 4 eff00); AOTI's rule for each weapon (PSUC.exe 89ED40; tools/aoti_weapon_effects.json 'aoti') names one of these, or a node the beta has no name for:
  then the effect's own first node is moved by the way from the one point to the other, as far as it is in the model;
- when: 8201693B, 1 = with each blow (821E26D8), 0 = as long as the weapon is out (821E2828; rods and wands: always, 821E4870).
A blow's effect runs until its own end in the beta; AOTI stops it with the blade's trail (4DB930), so its files have no end. Here they get one (0.3 seconds, a sword's 0.4), as SEGA's own have in the beta (0.1 to 1.7 seconds):
without it one more would stay at every blow.

usage: python -X utf8 tools/weapon_effects.py sheet                         the sheet's rows (glow) and the server's (sheets/item_details.json) from tools/aoti_weapon_effects.json
       python -X utf8 tools/weapon_effects.py release <folder>              the release: weapons.json with what changes and the sums
       python -X utf8 tools/weapon_effects.py check|go|undo <folder> [--data <DATA>] [--locked]"""
import json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pc_items as P, pspi_clothes as C, unused_weapons as U      # noqa: E401, E402
from weapon_motions import ENTRY, HEAD, NAME, ROOM, entries      # noqa: E402

KEPT, NOTE, SHEET = 'Weapon effects backup', 'made.json', os.path.join(HERE, 'aoti_weapon_effects.json')
UNIT = 300      # a second in an effect file


def spec(): return {r['code']: r for r in json.load(open(SHEET, encoding='utf-8'))['rows']}


def tree(d):
    """(place of the first node, how many, the places of those without a parent) of an effect file: {child, next, emitter, bone, start, end, place, turn ...} of 0x40 bytes, the last thing in it."""
    U_ = lambda o: struct.unpack_from('>i', d, o)[0]
    if d[:4] != b'YPD0' or U_(4) != 0x20 or U_(12) != UNIT: raise SystemExit('not an effect file of this kind')
    n = 0x10
    for _ in range(2): t = n + 4 + 4 * U_(n); n = t + 4 + U_(t)
    for _ in range(2):
        c = U_(n); n += 4
        for _ in range(c): n += 8 + U_(n + 4)
    k, n = U_(n), n + 4; top, o = [], 0
    if n + 0x40 * k != len(d): raise SystemExit('an effect file that ends elsewhere')
    while True:
        top.append(n + o); o = U_(n + o + 4)
        if not o: return n, k, top


def changed(d, move=None, end=None, turn=None):
    """The effect file with its first nodes moved (and turned: only where they stand at 0 themselves), and with an end (units of 1/300 s) for every node that has none."""
    out = bytearray(d); first, k, top = tree(d)
    if move:
        for a in top: struct.pack_into('>3f', out, a + 0x18, *[x + y for x, y in zip(struct.unpack_from('>3f', d, a + 0x18), move)])
    if turn:
        for a in top:
            if any(struct.unpack_from('>6f', d, a + 0x18)): raise SystemExit('its first node is turned already')
            struct.pack_into('>3f', out, a + 0x24, *turn)
    if end:
        for i in range(k):
            a = first + 0x40 * i; s, e, again = struct.unpack_from('>i', d, a + 0x10)[0], struct.unpack_from('>i', d, a + 0x14)[0], struct.unpack_from('>i', d, a + 0x34)[0]
            if e > s and not again: continue      # it has an end
            struct.pack_into('>i', out, a + 0x14, max(end, s + 30)); struct.pack_into('>i', out, a + 0x34, 0)
    return bytes(out)


def made(raw, r):
    """The weapon's pack with its effect under the names the program asks for. r: a row of the sheet."""
    q = nbl.part(raw); have = [f['name'] for f in q['files']]; out = bytearray(raw)
    if q['comp'] or q['key'] or not q['be']: raise SystemExit(r['name'] + ': a pack that is not one of ours')
    body = q['hdr'] + (-q['hdr'] % 0x10) if raw.find(bytes(q['body'][:0x40])) < 0 else raw.find(bytes(q['body'][:0x40]))
    for a, b in r['names'].items():
        if have.count(a) != 1 or b in have or len(b) >= ROOM: raise SystemExit('%s: %s cannot become %s' % (r['name'], a, b))
        i = have.index(a); at = HEAD + ENTRY * i + NAME; out[at:at + ROOM] = b.encode().ljust(ROOM, b'\0'); f = q['files'][i]
        if a.endswith('.dat'):
            o, n = body + f['pos'], f['size']; d = bytes(raw[o:o + n])
            if d != bytes(q['body'][f['pos']:f['pos'] + n]): raise SystemExit(r['name'] + ': the effect file is not where the list says')
            out[o:o + n] = changed(d, r.get('move'), r.get('end'), r.get('turn'))
    back = nbl.part(bytes(out))
    if len(out) != len(raw) or [f['name'] for f in back['files']] != [r['names'].get(x, x) for x in have]: raise SystemExit(r['name'] + ': read back wrong')
    for f, g in zip(q['files'], back['files']):
        if not f['name'].endswith('.dat') and q['body'][f['pos']:f['pos'] + f['size']] != back['body'][g['pos']:g['pos'] + g['size']]: raise SystemExit(r['name'] + ': another file changed')
    return bytes(out)


def listed(raw):
    """The names in a pack's list, without unpacking it."""
    n, key = struct.unpack_from('>I', raw, 12)[0], struct.unpack_from('>I', raw, 28)[0]; cipher = nbl.Blew(key, False) if key else None
    return {(cipher.block(b) if cipher else b).split(b'\0')[0].decode('latin1') for b in (raw[HEAD + ENTRY * i + NAME:HEAD + ENTRY * i + NAME + ROOM] for i in range(n))}


def given(code, raw):
    """For tools/unused_weapons.py make: a batch made anew has the effect in its models from the start, as its row then has the number."""
    r = spec().get(code); return made(raw, r) if r else raw


def problems():
    """For tools/preflight.py: the number stands in three places, and all must say the same."""
    out, S = [], spec(); have = {r['code']: r['glow'] for r in U.sheet()['rows']}; equip = {r['item']: r['equip'] for r in U.load('item_details.json') if len(r['equip']) == 32}
    for c, r in S.items():
        if have.get(c) != r['glow']: out.append('unused_weapons.json: %s (%s) has effect %r, tools/aoti_weapon_effects.json says %d: tools/weapon_effects.py sheet' % (c, r['name'], have.get(c), r['glow']))
        if c in equip and int(equip[c][28:30], 16) != r['glow']: out.append('item_details.json: %s (%s) tells the others effect %d instead of %d: tools/weapon_effects.py sheet' % (c, r['name'], int(equip[c][28:30], 16), r['glow']))
    return out


def differing(a, b):
    """[[place, the bytes before, the bytes after]] of two files of one length, for the way there and back"""
    out, i = [], 0
    while i < len(a):
        if a[i] == b[i]: i += 1; continue
        j = i
        while j < len(a) and any(a[k] != b[k] for k in range(j, min(j + 4, len(a)))): j += 1
        out.append([i, a[i:j].hex(), b[i:j].hex()]); i = j
    return out


def release(to):
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    g = U.Game(P.DATA); datas = C.afs_read(g.raw[U.AFS])[0]; out, S = [], spec(); sheet = {r['code']: r for r in U.sheet()['rows']}
    for c, r in S.items():
        if sheet[c].get('batch', 1) == 16 or 'release' in r: continue      # not in the game: their models get it before they come in
        folder = next((os.path.join('E:/PSU backups/unusedweapons-release', b) for b in BATCH_FROM if os.path.exists(os.path.join('E:/PSU backups/unusedweapons-release', b, 'models', 'UW_%s.nbl' % c))), None)
        raw = open(os.path.join(folder, 'models', 'UW_%s.nbl' % c), 'rb').read(); new = made(raw, r)
        out.append({'code': c, 'name': r['name'], 'glow': r['glow'], 'before': C.sha(raw), 'after': C.sha(new), 'size': len(raw), 'bytes': differing(raw, new)})
    os.makedirs(to); json.dump({'version': os.path.basename(to), 'weapons': out}, open(os.path.join(to, 'weapons.json'), 'w', encoding='utf-8'), indent=1); print(len(out), 'weapons in', to)


BATCH_FROM = ('batch12c', 'batch13b')      # the releases these weapons came into the game from


def over(raw, bits, back=False):
    out = bytearray(raw)
    for at, a, b in bits:
        a, b = (bytes.fromhex(b), bytes.fromhex(a)) if back else (bytes.fromhex(a), bytes.fromhex(b))
        if out[at:at + len(a)] != a: raise SystemExit('other bytes at %X' % at)
        out[at:at + len(a)] = b
    return bytes(out)


def holds(raw, w):
    """1: the release's bytes stand in this pack, 0: those from before, None: neither. By the places it changes only: another tool may have changed others since (tools/second_motion.py names motions in some of these packs)."""
    if len(raw) != w['size']: return None
    return next((k for k in (1, 0) if all(raw[at:at + len(b[k]) // 2].hex() == b[k] for at, *b in w['bytes'])), None)


def rows_at(param, codes):
    """{code: (table file, the place of its row)}"""
    out = {}
    for f in param:
        if not f.name.startswith('itemWeaponParam_'): continue
        t, r = int(f.name[16:18]), f.root()
        for c in codes:
            if int(c[2:4], 16) != t: continue
            m, n = int(c[6:], 16) & 0x3F, int(c[4:6], 16); at, k = f.u32(r + 8 + m * 4), f.d[r + 0x18 + m * 0xE + n] if n < 0xE else 0xFF
            if at and k != 0xFF: out[c] = (f, at + k * 0x40)
    return out


def run(what, folder, data, wait, kept, yes, no, first_come):
    """check, go and undo of a release: bytes of some packs in the archive, and a weapon's effect number where the release has one ('glow'). tools/second_motion.py does its own the same way.
    yes, no: what is said of a weapon that has it or not; kept: the folder of the way back; first_come: what to do when a weapon isn't in the game."""
    P.DATA = data; W = json.load(open(os.path.join(folder, 'weapons.json'), encoding='utf-8'))['weapons']; lit = [w for w in W if w.get('glow') is not None]
    path, table, kept = os.path.join(data, U.AFS), os.path.join(data, P.PARAM), os.path.join(data, kept); g = U.Game(data); raw = open(path, 'rb').read(); E = entries(raw); R = rows_at(g.param, [w['code'] for w in W]); say, slot = {}, {}
    for w in W:
        c = w['code']
        if c not in R or (g.text('AE', c) or '').strip() != w['name']: say[c] = 'is not in the game'; continue
        f, at = R[c]; slot[c] = g.model(c[:4] + '%02x' % f.d[at + 2] + c[6:])[0]; o, s = E[slot[c]]; h, b, glow = holds(raw[o:o + s], w), f.d[at + 1], w.get('glow')
        say[c] = yes if h == 1 and glow in (None, b) else no if h == 0 and (glow is None or b == 0) else 'half' if h is not None and b in (0, glow) else 'IS ANOTHER MODEL OR ROW'
    if what == 'check': print('\n'.join('%s %s: %s' % (w['code'], w['name'], say[w['code']]) for w in W)); sys.exit(any(x != yes for x in say.values()))
    bad = {w['name']: say[w['code']] for w in W if say[w['code']] not in (yes, no, 'half')}
    if bad: raise SystemExit('nothing changed: ' + ', '.join('%s %s' % x for x in bad.items()) + ('; ' + first_come if 'is not in the game' in bad.values() else ''))
    if P.game_running() and C.is_game(data): raise SystemExit('close the game first (it reads these files when it starts)')
    note = P.read_json(os.path.join(kept, NOTE), {})
    with U.Locks(data, wait):
        old = open(table, 'rb').read(); out = bytearray(raw); undo = what == 'undo'; new = old
        for w in W:
            o, s = E[slot[w['code']]]
            if holds(raw[o:o + s], w) == undo: out[o:o + s] = over(raw[o:o + s], w['bytes'], undo)
        out = bytes(out)
        if any(holds(out[E[slot[w['code']]][0]:sum(E[slot[w['code']]])], w) != (not undo) for w in W): raise SystemExit('nothing changed: the result is not the release\'s')
        if any(R[w['code']][0].d[R[w['code']][1] + 1] != (0 if undo else w['glow']) for w in lit):
            for w in lit: f, at = R[w['code']]; f.d[at + 1] = 0 if undo else w['glow']
            new = P.pack_nbl(g.param)
        first = os.path.join(kept, P.PARAM)
        if undo and note.get('param_after') == C.sha(old) and os.path.exists(first): new = open(first, 'rb').read()      # nothing else touched the table since: its very bytes
        if out == raw and new == old: print('nothing to do'); return
        if not undo and not note: os.makedirs(kept, exist_ok=True); shutil.copy(table, first); note = {'before': C.sha(raw), 'param': C.sha(old), 'param_after': C.sha(new), 'after': C.sha(out)}; json.dump(note, open(os.path.join(kept, NOTE), 'w'))
        C.write(data, {n: b for n, b, was in ((U.AFS, out, raw), (P.PARAM, new, old)) if b != was}, {U.AFS: raw, P.PARAM: old}); back = open(path, 'rb').read(); now = rows_at(P.read_nbl(table), [w['code'] for w in lit])
        if back != out or any(now[w['code']][0].d[now[w['code']][1] + 1] != (0 if undo else w['glow']) for w in lit): raise SystemExit('read back wrong')
        if undo:
            same = [note.get(k) == C.sha(open(p, 'rb').read()) for k, p in (('before', path), ('param', table))]; print('the very bytes from before' if all(same) else 'these weapons are as before; the files have other changes since'); shutil.rmtree(kept, ignore_errors=True)
        print('written and read back: %d weapons: %s' % (len(W), no if undo else yes))


def main():
    a = sys.argv[1:]; what = a[0] if a else ''
    if what == 'sheet': return sheets()
    if what not in ('release', 'check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    folder = os.path.abspath(a[1]).replace('\\', '/')
    if what == 'release': return release(folder)
    run(what, folder, os.path.abspath(a[a.index('--data') + 1]).replace('\\', '/') if '--data' in a else P.DATA, '--locked' not in a, KEPT, 'effect', 'plain', 'batches 12 and 13 come first')


def sheets():
    """The rows of our two sheets: glow in sheets/unused_weapons.json, and in sheets/item_details.json the byte the server names it to everyone with (equip +0xE)."""
    S = spec(); s = U.sheet(); n = 0
    for r in s['rows']:
        if r['code'] in S and r['glow'] != S[r['code']]['glow']: r['glow'] = S[r['code']]['glow']; n += 1
    U.write_sheet(s); p = os.path.join(P.SHEETS, 'item_details.json'); t = open(p, encoding='utf-8').read(); k = 0
    for c, r in S.items():
        i = t.find('"item": "%s"' % c)
        if i < 0: continue
        j = t.index('"equip": "', i) + 10 + 28; k += t[j:j + 2] != '%02x' % r['glow']; t = t[:j] + '%02x' % r['glow'] + t[j + 2:]
    open(p, 'w', encoding='utf-8', newline='\n').write(t); print(n, 'rows with an effect in unused_weapons.json,', k, 'in item_details.json')


if __name__ == '__main__': main()
