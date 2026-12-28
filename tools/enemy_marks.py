"""Sega's leader mark and switched-on parts of the creatures of our missions, into sheets/enemy_marks.json (added 2026-12-27; dev tool, never shipped, reads only).
An entry of Sega's enemy file (enemy00_<map>_r<layout>, 0x24 bytes) has five switches at +4 to +8: 0 leader, 1 to 4 parts of the body or things it carries (82348E10). The creature shows the parts that are on
(+319, 8 a part), and Sega's server multiplies its numbers for each switch that is on: Param file, root +4, five rows of 0x48, at +C ATP, DFP, ATA, EVP, STA, luck, TP, MST, element percent (823AC328, used by 823AD088 and
823AD920, the switches out of the creature's state, bits 16 to 20 of its word +8). A leader's entry is always one creature. A part can break off below a share of health (row +0, a switch the game's own 823346D0 looks at),
but that share is FFFF, never, for every creature of the beta and of AOTI.
Which entry is ours: our fights hold what the waves team made of Sega's entries, one row each (tools/psuteam/set_waves_all.py, a group's "sega"): the same fight, found by its place in the same block of the same quest, has to
give the same rows again, creature, how many and start settings; only then its switches count. Everything else is listed and gets none.
usage: python -X utf8 tools/enemy_marks.py <psuteam's map.json> <folder of the cached quests> <params folder with found.json> <types.json of our own types> <DATA folder of the patched game> <AOTI's enemy files> <report.json> [mongo host:port] [database base]"""
import collections, concurrent.futures as cf, glob, gzip, importlib.util, json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; SHEET = os.path.join(HERE, '..', 'sheets', 'enemy_marks.json')
STATS = ('atp', 'dfp', 'ata', 'evp', 'sta', 'luck', 'tp', 'mst', 'element'); START = ('at0A', 'at0C', 'at0E', 'at1A', 'at1C', 'at1E'); WAVE, ALL = 10, 29
near = lambda g, s: abs(s[1] - g['x']) < .7 and abs(s[2] - g['z']) < .7


def quest(job):
    """One quest's fights: {(zone, map): {layout: [[group, x, z, [[delay, formation, at once, [[row, count, starts, switches] ...]] ...]] ...]}}"""
    src, cache = job; import afs, online_lobbies as OL, quests as Q, quests360 as Q3
    path = (lambda t, i: json.loads(t[i:t.index('"', i + 1) + 1]))(*(lambda t: (t, t.index('"path": "') + 8))(gzip.open(os.path.join(cache, src + '.json.gz'), 'rt', encoding='utf-8').read(3000))); pc = src.startswith('pc'); e = '<' if pc else '>'
    ents = {n: (o, s) for n, o, s in afs.afs(path)}; f = open(path, 'rb'); out = {}; H = lambda b, o, t='h': struct.unpack_from(e + t, b, o)[0]
    for n in sorted(ents):
        m = re.match(r'zone(\d+)_ae\.nbl$', n)
        if not m: continue
        z = int(m[1]); f.seek(ents[n][0]); zp = (OL.package if pc else Q3.package)(f.read(ents[n][1]))
        for s in zp:
            m = re.match(r'set\d*_r(\d+)\.rel$', s)
            if not m: continue
            lay = m[1]; area, maps = Q.read_set(zp[s])
            for mp, block in maps.items():
                F = next((zp[x] for x in ('enemy00_%04d_r%s%s' % (mp, lay, x) for x in ('.xnr', '.ynr')) if x in zp), None) or next((zp[x] for x in ('enemy%02d_%04d_r%s%s' % (z, mp, lay, x) for x in ('.xnr', '.ynr')) if x in zp), None)
                if F is None: continue
                r = F.root(); gp, gc = F.p(r), F.u32(r + 4); by = {}
                for g in range(gc if gp is not None else 0):
                    ga = gp + 0x18 * g; hp, wp, lp, lc = F.p(ga), F.p(ga + 8), F.p(ga + 0x10), F.u16(ga + 0x14); W = []
                    for w in range(lc if lp is not None else 0):
                        ep, ec = F.p(lp + 8 * w), F.u16(lp + 8 * w + 4); R = []
                        for i in range(ec if ep is not None else 0): h = F.d[ep + 0x24 * i:ep + 0x24 * i + 0x24]; R.append([H(h, 0, 'H'), H(h, 0x10, 'H'), [H(h, o) for o in (0xA, 0xC, 0xE, 0x1A, 0x1C)] + [int.from_bytes(h[0x1E:0x20], 'big')], [int(x != 0) for x in h[4:9]]])
                        if R: W.append([F.u16(wp + 0x10 * w + 2), F.u16(wp + 0x10 * w + 4), F.u16(wp + 0x10 * w + 6), R])
                    by.setdefault(F.u16(hp), W)
                G = [[by_id, round(o['pos'][0], 3), round(o['pos'][2], 3), by[by_id]] for o in block['objects'] if o['type'] in (23, 24, 25) for by_id in [bytes.fromhex(o['raw'].replace(' ', ''))[0x63]] if by.get(by_id)]
                if G: out.setdefault('%d,%d' % (z, mp), {})[lay] = G
    return src, out


