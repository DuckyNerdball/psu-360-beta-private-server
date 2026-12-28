"""What a clear pays at each result, as Sega's quest files say, into sheets/rank_rewards.json, and the things it gives for an S into sheets/clear_items.json (added 2026-12-27; dev tool, never shipped, reads only). Every rank of a mission online is a quest of
its own with its own numbers: +0x68 the things it can give, +0x78 +8 on which result (0 C, 1 B, 2 A, 3 S), +0x78 +0x20 the class points of each result (tools/mission_times.py reads them).
Which quest is which rank of ours: the one with that letter; where our ranks have the creature levels of Sega's, the one with the same level (our (Ultimate) missions are Sega's higher ranks). A mission Sega has one quest of
(the offline ones) pays the same at all of our ranks: so do Frozen Woods, Temple of Ice and Absolute Zero in Sega's own online files, at every rank.
usage: python -X utf8 tools/rank_rewards.py <psuteam's map.json> <ranks.json: our missions' ranks with their creature levels> <folder of <source>.json.gz> [<list of the items at the end>.tsv [<dev/Imported Items.json, for names>]]"""
import gzip, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mission_times as T      # noqa: E402
SHEET, GIFTS = (os.path.join(HERE, '..', 'sheets', f + '.json') for f in ('rank_rewards', 'clear_items')); RANKS = ['C', 'B', 'A', 'S', 'S2']


def write(path, sheet, about, rows):
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    out = {'sheet': sheet, 'about': about, 'on': old.get('on', True), 'columns': list(rows[0])}
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')


def main():
    gifts = []; known = {r['item'].lower() for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'item_details.json'), encoding='utf-8'))['rows']}
    ours_map, ranks = (json.load(open(f, encoding='utf-8')) for f in sys.argv[1:3]); cache = sys.argv[3]; seen = {}; rows = []; goods = []; none = []
    names = {r['item'].lower(): r['name'] for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'item_catalog.json'), encoding='utf-8'))['rows']}
    if len(sys.argv) > 5: names = {**{r['item'].lower(): r['name'] for r in json.load(open(sys.argv[5], encoding='utf-8-sig'))}, **names}      # dev/Imported Items.json: AOTI's, ours too
    def read(src):
        if src not in seen:
            f = os.path.join(cache, src + '.json.gz')
            if not os.path.exists(f): seen[src] = None
            else:
                head = gzip.open(f, 'rt', encoding='utf-8').read(3000); i = head.index('"path": "') + 8; seen[src] = T.rating(json.loads(head[i:head.index('"', i + 1) + 1]), src.startswith('pc'))
        return seen[src]
    level = lambda q: next((int(m[1]) for m in [re.search(r'Creatures: LV\s*(\d+)', ' '.join(q['name']))] if m), None)
    for name in sorted(ranks):
        src = None if name in T.ONLINE else ours_map[name].get('source')
        if not src: none.append(name); continue
        have = {r[0]: r[3] for r in ranks[name]}
        if src.startswith('full'): quests = [src] * 5; how = 'one quest for every rank'
        else:
            base = int(src[2:]) // 10 * 10; line = [s for s in ('pc%d' % (base + k) for k in range(10)) if read(s)]; title = re.sub(r' (C|B|A|S\d?)$', '', read(src)['name'][0])
            line = [s for s in line if re.sub(r' (C|B|A|S\d?)$', '', read(s)['name'][0]) == title and read(s)['points']]
            letter = lambda s: read(s)['name'][0].rsplit(' ', 1)[-1]; by = {level(read(s)): s for s in line if level(read(s))}
            if by and len(by) == len(line) and all(have[r] in by for r in have): quests = [by.get(have.get(r)) for r in RANKS]; how = 'the same creature level'
            elif any(letter(s) in RANKS for s in line): quests = [next((s for s in line if letter(s) == r), None) for r in RANKS]; how = 'the same rank'      # Sega's file of a low rank can be missing: that rank pays as before
            else: quests = [line[min(k, len(line) - 1)] for k in range(5)]; how = 'the same place in the list'
        # a rank the mission does not have yet stands at the one below it, should somebody add it in the Level Editor
        for k in range(1, 5): quests[k] = quests[k] or quests[k - 1]
        Q = [read(s) if s else None for s in quests]; points = [(q['points'] or [0] * 4) if q else [-1] * 4 for q in Q]; meseta = [q['meseta'] if q else [0] * 4 for q in Q]
        for r, q, s in zip(RANKS, Q, quests):
            if r in have and q: goods += [(name, r, 'CBAS'[i[0]] if i[0] >= 0 else 'with more to it', names.get(i[1], '?'), i[1], i[2], s) for i in q['items']]
        given, out = [], {}
        for q in Q:
            one = []
            for i in q['items'] if q else []:
                lo, hi = 0, 99
                if i[0] < 0:      # rank 3 and a roll of 0 to 99, one number for both of its lines: up to 49, or above (823E3650 reads the game's own word, it does not roll twice)
                    c = i[3]
                    if c[:4] == [147, 100, 3, 2] and c[4:8] == [151, 100, 100, 49] and c[8] in (4, 5) and c[9:] == [0]: lo, hi = (0, 49) if c[8] == 4 else (50, 99)
                    else: out[i[1]] = 'only with quest flag 16 on; what raises it was not found'; continue
                elif i[0] != 3: raise SystemExit(name + ': a thing for another result than S')
                if i[1] not in known or i[1] not in names: out[i[1]] = 'not among our items'; continue
                one.append({'item': i[1], 'name': names[i[1]], 'count': i[2], 'from': lo, 'to': hi})
            given.append(one)
        if any(given) or out: gifts.append({'id': re.sub('[^a-z0-9]+', '-', name.lower()).strip('-'), 'mission': name, 'ranks': len(have), 'given': given, 'left_out': [{'item': k, 'name': names.get(k, ''), 'why': v} for k, v in sorted(out.items())], 'source': ', '.join(dict.fromkeys(s for s in quests if s))})
        if not any(map(any, points + meseta)): none.append(name); continue
        rows.append({'id': re.sub('[^a-z0-9]+', '-', name.lower()).strip('-'), 'mission': name, 'ranks': len(have), 'points': points, 'meseta': meseta, 'how': how, 'source': ', '.join(dict.fromkeys(s for s in quests if s))})
    write(SHEET, 'rank_rewards', ABOUT, rows)
    write(GIFTS, 'clear_items', GIVES, gifts)
    if len(sys.argv) > 4:
        with open(sys.argv[4], 'w', encoding='utf-8', newline='\n') as f: f.write('mission\trank\tresult\titem\tcode\thow many\tquest file\n' + ''.join('\t'.join(map(str, g)) + '\n' for g in goods))
    print(len(rows), 'missions pay,', len(none), 'as before:', ', '.join(none)); print(len(goods), 'items at the end in', len({g[0] for g in goods}), 'missions,', len({g[4] for g in goods if g[3] == '?'}), 'codes without a name')


