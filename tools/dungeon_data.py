"""What the server needs to draw Portable 2 Infinity's random dungeons by itself (server/Data/DungeonMaker.cs; added 2026-12-30). Dev tool, never shipped; it reads only.
pack: writes server/Data/Dungeons.gz. The rules' tables are the PSP disc's own (team RULES' reader, E:/psu-work/dungeons/rules/tools/pick.py). A block's doors, fences, keys, boxes and the spots of its groups are always the same for a map: RULES' reference
generator (gen.py) with tools/pspi_room.py makes them here once for every map as a first block, as a later one and as the one before a boss's gate, and for every boss's arena; the server fills in the creatures it draws. Each later block is made at two places and must come out the same.
compare <n> <first seed> <the server's exe>: n codes and ranks, the server's dungeons beside gen.py's, every field.
usage: python -X utf8 tools/dungeon_data.py pack | compare 200 1 <PSUPrivateServer.exe>          RULES' folder: DUNGEON_RULES"""
import copy, gzip, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); RULES = os.environ.get('DUNGEON_RULES', 'E:/psu-work/dungeons/rules'); OUT = os.path.join(HERE, '..', 'server', 'Data', 'Dungeons.gz')
os.environ.setdefault('DUNGEON_REPO', os.path.abspath(os.path.join(HERE, '..')).replace('\\', '/'))
sys.path.insert(0, RULES); args, sys.argv = sys.argv[1:], sys.argv[:1]
import gen                                                              # noqa: E402
import pick                                                             # noqa: E402
P, Q, R, ROOM = gen.P, gen.Q, gen.R, gen.ROOM
P.OWN = gen.re.compile(next(r['pattern'] for r in json.load(open(gen.REPO + '/sheets/pspi_enemies.json', encoding='utf-8'))['rows'] if r['enemy'] == 'same'), gen.re.I); STAND_IN = P.load_rules()


def code_of(area, layouts, boss, sizes=(3, 3, 3), blocks=3, boost=1, fam=0, fam2=1):
    return dict(area=area, boss=boss, blocks=blocks, sizes=list(sizes), family=fam, family2=fam2, locked=0, layouts=list(layouts), boost=boost, effects=[(0, 0, 1)] * 5, rare=1)


GATED, PERSON = 1, 35      # a boss with a gate, whose transporter stands where the last field block's way on is otherwise, and one without
assert R.boss[GATED][0] == 23 != R.boss[PERSON][0]
KEPT = []          # what gen.quest made last: the objects say which number the group at a spot has
real_build = ROOM.build
def build(q, stand_in, name): KEPT[:] = [copy.deepcopy(q)]; return real_build(q, stand_in, name)
ROOM.build = build


def parts(d, n):
    """Block n of a description by itself, its number out of the names."""
    turn = lambda r: {k: (v.replace('b%d-' % n, 'b#-') if isinstance(v, str) else v) for k, v in r.items() if k not in ('block', 'place')}
    own = lambda rows: [turn(r) for r in rows if r['block'] == n]
    block = turn(next(b for b in d['blocks'] if b['block'] == n)); block.pop('_id'); block.pop('title')
    out = {'block': block, 'doors': own(d['doors']), 'enemies': own(d['enemies']), 'boxes': own(d['boxes'])}
    for k in ('keys', 'objects', 'fences'): out[k] = own(d['mission'][k])
    return out


def spots(t, n, first):
    """A field block: each group's number in the place of its creatures; the place a player arrives at who comes back into it."""
    objs = KEPT[0]['blocks'][n - 1]['variants']['r0']['objects']; at = {}
    for o in objs:
        if o['type'] in (23, 24, 25): p = P.xyz(o['pos']); at.setdefault((p['x'], p['y'], p['z']), bytes.fromhex(o['raw'])[0x63])
    for e in t['enemies']:
        e['group'] = at[e['x'], e['y'], e['z']]
        for k in ('enemies', 'waves', 'sega', 'waveSequencing'): e.pop(k)
    s = next((o for o in objs if o['type'] == 26 and o['params']['entry'] == 1), None)
    t['entrance'] = s and dict(P.xyz(s['pos']), facing=round(s['rot'][1], 1))
    for d in t['doors']:
        if d['kind'] == 'back':
            for k in ('arriveX', 'arriveY', 'arriveZ', 'arriveFacing'): d.pop(k)
    return t