def made(waves):
    """Sega's entries as the rows of a saved fight: a wave of more than 10 goes on in the next, more than 29 are left out (set_waves_all.py made()). [(row, count, starts, switches)]"""
    T = []; total = 0
    for d, f, m, R in waves:
        n = 0
        for row, c, s, sw in R:
            c = max(1, c)
            while c:
                k = min(c, WAVE - n, ALL - total)
                if total >= ALL: break
                if k == 0: n = 0; continue
                T.append((row, k, s, sw)); n += k; total += k; c -= k
    return T


def numbers(params, types, data, aoti):
    """{kind: [name, five rows of nine numbers, where from]}, AOTI's file where it has one, else the beta's or the pack our own type brings."""
    spec = importlib.util.spec_from_file_location('nbl', os.path.join(HERE, 'nbl.py')); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N); found = json.load(open(os.path.join(params, 'found.json'))); names = {}
    def rows(d, pos):
        u = lambda o: struct.unpack_from('>I', d, o)[0]; at = u(u(8) + 4) - pos; share = [struct.unpack_from('>H', d, at + 0x48 * i)[0] for i in range(5)]
        assert all(s in (0, 0xFFFF) for s in share), share      # no part breaks off
        return [[round(x, 4) for x in struct.unpack_from('>9f', d, at + 0x48 * i + 0xC)] for i in range(5)]
    for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'enemy_forms.json'), encoding='utf-8'))['rows']: names.setdefault(r['kind'], r['name'])
    packs = {t['kind']: t['pack'] for t in json.load(open(types, encoding='utf-8')).values()}; theirs = {}
    for f in sorted(glob.glob(os.path.join(aoti, 'su_en_*.nbl'))):
        a = N.part(open(f, 'rb').read())
        for x in a['files']:
            if re.match(r'Param[A-Z]\w+\.ynr$', x['name']) and not x['name'].startswith('ParamServer'): theirs.setdefault(x['name'][5:-4], (rows(a['body'][x['pos']:x['pos'] + x['size']], x['pos']), os.path.basename(f)))
    out = {}
    for k, n in sorted(names.items()):
        if n in theirs: out[k] = [n, theirs[n][0], 'AOTI ' + theirs[n][1]]
        elif k in packs: a = N.read(os.path.join(data, packs[k])); x = [x for x in a['files'] if re.match(r'(Param.+|p)\.ynr$', x['name'])][0]; out[k] = [n, rows(a['body'][x['pos']:x['pos'] + x['size']], x['pos']), 'AOTI ' + packs[k]]
        elif n in found: out[k] = [n, rows(open(os.path.join(params, 'Param%s.ynr' % n), 'rb').read(), found[n]['pos']), 'beta Param%s.ynr' % n]
    return out


