"""The exclusive grinder (tools/exclusive_grinder.py) as the game itself sees it (added 2026-12-30): in a saved memory of the real game, with ga_tbl.nbl laid as the game has it (tools/item_tables_test.py), the program's own code makes
the item (823E17D8), finds its explanation (821DA4D8) and compares its rank with every weapon's as the grind menu does (823595E0: 823DF250 of both).
usage: python -X utf8 tools/exclusive_grinder_test.py <saved memory> <DATA folder with the grinder in it>"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exclusive_grinder as G, item_tables as T, item_tables_test as I, pc_items as P, second_motion_test as S      # noqa: E401, E402


def main():
    folder, data = sys.argv[1:3]; w = S.World(folder.rstrip('/\\') + '/', P.DATA, False); E = w.E; at = I.lay(E, T.rd(os.path.join(data, T.TBL)), w.like); bad = 0
    def say(ok, what):
        nonlocal bad; bad += not ok; print('PASS' if ok else 'FAIL', what)
    E.w(0x828F8758, 0); E.call(0x821CE928, 0, I.PACK); m = E.u(I.ITEMS); say(E.call(0x821CE950, m, limit=90000000) & 0xFF and E.u(m + 0x184) > at['itemExplaneIndex.ynr'] - 1, 'the program takes its item tables from ga_tbl.nbl')
    THING = I.CODE
    def make(code): E.wr(THING, bytes(0x40)); E.w(THING, 0x12345678); E.wr(THING + 4, bytes.fromhex(code)); E.w(THING + 8, 1); return E.call(0x823E17D8, m, THING) & 0xFF
    rank = lambda: E.call(0x823DF250, THING) & 0xFF
    say(make(G.CODE) == 1, 'the game makes the item'); g = E.rd(THING, 0x20); most = rank()
    say((most, g[0x14]) == (G.RANK, G.STRENGTH), 'rank %d (S), strength %d' % (most, g[0x14])); say(G.STACK in g[0xC:0x10], 'a stack holds %d' % G.STACK)
    wire = bytes.fromhex(next(r['tail'] for r in json.load(open(os.path.join(P.SHEETS, 'item_details.json'), encoding='utf-8'))['rows'] if r['item'] == G.CODE))
    E.wr(THING + 0xC, wire); say(E.call(0x823DF1F0, THING) & 0xFF == 0x80 and rank() == G.RANK, "as the bag sends it: SEGA's own mark that it can't be sold, and the rank stays")
    E.wr(I.NOTE, bytes.fromhex(G.CODE)); n = E.call(0x821DA4D8, m, I.NOTE) & 0xFFFF; say(G.Game(data).words('AE', n) == G.TEXT['AE'], 'its explanation is number %d, its own text' % n)

    for c, want in (('0f012700', 'Success rate +10'), ('0f010000', 'Success rate +1')):
        E.wr(I.NOTE, bytes.fromhex(c)); say(G.Game(data).words('AE', E.call(0x821DA4D8, m, I.NOTE) & 0xFFFF).endswith(want), c + ' keeps its own explanation')
    say(make('0f012900') == 0, 'a number past it is no item')
    ranks = {}; no = []; sent = {r['item']: r['tail'] for r in json.load(open(os.path.join(P.SHEETS, 'item_details.json'), encoding='utf-8'))['rows']}
    for c in sorted(w.R):
        if make(c) != 1 or c not in sent: no.append(c); continue
        E.wr(THING + 0xC, bytes.fromhex(sent[c]))      # a weapon's rank comes with the bag: the game's own tables leave it 0
        ranks.setdefault(rank(), []).append(c)
    say(max(ranks) <= most, '%d weapons, ranks %s: it serves every one' % (sum(map(len, ranks.values())), {k: len(v) for k, v in sorted(ranks.items())})); print('     not made:', len(no), no[:5])
    print('%d things wrong' % bad if bad else 'all right'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
