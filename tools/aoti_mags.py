"""What a T-Mag (type 1A) or R-Mag (1B) of tools/aoti_missing.py needs in the game's files beside what every weapon needs (added 2026-12-29). Dev tool, never shipped; used by tools/unused_weapons.py.
The two types stand in the game since tools/mag_types.py with twelve mags; this adds more to its lists and leaves the twelve as they are.
 - a maker's own place for descriptions: the lists of Yohmei and TENORA WORKS begin where GRM's do for these two types, they had no mags. A maker's first mag of a type gives it 14 entries nobody reads;
 - the row: the wands' (R-Mags: the machineguns') of the rank, as the twelve's, with the classes AOTI lets hold a mag of the type and rank;
 - the game folder: dev/Imported Items.json (the server knows an R-Mag by its row there) and the mag table patch made from it (how an R-Mag fires: tools/mag_patch.py)."""
import collections, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

TMAG, RMAG = 0x1A, 0x1B
LIKE, NUMBERS = {TMAG: 25, RMAG: 23}, 14
CLASSES = {TMAG: [0, 0, 2, 0, 3, 3, 0, 0, 3, 0, 0, 4, 0, 0, 4, 4], RMAG: [2, 2, 2, 3, 4, 3, 0, 3, 0, 0, 4, 3, 0, 0, 0, 4]}      # the best rank each class may hold: AOTI's table (items/mags/stage.py AOTI_MAG_RANKS)
is_mag = lambda c: int(c[2:4], 16) in (TMAG, RMAG)


def row_of(r, num):
    import unused_weapons as U
    t, k = U.kind_of(r['code']), {v: k for k, v in U.RANKS.items()}[r['rank']]; row = bytearray(U.weapon_row(r, num.like(LIKE[t], k)))
    row[4:6] = b'\x00\x0a'      # as every mag's of the twelve (a machinegun has 01 there)
    row[0x10:0x12] = struct.pack('>H', sum(1 << j for j in range(15) if CLASSES[t][j] >= k)); return bytes(row)


def lists(): import mag_types as M; return M.LISTS


def groups(g, c):
    """itemCommonInfo (the stars) with the two types' groups for this maker, as tools/mag_types.py makes them."""
    while g.common.get(c) is None and g.common.groups(g.common.entry(c))[2] < RMAG: g.common.add_groups('011b00' + c[6:])


def longer(g, want, own, rep):
    """A name line and a description entry for a weapon numbered past its list's end (0C and 0D: most lists of the beta stop at 0B). The names' list grows by empty lines; a description list can't, others
    begin right behind it: it moves to 14 entries nobody reads, with every text it has. (added 2026-12-29)"""
    import item_explain as X, pc_items as P, unused_weapons as U
    f = P.by_name(g.param, 'itemExplaneIndex')
    for c in sorted(o['code'] for o in want if 'words' in o and (not is_mag(o['code']) or U.W.is_more(o['code']))):
        name, i, line = P.text_place(c); k = P.EXPLAIN_LISTS.index(name)
        for l in U.LANGS:
            t = next(t for t in g.texts[l] if t.name == P.lang_file(name, l)); gs = P.text_groups(bytes(t.d))
            if line >= len(gs[i]): own.setdefault('lines %s %s %d' % (l, name, i), len(gs[i])); gs[i] += [''] * (line + 1 - len(gs[i])); t.d = bytearray(P.text_write(bytes(t.d), gs))
        if g.entry(c) is not None or U.W.is_more(c): continue
        n = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); old, size = g.index.first(k, i), g.index.size(k, i, n); e = window(g, n)
        copy_texts(g, old, e, size)
        for l in U.LANGS:
            for j in range(size, NUMBERS): g.entries[l][e + j] = X.entry_bytes('')
        g.index.set_first(k, i, e); own['texts %d %d' % (k, i)] = [old, e, size]; g.index = X.Index(f, g.orig(g.data)); rep.append('descriptions of %s %s moved to %d-%d, which nobody read' % (U.MAKERS[U.maker_of(c)], U.TYPES[U.kind_of(c)], e, e + NUMBERS - 1))


