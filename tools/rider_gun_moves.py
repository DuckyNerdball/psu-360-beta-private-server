"""Our aiming moves for the airboard, nine for the handgun and nine for the machinegun, into the game's files and out again (added 2026-12-28; sheets/rider_gun_moves.json holds them, tools/rider_gun_patch.py plays them). Dev tool, never shipped.
usage: python -X utf8 tools/rider_gun_moves.py check | go | undo [--data <DATA folder>]      close the game first; go adds what is missing, also beside an earlier go; the files go to friends the usual way (sheets/content_share.json has all three)
xf_PlyMotActDat.afs, entry 40 (the riding moves): files pm40C_l_nm_00_ride_ab_sh0 to sh4 and mg0 to mg4, and since 2026-12-30 sh5 to sh8 and mg5 to mg8 (120 and 90 to the right, 90 and 120 to the left); ga_tbl.nbl and ga_PlyCommon.nbl, MotTbl_40_VEHICLE_C.ynr: the rows 12 to 20 and 24 to 32, and 45 to 49 as before, which hold no move of Sega's. Everything else stays byte for byte.
A row plays its move once (first byte of +14, as row 20 and 21 of the handgun's table), a move is laid out as the game's own .ynm with turns of 16 bits (type 3812). Without them the shot works the same, the arm only stays down."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import aoti_arts as A, pc_items as P, pspi_clothes as C, pspi_enemies as E      # noqa: E401, E402
MOVES, PACKS, TABLE, ENTRY = 'xf_PlyMotActDat.afs', ('ga_tbl.nbl', 'ga_PlyCommon.nbl'), 'MotTbl_40_VEHICLE_C.ynr', 'xf_PlyMotActDat_40'
KEPT = os.path.join('Rider gun backup', 'made.json')
def sheet(): return json.load(open(os.path.join(P.SHEETS, 'rider_gun_moves.json'), encoding='utf-8'))


def ynm(move, bones, end):
    """(the file, its pointer places), as pspi_arts.move lays them out"""
    o, ptrs, tracks = bytearray(b'NYMO' + bytes(12)), [], []
    for n, keys in sorted(move['keys'].items(), key=lambda x: bones[x[0]]):
        tracks.append((bones[n], keys[0][0], keys[-1][0], len(keys), len(o)))
        for k in keys: o += struct.pack('>4H', *k)
    o += bytes(-len(o) % 4); first = len(o)
    for b, a, z, n, at in tracks: o += struct.pack('>3I4f2I', 0x3812, 0x20200, b, 0, end, a, z, n, 8); ptrs.append(len(o)); o += struct.pack('>I', at)
    root = len(o); o += struct.pack('>I2fI', 0x10001, 0, end, len(tracks)); ptrs.append(len(o)); o += struct.pack('>If', first, 30) + bytes(8); struct.pack_into('<I', o, 4, len(o) - 8); struct.pack_into('>I', o, 8, root); return bytes(o), ptrs


def row(m): return struct.pack('>I4f', E.mhash(m['name'] + '.ynm'), -1, -1, 1, 1) + bytes.fromhex('01ff0000') + m['name'].encode().ljust(0x20, b'\0') + bytes(8)


def main():
    a = sys.argv[1:]; data = os.path.abspath(a[a.index('--data') + 1]) if '--data' in a else P.DATA; what = a[0] if a else ''
    if what not in ('check', 'go', 'undo'): raise SystemExit(__doc__)
    if what != 'check' and P.game_running() and os.path.abspath(data) == os.path.abspath(P.DATA): raise SystemExit('the game is running: close it first')
    s = sheet(); files = {m['name'] + '.ynm': ynm(m, s['bones'], s['frames']) for m in s['moves']}; rows = {r: row(m) for m in s['moves'] for r in (m['row'], m.get('also_row')) if r}; raw = {n: open(os.path.join(data, n), 'rb').read() for n in (MOVES,) + PACKS}
    acts, names = C.afs_read(raw[MOVES]); e = [i for i, n in enumerate(names) if C.afs_name(n).startswith(ENTRY)]
    if len(e) != 1: raise SystemExit('no one entry %s; nothing changed' % ENTRY)
    e = e[0]; have, key = E.unpack(acts[e]); by = {f[1]: f for f in have}; there = {n: n in by and (by[n][2], by[n][3]) == (bytes(b), p) for n, (b, p) in files.items()}; tables, now = {}, {}
    for pack in PACKS:
        f = next(x for x in E.unpack(raw[pack])[0] if x[1] == TABLE); _, n, first = A.mot_rows(f[2]); tables[pack] = f
        if n < 50: raise SystemExit('%s has %d rows; nothing changed' % (TABLE, n))
        now[pack] = {r: f[2][first + 0x40 * r:first + 0x40 * r + 0x40] for r in rows}
    print('moves in: %d of %d; rows in: %s' % (sum(there.values()), len(files), ', '.join('%s %d of %d' % (p, sum(now[p][r] == rows[r] for r in rows), len(rows)) for p in PACKS)))
    if what == 'check': return
    path = os.path.join(data, KEPT); kept = P.read_json(path, {}); new = {}
    if what == 'go':
        for n in files:
            if n in by and not there[n] and n not in kept.get('files', []): raise SystemExit(n + ' is there and is another move; nothing changed')
        for p in PACKS:
            for r in rows:
                if now[p][r] != rows[r] and now[p][r][0x18] and str(r) not in kept.get(p, {}): raise SystemExit('%s row %d holds a move; nothing changed' % (p, r))
        kept = {'files': sorted(files), **{p: {str(r): kept.get(p, {}).get(str(r)) or now[p][r].hex() for r in rows} for p in PACKS}}; want = [f for f in have if f[1] not in files] + [E.entry(n, b, p) for n, (b, p) in files.items()]; put = {p: rows for p in PACKS}
    else:
        if not kept: raise SystemExit('nothing of this tool is in')
        want = [f for f in have if f[1] not in kept['files']]; put = {p: {int(r): bytes.fromhex(v) for r, v in kept[p].items() if now[p][int(r)] == rows.get(int(r))} for p in PACKS}
    if [(f[1], f[2], f[3]) for f in want] != [(f[1], f[2], f[3]) for f in have]:
        first = os.path.join(os.path.dirname(path), MOVES); old, title = [x[e] for x in C.afs_read(open(first, 'rb').read())] if what == 'undo' and os.path.exists(first) else (b'', b'')      # the very bytes of before, if they say the same
        same = bool(old) and [f[1:4] for f in E.unpack(old)[0]] == [f[1:4] for f in want]; acts[e] = old if same else E.pack(want, [], key); names[e] = title if same else names[e][:0x2C] + struct.pack('<I', len(acts[e])); new[MOVES] = C.afs_write(raw[MOVES], acts, names)
    for p in PACKS:
        b = bytearray(tables[p][2]); _, _, first = A.mot_rows(bytes(b))
        for r, v in put[p].items(): b[first + 0x40 * r:first + 0x40 * r + 0x40] = v
        if bytes(b) != tables[p][2]: new[p] = E.replace_in(raw[p], {TABLE: (bytes(b), tables[p][3])})
    # everything of the others the same, before a file is written
    for n, d in new.items():
        if n == MOVES:
            x, y = C.afs_read(raw[n])[0], C.afs_read(d)[0]; same = len(x) == len(y) and all(p == q for i, (p, q) in enumerate(zip(x, y)) if i != e); u = {f[1]: f for f in E.unpack(y[e])[0]}; same = same and all(u[f[1]][2:4] == f[2:4] for f in have if f[1] not in files)
        else: u, v = E.unpack(raw[n])[0], E.unpack(d)[0]; same = [f for f in u if f[1] != TABLE] == [f for f in v if f[1] != TABLE]
        if not same: raise SystemExit(n + ' would lose something of another\'s; nothing changed')
    if not new: print('nothing to do'); return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for n in new:
        first = os.path.join(os.path.dirname(path), n)
        if what == 'go' and not os.path.exists(first): open(first, 'wb').write(raw[n])
    if what == 'go': open(path, 'w', encoding='utf-8').write(json.dumps(kept, indent=1))
    for n, d in new.items(): open(os.path.join(data, n) + '.new', 'wb').write(d)
    for n in new: os.replace(os.path.join(data, n) + '.new', os.path.join(data, n))
    if what == 'undo': os.remove(path)
    print({'go': 'in', 'undo': 'out'}[what] + ': ' + ', '.join('%s (%d bytes)' % (n, len(d)) for n, d in new.items()))


if __name__ == '__main__': main()