def pack():
    fields, finals = {}, {}
    for area, (zone, maps) in sorted(R.area.items()):
        for i in range(len(maps)):
            for boss in (GATED, PERSON):
                l = [i, (i + 1) % len(maps), (i + 2) % len(maps)]; d = gen.dungeon(code_of(area, l, boss), 0, 7 + i)
                if d['extra']['converter_unsure']: print('  unsure:', area, l, d['extra']['converter_unsure'])
                for n, k in enumerate(l, 1):
                    t = json.loads(json.dumps(spots(parts(d, n), n, n == 1))); key = '%d:%d:%d' % (area, maps[k], 0 if n == 1 else 2 if n == 3 and boss == GATED else 1)
                    if fields.setdefault(key, t) != t: raise SystemExit('block %s is not the same at two places' % key)
        print('area', area, gen.AREA[area], len(maps), 'maps', flush=True)
    steps = sorted({s[1] for row in R.levels for s in row if s[1] > 1})
    for boss in sorted(R.boss):
        make = lambda level: gen.dungeon(code_of(1, (0, 1, 2), boss, blocks=2, boost=level), 0, 7)
        def final(level):
            d = make(level); t = json.loads(json.dumps(parts(d, 3))); x = d['extra']
            t.update(like=x['boss']['like'], person=x['boss']['person'], numbers=[x.get('boxes', {}).get('b3-box-%d' % (i + 1), {}).get('number', 0) for i in range(len(t['boxes']))]); return t
        if len(make(1)['blocks']) != 3: print('boss', boss, gen.BOSS_NAME[boss], '| gen.py makes no arena: its discs are never given'); continue
        made = [[1, final(1)]]
        if made[0][1]['enemies']:
            for lv in steps:
                t = final(lv)
                if t != made[-1][1]: made.append([lv, t])
        finals[boss] = made; print('boss', boss, gen.BOSS_NAME[boss], '| gate', made[0][1]['like'], '| person', made[0][1]['person'], '| groups', len(made[0][1]['enemies']), 'by level', [m[0] for m in made], flush=True)
    names = {}
    for row, s in enumerate(R.levels):
        for n, lo, hi in s:
            if 0 <= n < len(Q.NAMES): names[n] = STAND_IN(Q.NAMES[s[0][0]] if s[0][0] < len(Q.NAMES) else Q.NAMES[n])      # one row, two names: ours turns into the second by itself (gen.py FIRST)
    first = lambda row: Q.NAMES[R.levels[row][0][0]]; missing = sorted({r['row'] for v in R.kinds.values() for r in v if not P.OWN.search(first(r['row'])) and STAND_IN(first(r['row'])) != 'seed-vance'}); print('no body of ours:', [first(m) for m in missing])
    boxes = json.load(open(RULES + '/boxes_ours.json', encoding='utf-8'))
    data = {'areas': {str(k): {'zone': z, 'maps': m} for k, (z, m) in R.area.items()}, 'bosses': {str(k): list(v) for k, v in R.boss.items()}, 'weight': {'%d:%d' % k: v for k, v in R.weight.items()},
            'kinds': {'%d:%d' % k: [[r['row'], r['flags']] + list(r['mem']) + list(r['each']) for r in v] for k, v in R.kinds.items()}, 'size': [R.size[i] for i in sorted(R.size)], 'groups': [list(c) + [n, f, w] for c, n, f, w in R.groups],
            'never': [list(x) for x in R.never], 'levels': [[list(s) for s in row] for row in R.levels], 'base': R.base, 'names': {str(k): v for k, v in names.items()}, 'missing': missing,
            'cut': gen.CUT, 'rare': gen.RARE, 'kind': gen.KIND, 'spawns': {'%d:%d' % (a, m): R.spawns(a, m) for a, (z, ms) in R.area.items() for m in ms},
            'fields': fields, 'finals': {str(k): v for k, v in finals.items()}, 'boxes': boxes['boxes'], 'box_rate': boxes['rate']}
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')
    with open(OUT, 'wb') as f, gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0, compresslevel=9) as z: z.write(raw)
    print(len(fields), 'blocks,', len(finals), 'arenas,', len(raw) >> 10, 'KB,', os.path.getsize(OUT) >> 10, 'KB packed')