def reached(g, n):
    """The description entries something reads: every list's, and the records' of the weapons past number 0D."""
    return {g.index.first(k, i) + j for k in range(8) for i in range(g.index.n[k]) for j in range(NUMBERS if k in lists() and i > 24 else min(g.index.size(k, i, n), NUMBERS) if k in lists() else g.index.size(k, i, n))} | {r[2] for r in g.more.values()}


def free_entry(g):
    """One entry nobody reads, from the end: the runs of 14 at the front stay whole for `window`. The arts' old places are left alone, as there."""
    import pc_items as P, unused_weapons as U
    n = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); asked = reached(g, n); orig, n0 = g.orig(g.data); arts = P.EXPLAIN_LISTS.index('ItemAbilityText_AE.bin'); asked |= {orig.first(arts, i) + j for i in range(13, orig.n[arts]) for j in range(orig.size(arts, i, n0))}
    e = next((e for e in range(n - 1, -1, -1) if e not in asked), None)
    if e is None: raise SystemExit('no description entry that nobody reads; nothing changed')
    return e


def copy_texts(g, a, b, n):
    import pc_items as P, unused_weapons as U
    for l in U.LANGS:
        L = P.read_afs(g.raw[U.EXPL[l]])[0]
        for j in range(n): o, s = L[a + j]; g.entries[l][b + j] = g.entries[l].get(a + j) or g.raw[U.EXPL[l]][o:o + s]


def rooms(g, want, own, rep):
    """The own description entries of a maker that had no mag of the type."""
    import item_explain as X, pc_items as P, unused_weapons as U
    L = lists(); f = P.by_name(g.param, 'itemExplaneIndex')
    if any(g.index.n[k] != 27 for k in L): raise SystemExit('the game has no T-Mags and R-Mags as types of their own yet: tools/mag_types.py go first; nothing changed')
    for t, m in sorted({(U.kind_of(o['code']), U.maker_of(o['code'])) for o in want if is_mag(o['code'])}):
        i = t - 1
        if m in (0, 3) or g.index.first(L[m], i) != g.index.first(L[0], i): continue
        n = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); e = window(g, n); g.index.set_first(L[m], i, e); own['texts %d %d' % (L[m], i)] = [g.index.first(L[0], i), e]
        for l in U.LANGS:
            for j in range(NUMBERS): g.entries[l][e + j] = X.entry_bytes('')      # what stood there belonged to nothing any more
        g.index = X.Index(f, g.orig(g.data))
        rep.append('descriptions of %s %s at %d-%d, which nobody read' % (U.MAKERS[m], U.TYPES[t], e, e + NUMBERS - 1))


def window(g, n):
    """The last run of 14 entries that no list reaches and that no other tool counts on (tools/mag_types.py windows, whose rules these are)."""
    import pc_items as P, unused_weapons as U
    asked = reached(g, n); orig, n0 = g.orig(g.data); arts = P.EXPLAIN_LISTS.index('ItemAbilityText_AE.bin')
    asked |= {orig.first(arts, i) + j for i in range(13, orig.n[arts]) for j in range(orig.size(arts, i, n0))}; run, starts = 0, orig.firsts()
    for e in range(n):
        run = 0 if e in asked else run + 1; a = e + 1 - NUMBERS
        if run >= NUMBERS and (a >= n0 or a not in starts or orig.end(a, n0) - a >= NUMBERS): return a
    raise SystemExit('no run of %d description entries that nobody reads; nothing changed' % NUMBERS)


