"""Whether the game itself finds our items (added 2026-12-30): in a saved memory of the real game, with today's patch, ga_tbl.nbl is laid as the game has it, and the program's own code takes the item tables out of it
(821CE928, 821CE950, its own search 825EC9D8), as it does at the start; then for every weapon of the file its model (821CB638) and its row (823E2D30). The other tests read ga_ItemParam.nbl, which the game never opens.
usage: python -X utf8 tools/item_tables_test.py <saved memory> <DATA folder>      the saved memory: "E:/PSU backups/pspenemies-scratch/live-2239" """
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import item_tables as T, nbl, pc_items as P, second_motion_test as S, unused_numbers as N      # noqa: E401, E402
PACK, NAMES, ROWS, THINGS, BODY, ITEMS, CODE, NOTE = 0xA8000000, 0xA8040000, 0xA8010000, 0xA8020000, 0xA9000000, 0x828F8754, 0xA8080000, 0xA8080100


def lay(E, raw, like):
    """The pack as the game has it loaded"""
    q = nbl.part(raw); b = bytearray(q['body'])
    for p in q['ptrs']: struct.pack_into('>I', b, p, struct.unpack_from('>I', b, p)[0] + BODY)
    E.wr(BODY, bytes(b)); E.wr(PACK, like); t = NAMES
    for i, f in enumerate(q['files']):
        d = BODY + f['pos']; r = d + E.u(d + 8); E.wr(t, f['name'].encode() + b'\0'); E.wr(ROWS + i * 0x14, struct.pack('>4IHH', THINGS + i * 0x20, 0, 0, 0, t - NAMES + 1, 0)); t += len(f['name']) + 1
        E.wr(THINGS + i * 0x20, struct.pack('>7I', 0x820B3330, int.from_bytes(f['ident'], 'big'), f['size'], d, r, r, r))
    E.w(PACK + 0x5C, ROWS); E.w(PACK + 0x60, NAMES - 1); E.w(PACK + 0x70, len(q['files'])); return {f['name']: BODY + f['pos'] for f in q['files']}


def main():
    folder, data = sys.argv[1:3]; w = S.World(folder.rstrip('/\\') + '/', data, False); E = w.E; at = lay(E, T.rd(os.path.join(data, T.TBL)), w.like); bad = []
    say = lambda ok, what: (print('PASS' if ok else 'FAIL', what), bad.append(what) if not ok else 0)
    E.w(0x828F8758, 0); E.call(0x821CE928, 0, PACK); m = E.u(ITEMS); ok = E.u(0x828F8758) == PACK and E.call(0x821CE950, m, limit=90000000) & 0xFF; say(ok, 'the program takes its item tables from the pack')
    if not ok: return 1
    lst = E.u(m + 0x17C); say(at['itemWeaponList.ynr'] <= lst < at['itemWeaponList.ynr'] + 0x4000, "the weapons' models come from it")
    E.wr(CODE, bytes.fromhex('01130602')); n = 0; miss = []; rows = []
    for c, b in sorted(w.R.items()):
        no, piece, code = w.model(c); E.wr(CODE, bytes.fromhex(code)); E.wr(NOTE, bytes(0x20)); r = E.call(0x821CB638, NOTE, CODE) & 0xFF; got = struct.unpack('>hh', E.rd(NOTE + 8, 4)); n += 1
        if not r or got != (no, piece): miss.append('%s %s: %s, wanted %s' % (c, (w.g.text('AE', c) or '').strip(), got, (no, piece)))
        E.wr(CODE, bytes.fromhex(c)); a = E.call(0x823E2D30, m, CODE) & 0xFFFFFFFF
        if not a or E.rd(a, len(b)) != bytes(b): rows.append(c)
    say(not miss, '%d weapons: the program finds the model of all but %d %s' % (n, len(miss), miss[:4])); say(not rows, '%d weapons: their own rows, all but %d %s' % (n, len(rows), rows[:6]))
    for c in ('01130602', '01130702', '01160600'):      # from the number to what is in the hand, as when a player takes it: Arb Magana, Arb Biso, Card Fante
        if c not in w.R: continue
        no, piece, code = w.lay(c); w.give(c, S.BOTH if c[2:4] == '13' else S.LEFT); [w.away(w.at(k)) for k in range(3) if E.u(w.at(k), 1) == 2]
        E.wr(CODE, bytes.fromhex(code)); E.wr(NOTE, struct.pack('>I', w.owner) + bytes(0x1C)); E.call(0x821CB638, NOTE, CODE); E.wr(NOTE + 12, struct.pack('>h', S.BOTH if c[2:4] == '13' else S.LEFT) + b'\xff\0')
        pl = E.call(0x821CC230, w.m, NOTE, limit=90000000) & 0xFFFFFFFF; got = (struct.unpack('>h', E.rd(pl + 2, 2))[0], E.rd(pl + 0x14, 4).hex()) if pl else None
        say(got == (no, code), '%s in the hand: model %s, wanted %s' % (w.g.text('AE', c), got, (no, code)))
    say(not w.spoilt, 'no register is left changed %s' % w.spoilt[:2]); print('%d things wrong' % len(bad) if bad else 'all right'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