ABOUT = ("What a clear pays at each result, by mission and rank, as Sega's quest files say (user, 2026-12-27: 'the reward based on time'; standing decision: Sega's way). Written by tools/rank_rewards.py; on is kept. on: false = as before: the class points of rank_times "
         "(30, 25, 20, 15, 10 for S, A, B, C, F) and no Meseta. points: class points, meseta: Meseta; five lists, the mission's ranks C, B, A, S, S2, each with the results C, B, A, S. Every player of the party gets the whole sum at the clear, by their own result, as the game's "
         "program pays offline (823E4E58). Not here, so paid as before: missions without a file of Sega's, the parts of the offline story whose file names no pay, missions made by players, Clad 6's (infinity_ranks). mission_rewards' items stay as they are. ranks: how many the mission has with us; "
         "a rank it lacks holds the numbers of the one below, so nothing is empty when it is added; points -1: Sega's file of that rank is not at hand, it pays as before. how: how a rank of ours found its quest.")
GIVES = ("The things a clear gives for an S, by mission and rank, as Sega's quest files say (standing decision: Sega's way, 2026-12-27). Written by tools/rank_rewards.py; on is kept. on: false = none of them, as before. given: five lists, the mission's ranks C, B, A, S, S2; "
         "every player who gets an S gets all of a rank's things, every time, straight into the bag (823E4E58, 823DB5B8), ungrinded and without an element. count: how many. from, to: a roll of 0 to 99 for the clear; two things of one mission can share it, so one or the other comes. "
         "What finds no room in the bag is lost, as in the game, which says so in the result window. left_out: what Sega's file names and we don't give, with why. mission_rewards' items are apart from these.")
if __name__ == '__main__': main()