def rooms_out(g, own, rep):
    import item_explain as X, pc_items as P
    f = P.by_name(g.param, 'itemExplaneIndex')
    import unused_weapons as U
    for k, v in own.items():
        w = k.split()
        if w[0] == 'lines':
            t = next(t for t in g.texts[w[1]] if t.name == P.lang_file(w[2], w[1])); gs = P.text_groups(bytes(t.d)); i = int(w[3])
            while len(gs[i]) > v and not gs[i][-1].strip(): gs[i].pop()      # as long as another batch has no name there
            t.d = bytearray(P.text_write(bytes(t.d), gs)); continue
        old, new = v[:2]
        if len(v) == 3:
            n = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); m = P.EXPLAIN_LISTS[int(w[1])]; gs = P.text_groups(bytes(next(t for t in g.texts['AE'] if t.name == P.lang_file(m, 'AE')).d))[int(w[2])]
            if any(x.strip() for x in gs[v[2]:]): continue      # another batch's weapon has its text there
            if g.index.first(int(w[1]), int(w[2])) == new: copy_texts(g, new, old, v[2])
        if g.index.first(int(w[1]), int(w[2])) == new: g.index.set_first(int(w[1]), int(w[2]), old); g.index = X.Index(f, g.orig(g.data)); rep.append('descriptions: list %s group %s where it was' % (w[1], w[2]))


def imported_rows(want):
    """Their rows of dev/Imported Items.json, in the shape tools/mag_types.py gives the twelve's."""
    import pc_items as P, unused_weapons as U
    out = []
    for o in want:
        if not is_mag(o['code']): continue
        r, d = o['sheet'], o['server']; fire = r.get('fire'); extra = {'magFrom': o['code'] + ' (AOTI 360)', **(dict(zip(('magWait', 'magGap', 'magShots', 'magKind'), fire)) if fire else {'magTech': 1})}
        out.append({'item': o['code'], 'name': o['name'], 'category': 'Mags', 'type': 'R-Mags' if fire else 'T-Mags', 'price': r['price'], 'sell': P.sell_of(U.SELL, r['price']), 'from': 'AOTI\'s mag (%s)' % U.TAG, 'detail': d['detail'], 'tail': d['tail'], 'equip': d['equip'],
                    'grindPp': d['grind_pp'], 'grindAtp': d['grind_atp'], 'aoti': o['code'], **extra})
    return out


def game_files(want, game, put_in):
    """(path, bytes) of the game folder's two files as they would be; [] when they are so already, or no mag is among them."""
    import aoti_weapons as A
    add = imported_rows(want); mine = {r['item'] for r in add}
    if not mine or not game: return []
    a, b = os.path.join(game, A.IMPORTED), os.path.join(game, A.MAGS); raw, now = open(a, 'rb').read(), open(b, 'rb').read(); text = raw.decode('utf-8-sig'); rows = json.loads(text); rest = [r for r in rows if r['item'].lower() not in mine]; new = rest + (add if put_in else [])
    made = lambda rs: A.mag_patch(rs, now.decode('utf-8')).encode()
    if [r for r in rows if r['item'].lower() in mine] == (add if put_in else []) and made(rows) == now: return []
    if now not in (made(rows), made(rest), made(rest + add)): raise SystemExit('%s is not what the Item Manager writes from %s; nothing changed' % (A.MAGS, A.IMPORTED))
    if sum('magWait' in r or 'magTech' in r for r in new) > 180: raise SystemExit('the mag table has room for 180; nothing changed')      # itemmanager/MagImport.cs MaxMags
    return [(a, (b'\xef\xbb\xbf' if raw[:3] == b'\xef\xbb\xbf' else b'') + A.rows_text(text, mine, add if put_in else []).encode('utf-8')), (b, made(new))]


def hand_in(o, left):
    """A T-Mag's item for the hand the game's files hold them in (tools/mag_types.py in_hand)."""
    import mag_types as M
    if int(o['code'][2:4], 16) == TMAG: t = bytearray.fromhex(o['server']['tail']); t[M.TAIL_HAND] = 2 if left else 1; o['server']['tail'] = bytes(t).hex()
