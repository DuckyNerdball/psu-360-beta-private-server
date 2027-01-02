"""The item tables where the game reads them (added 2026-12-30). SEGA's program reads all of them (itemWeaponParam_*, itemWeaponList, itemCommonInfo, ...) out of ga_tbl.nbl, the pack that comes first; the same files
lie in ga_ItemParam.nbl too, which it never opens (its log names every file it opens; in the running game the item pack at 828F8758 has ga_tbl's 477 files, and SEGA's own tables). Our tools and the Item
Manager write ga_ItemParam.nbl. So everything they added was missing in the game: a new weapon had no model and no numbers there (Arb Magana was shown as SEGA's first sword).
This step copies the tables of ga_ItemParam.nbl over those of ga_tbl.nbl, new files at the end. ga_ItemParam.nbl stays the one to change; run it last, after every tool that does.
Nothing else in ga_tbl.nbl changes: the moves, levels, clothes' parts and pictures are checked byte for byte.

usage: python -X utf8 tools/item_tables.py check|go|undo [--data <DATA>]      undo: SEGA's tables again (from Item Manager backup)"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import aoti_levels as L, nbl, pc_items as P      # noqa: E401, E402

TBL, KEPT = 'ga_tbl.nbl', 'Item tables backup'
ours = lambda n: n.startswith(('item', 'subWeapon')) and n.endswith('.ynr')


def rd(p): return open(p, 'rb').read()


def tables(data, sega=False): return {n: v for n, v in L.pack_files(rd(os.path.join(data, *([P.BACKUP] if sega else []), P.PARAM))).items() if ours(n)}


def different(have, want):
    """[the tables that are not as they should be]; have, want: {name: (bytes, pointers)}"""
    return [n for n in want if n not in have or have[n][0] != want[n][0] or sorted(have[n][1]) != sorted(want[n][1])] + [n for n in have if ours(n) and n not in want]


def made(raw, want):
    """The pack with these tables: the ones it has in their places, new ones at its end, ones that are no longer wanted gone."""
    import nblio
    p = nblio.read(raw); name = lambda e: bytes(e['name']).split(b'\0')[0].decode('latin1'); have = [name(e) for e in p['entries']]; old = L.pack_files(raw)
    if have != list(old): raise SystemExit('two files of one name in the pack; nothing changed')
    like = next(e for e in p['entries'] if name(e) == 'itemWeaponList.ynr'); files = {n: v for n, v in old.items() if not ours(n) or n in want}; files.update(want)
    p['entries'] = [e for e in p['entries'] if name(e) in files]
    for n in want:
        if n in have: continue
        if len(n) >= 0x20: raise SystemExit(n + ': the name is too long')
        p['entries'].append({'lead': bytes(like['lead']), 'name': n.encode().ljust(0x20, b'\0'), 'nums': list(like['nums']), 'sub': bytearray(like['sub'])})
    p['entries'][-1]['lead'] = bytes(p['entries'][-1]['lead'][:4]) + bytes(4) + bytes(p['entries'][-1]['lead'][8:])      # the step to the next entry: 0 on the last one only
    names = [name(e) for e in p['entries']]; room = sum(len(n) + 1 for n in names); head = bytearray(p['head'])
    if struct.unpack('>H', head[6:8])[0] < room: head[6:8] = struct.pack('>H', room)      # the room for all names (tools/pack_check.py)
    p['head'] = bytes(head)
    body, ptrs = bytearray(), []      # as nblio.relayout, for a list of files that grew
    for e, n in zip(p['entries'], names):
        b, offs = files[n]; pos = len(body); b = bytearray(b)
        for at in offs: b[at:at + 4] = struct.pack('>I', struct.unpack('>I', b[at:at + 4])[0] + pos)
        e['nums'] = [pos, len(b), len(ptrs) * 4, len(offs) * 4]; ptrs += [pos + at for at in offs]; body += b; body += bytes(-len(body) % 0x20)
        if e['sub'][:4] == b'NYIF': e['sub'][16:28] = struct.pack('>3I', len(b), len(b) + 0x20, (len(offs) * 4 + 0x10 + 15) // 16 * 16)
    p['body'], p['ptrs'] = bytes(body), ptrs
    new = nblio.write_keyed(p, nblio.prs_pack_many([p['body']])[0], p['key'], [nblio.Be(raw, 0x20 + 4 * i) for i in range(4)]) + raw[p['end']:]
    back = L.pack_files(new)
    if list(back) != names or any(back[n] != v for n, v in old.items() if not ours(n)) or different(back, want): raise SystemExit('the new pack does not read back as wanted; nothing changed')
    q = nblio.read(new)
    if new[q['end']:] != raw[p['end']:]: raise SystemExit('the pictures moved; nothing changed')
    return new


def problems(data=None):
    data = data or P.DATA
    if not os.path.exists(os.path.join(data, P.PARAM)): return []
    d = different(L.pack_files(rd(os.path.join(data, TBL))), tables(data))
    return ['%s: %d of the item tables are not those of %s (%s): the game does not know our items. Run tools/item_tables.py go' % (TBL, len(d), P.PARAM, ', '.join(d[:4]))] if d else []


def write(data, sega):
    if P.game_running() and os.path.samefile(data, P.DATA): raise SystemExit('close the game first')
    path = os.path.join(data, TBL); want = tables(data, sega)
    for _ in range(30):
        try: os.mkdir(L.PARTS_LOCK); break
        except FileExistsError: time.sleep(10)
    else: raise SystemExit('another tool holds %s' % L.PARTS_LOCK)
    try:
        raw = rd(path); d = different(L.pack_files(raw), want)
        if not d: print('%s: the item tables are %s already' % (TBL, "SEGA's" if sega else 'those of ' + P.PARAM)); return
        new = made(raw, want); keep = os.path.join(data, KEPT)
        if not os.path.exists(os.path.join(keep, TBL)): os.makedirs(keep, exist_ok=True); shutil.copy2(path, os.path.join(keep, TBL))
        if rd(path) != raw: raise SystemExit('%s changed meanwhile; nothing written' % TBL)
        open(path + '.new', 'wb').write(new); os.replace(path + '.new', path)
        if rd(path) != new: raise SystemExit('read back differs')
        print('%s: %d item tables written, %d -> %d bytes, all other files and pictures unchanged' % (TBL, len(d), len(raw), len(new)))
    finally: shutil.rmtree(L.PARTS_LOCK, ignore_errors=True)


def main():
    a = sys.argv[1:]; data = a[a.index('--data') + 1] if '--data' in a else P.DATA
    if a[:1] == ['check']: q = problems(data); print('\n'.join(q) or '%s has the item tables of %s: all %d' % (TBL, P.PARAM, len(tables(data)))); return bool(q)
    if a[:1] in (['go'], ['undo']): write(data, a[0] == 'undo'); return 0
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main())
