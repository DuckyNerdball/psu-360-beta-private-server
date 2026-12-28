"""Sega's own rating of every mission, its time with it, read off the quest files into sheets/mission_times.json (added 2026-12-27; dev tool, never shipped,
reads only). A quest file's header (quest.xnr on the PC, quest.ynr on the 360) holds the rating at root +0x78; the beta's own program works it out (823E4E58):
  -> {ptr, count} the lines, 0x40 each: +0 kind, +4 most points, +8 fewest, +0xC of how many, +0x10 points for each one off, +0x18 and on what a line of things counts
     +8 {ptr, count} the rewards, +0x10 four scores (823E3EA8: the rank is the first whose score is not passed: C, B, A, S), +0x20 the class points of each rank
  points (823E4DC0): most - (of - done) x each, never under the fewest or over the most
  done (823E4C40): 0 and 1 the seconds since the start (823E48B8: end - start, the clock in thousandths / 1000), 2 creatures defeated, 3 everybody's knockouts,
  4 one partner's falls, 6 things done (byte +0x14 how many, flags +0x18, zones +0x20, maps +0x30). Kind 1 is a time limit: Portable 2 Infinity's program (08809014)
  gives least + (most - least) x seconds left / (limit x each %), so full points with that share of the limit left; the beta's knows no such case.
  The party's sum x the percent of the mission's time a player was there (823E4968, "Trial time") is their own score.
  When the clock starts and stops stands beside it: root +0x48 and +0x4C, conditions of the form 120, zone, map, flag (a flag of that map is on); 100, 1: at once.
usage: python -X utf8 tools/mission_times.py <psuteam's map.json: our missions beside Sega's> <ours.json: our creatures by block> <folder of <source>.json.gz with each file's path>"""
import gzip, json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SHEET = os.path.join(HERE, '..', 'sheets', 'mission_times.json')
KIND = {0: 'time', 1: 'left', 2: 'defeated', 3: 'incapacitated', 4: 'partner', 6: 'things'}
LABEL = {'time': 'Clear Time', 'left': 'Clear Time', 'defeated': 'Number of defeated creatures', 'incapacitated': 'Party incapacitations', 'purified': 'Number of purified SEED cores'}
FALLS = {'label': LABEL['incapacitated'], 'kind': 'incapacitated', 'most': 300, 'least': -600, 'each': -300, 'of': 0}
BANDS = [399, 699, 999, 1000]
PER_CREATURE, PER_BLOCK, PER_BOSS = 4, 135, 30      # ours: the best fit over Sega's 36 missions with a clear time that falls a point a second (3.9 s a creature, 135 s a block, 32 s a boss)
# our own missions with no quest file of Sega's behind them (psuteam/CHECK.md); the comparison found their maps in other quests, which are not these missions
ONLINE = ['Demons Above', 'Duel with Ethan Waber', 'Fight For Food', 'Illusionary Shaft (Online)', 'Mad Creatures', 'Mad Creatures 2', 'Mad Creatures Route 2 (Online)', 'Mizuraki Devastation', 'Plains Overlord',
          'Plant Recovery', 'Scarred Planet (Online)', 'Unreleased Mission', 'Unsafe Passage']


def rating(path, pc):
    import afs, online_lobbies as OL, quests360 as Q3
    e = '<' if pc else '>'
    at = {n: (o, s) for n, o, s in afs.afs(path)}['quest_ae.nbl']
    with open(path, 'rb') as f: f.seek(at[0]); pkg = (OL.package if pc else Q3.package)(f.read(at[1]))
    F = pkg['quest' + ('.xnr' if pc else '.ynr')]; d = F.d; r = F.root(); p = F.p(r + 0x78)
    def cond(o):
        c = F.p(r + o)
        return list(struct.unpack_from(e + '%di' % F.u32(c + 4), d, F.p(c))) if c is not None else []
    pay = {}; t = F.p(r + 0x68)      # the things the mission can give, 16 bytes each: +0 number, +1 item code, +7 how many, +8 bit 2: Meseta instead, +0xC how much (823DB5B8)
    for i in range(F.u32(t + 4) if t is not None else 0):
        a = F.p(t) + 16 * i; pay[d[a]] = ('meseta', F.u32(a + 0xC)) if d[a + 8] & 4 else (d[a + 1:a + 5].hex(), d[a + 7])
    out = {'meseta': [0] * 4, 'items': [], 'name': '', 'quest': F.u32(r + 8), 'start': cond(0x48), 'win': cond(0x4C), 'lines': [], 'bands': None, 'points': None}
    if p is None: return out
    words = Q3.text_lines(pkg['text_result.bin'].d) if 'text_result.bin' in pkg else []; out['name'] = ([x.strip() for x in Q3.text_lines(pkg['text.bin'].d)[:4]] if 'text.bin' in pkg else []) or ['']
    for i in range(F.u32(p + 4)):
        a = F.p(p) + 0x40 * i; most, least, of, each = struct.unpack_from(e + '4i', d, a + 4); n = d[a + 0x14]
        label = words[i + 2].strip() if len(words) > i + 2 else ''
        out['lines'].append({'label': '' if label.startswith('Data ') or not label.isascii() else label, 'kind': KIND[d[a]], 'most': most, 'least': least, 'of': of, 'each': each})
    for i in range(F.u32(p + 0xC)):      # {number, its condition}: 147, 100, r, 2 = the rank is r
        c = F.p(p + 8) + 8 * i; q = F.p(c + 4); code = [F.u32(F.p(q) + 4 * k) for k in range(F.u32(q + 4))] if q is not None else []
        what, many = pay.get(F.u32(c), ('', 0)); plain = len(code) == 4 and code[:2] == [147, 100] and code[3] == 2 and code[2] < 4
        if what == 'meseta' and plain: out['meseta'][code[2]] += many
        elif what: out['items'].append([code[2] if plain else -1, what, many] + ([] if plain else [code]))
    out['bands'] = list(struct.unpack_from(e + '4i', d, p + 0x10)); out['points'] = list(struct.unpack_from(e + '4i', d, p + 0x20))
    return out