def main():
    MAP = json.load(open(sys.argv[1], encoding='utf-8')); cache, params, types, data, aoti, report = sys.argv[2:8]; host, _, port = (sys.argv[8] if len(sys.argv) > 8 else '127.0.0.1:27017').partition(':'); base = sys.argv[9] if len(sys.argv) > 9 else 'PSU'
    from mission_drops import Mongo
    mg = Mongo(host, int(port)); db = base + '-Missions'; slug = lambda n: re.sub('-+', '-', ''.join(c if c.isalnum() else '-' for c in n.lower())).strip('-'); kinds = numbers(params, types, data, aoti)
    forms = collections.defaultdict(set)      # an enemy level table row -> the kinds it can be
    for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'enemy_forms.json'), encoding='utf-8'))['rows']: forms[r['row']].add(r['kind'])
    parts = {r['kind']: sum(1 << p for p in r['parts']) for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'enemy_parts.json'), encoding='utf-8'))['rows']}; usual = lambda row: {parts.get(k, 0) for k in forms[row]}
    ours = {r['id']: r['row'] for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'enemies.json'), encoding='utf-8'))['rows']}
    real = lambda row: 257 if row == 117 else 256 + row + (9 if row < 117 else 8) if row >= 85 else row      # the PC's table goes on past the 360's 85 rows with the kinds from 94 up (AOTI 360's own table); ours are rows of their own, 256 + the kind; 117 is Vanda Orga, kind 1, in between
    srcs = sorted({m['source'] for m in MAP.values() if m.get('source')}); SEGA = {}
    with cf.ProcessPoolExecutor(6) as ex:
        for s, o in ex.map(quest, [(s, cache) for s in srcs]): SEGA[s] = o
    rows, left, seen, plain, plain_in = [], [], collections.Counter(), collections.Counter(), collections.defaultdict(set); changes = lambda row, sw: any(on and any(v != 1 for v in kinds[k][1][i]) for k in forms[row] if k in kinds for i, on in enumerate(sw))
    for m in sorted(mg.find(db, 'Missions'), key=lambda m: m['_id']):
        name = m['_id']; v = MAP.get(name)
        if not m.get('enabled') or not v or not v.get('source'): continue
        S = SEGA[v['source']]; blocks = {b['block']: b['map'] for b in mg.find(db, name + ' - Blocks')}; own = {g['_id']: g for g in mg.find(db, name + ' - Enemies')}
        def take(g, block, lay, spawn):
            b = v['blocks'].get(str(block))
            if not b or b['map'] != blocks.get(block) or not b.get('sega'): seen['no block of Sega\'s'] += 1; return
            G = [s for s in S.get(b['sega'], {}).get(lay, []) if near(g, s)]; mine = [x for w in (g.get('waves') or [{'enemies': g.get('enemies', [])}]) for x in w['enemies']]; starts = (g.get('sega') or {}).get('starts') or []; marked = False
            for s in G:
                T = made(s[3]); marked |= any(any(t[3]) for t in T)
                if len(T) != len(mine) or len(starts) != len(mine): continue
                if any(int(x['count']) != t[1] or [int(st[k]) for k in START] != t[2] for x, st, t in zip(mine, starts, T)): continue
                T = [(real(t[0]),) + t[1:] for t in T]; same = [ours.get(x['enemy']) == t[0] for x, t in zip(mine, T)]; sw = []
                for x, t, ok in zip(mine, T, same):
                    on = t[3] if ok else None      # another creature stands in for Sega's: none of its marks
                    if on and on[0] and t[1] != 1: left.append([name, spawn, x['enemy'], 'a leader of more than one']); on = [0] + on[1:]
                    if not ok and any(t[3]): left.append([name, spawn, x['enemy'], 'stands in for row %d' % t[0]])
                    sw.append(on)
                seen['fights matched'] += 1; seen['entries'] += len(T); seen['creatures'] += sum(t[1] for t in T); seen['marked creatures'] += sum(t[1] for t, x in zip(T, sw) if x and any(x)); seen['with other numbers'] += sum(t[1] for t, x in zip(T, sw) if x and changes(t[0], x))
                if lay == '0':      # what a play without a random layout has (added 2026-12-27)
                    for w, n in (('in all', sum(t[1] for t in T)), ('with a switch on', sum(t[1] for t, x in zip(T, sw) if x and any(x))), ('with other numbers', sum(t[1] for t, x in zip(T, sw) if x and changes(t[0], x)))): plain[w] += n; plain_in[w].update([name] * bool(n))
                on = [-1 if x is None else sum(b << i for i, b in enumerate(x)) for x in sw]
                if any(o >= 0 and (usual(t[0]) != {o} or changes(t[0], x)) for o, t, x in zip(on, T, sw)): rows.append({'fight': spawn, 'mission': name, 'who': ' '.join('%s*%d' % (x['enemy'], t[1]) for x, t in zip(mine, T)), 'on': on, 'counts': sum(t[1] for t, x in zip(T, sw) if x and changes(t[0], x)), 'layout': lay, 'levels': [t[0] for t in T]})
                return
            seen['fights not the same' if G else 'fights not at that place'] += 1
            if marked: left.append([name, spawn, '', 'the fight is not as in Sega\'s file, which marks some of it'])
        for i, g in sorted(own.items()): take(g, g['block'], '0', slug(name) + '-' + i)
        for r in mg.find(db, name + ' - Layouts'):
            for b in r['blocks']:
                for g in b['groups']:
                    if g['id'] in own: take(dict(own[g['id']], **{k: x for k, x in g.items() if k != 'id'}), b['block'], str(r['layout']), slug('%s layout z%d r%d' % (name, r['zone'], r['layout'])) + '-' + g['id'])
    K = [{'kind': k, 'name': n, 'switch': i, **{s: x for s, x in zip(STATS, r[i]) if x != 1}, 'source': src} for k, (n, r, src) in kinds.items() for i in range(5) if any(x != 1 for x in r[i])]
    json.dump({'rows': rows, 'left': left, 'seen': seen, 'kinds': {k: v for k, v in kinds.items()}}, open(report, 'w', encoding='utf-8'), ensure_ascii=False)
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f:
        head = json.dumps({'sheet': 'enemy_marks', 'about': ABOUT, 'columns': ['kind', 'name', 'switch', *STATS, 'source']}, ensure_ascii=False, indent=1); line = lambda L: ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in L)
        f.write(head[:-2] + ',\n "rows": [\n' + line(K) + '\n ],\n "fights": [\n' + line([{k: r[k] for k in ('fight', 'who', 'on')} for r in rows]) + '\n ]\n}\n')
    print(len(rows), 'fights written;', dict(seen)); print('first layouts only:', {w: '%d creatures in %d missions' % (n, len(plain_in[w])) for w, n in plain.items()}); print('left out', len(left), collections.Counter(x[3].split(' for')[0] for x in left)); print(len(K), 'rows of numbers')


ABOUT = ("Sega's leader mark and switched-on parts of the creatures of our missions (user, 2026-12-27: 'yes all questions about segas way do it and build it'). Written by tools/enemy_marks.py. fights: one of our enemy groups (its place's name and id), "
         "who: its rows as they are now, creature*how many; the marks count only while they are; on: for each row Sega's switches, 1 leader, 2 part 1, 4 part 2, 8 part 3, 16 part 4 (bytes +4 to +8 of its entry in the enemy file); -1: Sega's file has another creature there, it stays as enemy_parts says. "
         "A fight that isn't here has nothing but what enemy_parts gives. rows: what a switch multiplies a creature's numbers by, by the number the game knows it by (Param file, root +4, 823AC328): 0 is the leader; what is not named stays. sta (stamina) is in Sega's files, but their server never reads it, and so doesn't ours. damage_rules creature_marks 0: neither the numbers nor the switches.")
if __name__ == '__main__': main()