def run_exe(exe, folder, *words):
    """The server's exe with a data folder of its own; never the live server's, whose log it would empty."""
    live = os.path.normcase(os.path.join(os.environ.get('LOCALAPPDATA', ''), 'PSUPrivateServer')); own = os.path.normcase(os.path.abspath(folder))
    if not folder or not os.path.isdir(folder) or own == live or own.startswith(live + os.sep): raise SystemExit('STOP: the exe needs a data folder of its own, not ' + repr(folder))
    subprocess.run([exe] + list(words), check=True, env=dict(os.environ, MELTY_NET_DIR=folder, PSU_TEST_DUNGEON_DATA=os.path.abspath(OUT)))


def compare(n, seed, exe):
    rng = pick.MT(seed); jobs, want = [], []
    for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'infinity_discs.json'), encoding='utf-8'))['rows']: gen.BOSS_NAME[r['boss']] = r['name']      # our sheet's words for two last forms
    for i in range(n):
        disc = i % 166 if i < 166 else rng.below(166); rank = rng.below(5); s = rng.below(1 << 31); code = gen.disc_code(disc, pick.MT(s ^ 0x5D15C)); jobs.append({'disc': disc, 'rank': gen.RANKS[rank], 'seed': s, 'throw': s ^ 0x5D15C})
        try: want.append(gen.dungeon(code, rank, s, disc))
        except SystemExit as e: want.append(str(e))
    tmp = tempfile.mkdtemp(); a, b = os.path.join(tmp, 'jobs.json'), os.path.join(tmp, 'out.json'); json.dump(jobs, open(a, 'w')); run_exe(exe, tmp, '--make-dungeons', a, b)
    got = json.load(open(b, encoding='utf-8')); bad = 0
    def diff(w, g, at=''):
        if isinstance(w, dict) and isinstance(g, dict):
            for k in sorted(set(w) | set(g)): yield from (diff(w[k], g[k], at + '/' + k) if k in w and k in g else ['%s only in %s' % (at + '/' + k, 'gen.py' if k in w else 'the server')])
        elif isinstance(w, list) and isinstance(g, list):
            if len(w) != len(g): yield '%s: %d and %d' % (at, len(w), len(g))
            else:
                for i, (x, y) in enumerate(zip(w, g)): yield from diff(x, y, '%s/%d' % (at, i))
        elif w != g or isinstance(w, bool) != isinstance(g, bool): yield '%s: %r and %r' % (at, w, g)
    for j, w, g in zip(jobs, want, got):
        if isinstance(w, dict): w['mission'] = {k: w['mission'][k] for k in ('location', 'orders', 'clearText', 'keys', 'objects', 'fences', 'ranks')}; x = w.pop('extra'); w['extra'] = {'level': x['level'], 'drop_rate': round(x['drop_rate'], 9), 'boss': {'like': x['boss']['like'], 'person': x['boss']['person']}, 'boxes': {k: v['number'] for k, v in x.get('boxes', {}).items()}}
        if isinstance(g, dict): g['extra']['drop_rate'] = round(g['extra']['drop_rate'], 9)
        d = list(diff(w, g)) if type(w) == type(g) else ['gen.py: %.80s, the server: %.80s' % (w, g)]
        if d: bad += 1; print('  ', j, len(d), 'differences:', '; '.join(d[:4]))
    print('%s: %d dungeons, %d differ (%d discs, %d areas, ranks %s)' % ('FAIL' if bad else 'PASS', n, bad, len({j['disc'] for j in jobs}), len({w['code']['area'] for w in want if isinstance(w, dict)}), sorted({j['rank'] for j in jobs}))); sys.exit(bool(bad))


if __name__ == '__main__': pack() if args[:1] == ['pack'] else compare(int(args[1]), int(args[2]), args[3]) if args[:1] == ['compare'] else sys.exit(__doc__)