def places(cond): return ['%d,%d' % (cond[i + 1], cond[i + 2]) for i in range(len(cond) - 6) if cond[i] == 120 and cond[i + 4] == 100 and cond[i + 5] == 1]


def main():
    ours_map, ours = json.load(open(sys.argv[1], encoding='utf-8')), json.load(open(sys.argv[2], encoding='utf-8')); cache = sys.argv[3]
    def read(src):
        head = gzip.open(os.path.join(cache, src + '.json.gz'), 'rt', encoding='utf-8').read(3000); i = head.index('"path": "') + 8
        return rating(json.loads(head[i:head.index('"', i + 1) + 1]), src.startswith('pc'))
    seen, rows = {}, []; slug = lambda n: re.sub('-+', '-', ''.join(c if c.isalnum() else '-' for c in n.lower())).strip('-')
    arenas = {}      # a boss's place -> the maps it counts on (None: any)
    for b in json.load(open(os.path.join(HERE, '..', 'sheets', 'bosses.json'), encoding='utf-8'))['rows']: arenas.setdefault(b['place'], set()).add(b.get('map'))
    plays = {x['place'] for x in json.load(open(os.path.join(HERE, '..', 'sheets', 'story_scenes.json'), encoding='utf-8'))['rows'] if x['kind'] == 'play'}
    for name in sorted(ours_map):
        m = ours_map[name]; src = None if name in ONLINE else m.get('source')
        blocks = [m['blocks'][b] for b in sorted(m['blocks'], key=int)]; there = {int(k): v for k, v in (ours[name].get('creatures') or {}).items()}
        if [b['map'] for b in blocks] != [f for _, f in ours[name]['blocks']]: raise SystemExit(name + ': its blocks are no longer those of map.json')
        q = seen.setdefault(src, read(src)) if src else None
        place = lambda i: '%s-%d' % (slug(name), i)
        bosses = [i for i, b in enumerate(blocks, 1) if arenas.get(place(i), set()) & {None, b['map']}]; fights = len({i for i, n in there.items() if n} | set(bosses))
        guess = -(-(PER_CREATURE * sum(there.values()) + PER_BLOCK * max(1, fights) + PER_BOSS * len(bosses)) // 30) * 30
        lines = [dict(l) for l in q['lines']] if q else []; clock, flag, begin, note = [1, len(blocks)], 0, 'arrival', ''
        timed = next((l for l in lines if l['kind'] in ('time', 'left')), None); sega = timed['of'] if timed else 0
        if timed:
            where = [b.get('sega') for b in blocks]; start, win = places(q['start']), places(q['win'])
            if any(w not in where for w in start[:1] + win):
                rule, note = 'ours', "Sega's %d seconds are for a part our mission does not have (%s)" % (sega, ', '.join(sorted({w for w in start[:1] + win if w not in where})))
                sega = 0
            else:
                rule = 'sega'; story = name.endswith(' Story')
                def block(w):      # a story mission has its scenes as blocks of their own on the same map: the one that is played
                    on = [i for i, b in enumerate(blocks, 1) if b.get('sega') == w]; rank = lambda i: (there.get(i, 0) > 0, place(i) in plays, -i if story else i)
                    if story and not any(there.get(i) or place(i) in plays for i in on): on = [i for i, b in enumerate(blocks, 1) if b['map'] == blocks[where.index(w)]['map']]
                    return max(on, key=rank)
                last = max(map(block, win)) if win else len(blocks); clock = [block(start[0]) if start else 1, last]
                if story and start: flag = q['start'][3]      # its own script raises it once the scene is over
                # the parts of one block that begin with a flag of the script, not on arrival: the enemy or boss comes after a scene we don't play, so the first blow starts the clock
                if start and clock[0] == clock[1] and (src.startswith('full') or src == 'pc222100') or story and there.get(clock[0]): begin = 'fight'
        else: rule = 'no-time' if lines or name in ONLINE else 'ours'
        if rule == 'no-time' and not q: lines = [dict(FALLS, label=LABEL['defeated'], kind='defeated', most=700, least=0, each=10, of=0), dict(FALLS)]; note = "no quest file of Sega's; the two lines of all of Sega's online missions, as the video of Unsafe Passage shows them"
        if rule == 'ours': lines = [{'label': '', 'kind': 'time', 'most': 700, 'least': 0, 'of': guess, 'each': -1}, {'label': '', 'kind': 'defeated', 'most': 300, 'least': 0, 'of': 0, 'each': 5}] if sum(there.values()) else [
            {'label': '', 'kind': 'time', 'most': 1000, 'least': 0, 'of': guess, 'each': -1}]; note = note or 'Sega does not rate this part at all'
        for l in lines:
            if l['kind'] == 'partner': l.update(kind='incapacitated', label=LABEL['incapacitated']); note = (note + "; the players' falls stand for the partner's").strip('; ')
            if l['kind'] == 'things':
                seeds = 'SEED' in l['label']; note = (note + ('; the knockouts stand for the SEED cores while the mission has none' if seeds else "; the knockouts stand for %s, which our mission does not have" % (l['label'] or 'what is counted').lower())).strip('; ')
                if seeds: l['kind'] = 'purified'
                else: l.update(dict(FALLS, most=l['most']))
            l['label'] = l['label'] or LABEL[l['kind']]
        if name in ('The Mask 2 Story',): next(l for l in lines if l['kind'] == 'time')['of'] = [next(l for l in read('pc21311%d' % i)['lines'] if l['kind'] == 'time')['of'] for i in (0, 1, 2, 2, 2)]      # the only quest whose ranks have times of their own
        rows.append({'id': re.sub('[^a-z0-9]+', '-', name.lower()).strip('-'), 'mission': name, 'rule': rule, 'sega_seconds': sega, 'our_seconds': 0 if rule == 'sega' else guess, 'clock': clock, 'clock_from': begin, 'clock_flag': flag, 'bands': q['bands'] if q and q['bands'] else BANDS, 'lines': lines,
                     'creatures': sum(there.values()), 'bosses': len(bosses), 'blocks': len(blocks), 'note': note, 'source': '%s, quest %d, root +0x78' % (src, q['quest']) if q else 'none'})
    old = json.load(open(SHEET, encoding='utf-8')) if os.path.exists(SHEET) else {}
    out = {'sheet': 'mission_times', 'about': ABOUT, 'on': old.get('on', True), 'our_time_where_sega_has_none': old.get('our_time_where_sega_has_none', False), 'late_seconds': old.get('late_seconds', 60), 'columns': list(rows[0]), 'rows': rows}
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f:
        head = json.dumps({k: v for k, v in out.items() if k != 'rows'}, ensure_ascii=False, indent=1)
        f.write(head[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    print(len(rows), {k: sum(r['rule'] == k for r in rows) for k in ('sega', 'no-time', 'ours')})


ABOUT = ("How each mission is rated at its end, its time with it (user, 2026-12-27: 'each mission has a different time attached to it usually in the map file. Take a look for that and adjust the times for each mission for the reward based on time.'). "
         "Written by tools/mission_times.py from Sega's quest files; the switches at the top are kept. on: false = today's one rule for every mission again (mission_score, rank_times: 10 minutes, then 5 percent a minute). A mission without a row, one made by a player, keeps that rule. "
         "rule: sega = the mission's file has a time (sega_seconds) and it counts as Sega's program counts it; no-time = Sega rates the mission and time is not part of it, only creatures and knockouts (all of the online missions); ours = Sega does not rate this part, "
         "or times a place ours lacks: our_seconds stands in, 4 seconds a creature, 135 a block with a fight and 30 a boss, up to the next 30 (the best fit over Sega's own times). our_time_where_sega_has_none: true = the no-time missions also lose a point for each second over our_seconds. "
         "clock: the block that starts the clock and the one whose last creature stops it. clock_from: arrival = the first player's game has loaded the block, fight = the first blow there (Sega's script starts it, after a scene). clock_flag: a story block's flag that starts it instead, once its scene is over. bands: a score up to the first is a C, up to the second a B, up to the third an A, above it an S. "
         "lines, in the result window's order: points = most - (of - done) x each, never under least or over most. kind time: seconds taken (each -1 = a point a second over the time); left: a time limit, full points with each percent of it left, then falling to nothing at the limit; "
         "defeated: creatures, of = Sega's number or ours if smaller, 0 = ours; incapacitated: knockouts; purified: SEED flowers whose cores are pure. of as a list of 5: the ranks C, B, A, S, S2. A late player gets the share of the time they were there (Sega's 'Trial time'); late_seconds is ours: "
         "who comes in this long after the first counts as there from the start. creatures, bosses and blocks: what ours has, for the record.")
if __name__ == '__main__': main()
