"""Technics of the PSP games (Phantasy Star Portable 2, Infinity) our game never had (added 2026-12-26, 'there are some exclusive PSPI photon arts for weapons, lets import those buddy'). What each is stands in
sheets/pspi_technics.json, with the rule for its numbers; this tool makes the game's files, the other sheets' rows and the program's part from it.
usage: python -X utf8 tools/pspi_technics.py make    <scratch> <folder>     technics.json and effects/: what go writes (scratch: Infinity's effects, E:/PSU backups/pspiarts-scratch)
       python -X utf8 tools/pspi_technics.py release <folder> <version>     copied once to E:/PSU backups/pspitechnics-release/<version>
       python -X utf8 tools/pspi_technics.py check|go|undo <folder> [--data <DATA>] [--locked] [--held-checked] [--all]
       python -X utf8 tools/pspi_technics.py sheets                         their rows in photon_arts, item_details, item_values, item_catalog, shop_items
       python -X utf8 tools/pspi_technics.py patch                          the rows technics-* of sheets/game_patch.json (then tools/gen.py)

What a technic is in the files (psu_demo.pe):
 - itemTechParam_0N (N = element): root {tiers 3, kinds, entries of 0x14 (first bytes: class and what it does, u16; up and forward /100; three sound words), rows of 0x20 (tiers x kinds: targets, 1/30 s between
   hits, five numbers, power, growth, 0, experience, step, PP, status, its level, reaction, tier, 0, casting time, gesture, rest)} (823E07B8, 823E08A8). A technic's number = (element - 1) x 10 + kind + 1; the program
   takes 1-56, 57 with the patch rows technics-number-*. Light has 7 kinds and Dark and Earth 6: the file grows.
 - itemTechList: the technics' table, a word a level step {entry of xf_ItemTechAll, first part name}. As with the PSP skills the parts carry names the program knows from other archives; it looks a part up in the
   technic's own archive only (821A5B90).
 - its name and explanation: ItemAbilityText group 22 + element; both groups grow (the explanations as a copy behind the last entry, tools/item_explain.py tells why)."""
import json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pspi_arts as G, unused_weapons as U, pc_items as P, item_explain as X, pspi_clothes as C      # noqa: E401, E402
E, SHEET = G.E, os.path.join(P.SHEETS, 'pspi_technics.json')
TAG, KEPT, RELEASES, KEY = 'tools/pspi_technics.py', 'PSPI technics backup', 'E:/PSU backups/pspitechnics-release', 0x50535454
ELEMENT = {1: '01Fire', 2: '02Ice', 3: '03Thunder', 4: '04Earth', 5: '05Light', 6: '06Dark'}; ENTRY, ROW, EMPTY = 0x14, 0x20, bytes(8) + b'\xff' * 12


def sheet(): return json.load(open(SHEET, encoding='utf-8'))
def wanted_rows(): return [r for r in sheet()['rows'] if r['on']]
def row_bytes(t):
    """A level step's row of 0x20 bytes. At a place and more than one hit: Infinity's row says how often (+1, 1/30 s) and how long (+4, 1/100 s); ours says 1, and +4 how long, +0xA how often, both in 1/30 s (patch row technics-again-*)."""
    if t.get('lasts'): t = {**t, 'plus1': 1, 'words': [t['words'][0], round(t['words'][1] * .3), t['words'][2], t['words'][3], t['plus1']]}
    if t.get('ours'): t = {**t, **dict(zip(('targets', 'plus1', 'words'), t['ours']))}      # a kind of technic of its own: the columns as tools/pspi_technic_ring_beams.py reads them
    return struct.pack('>BB5hHBBIHH', t['targets'], t['plus1'], *t['words'], t['attack'], t['attack_growth'], 0, t['exp'], t['exp_step'], t['pp']) + bytes([t['status'], t['status_level'], t['reaction'], *t['cast']])


# ---------------------------------------------------------------- made from the sheet and the scratch folder
def archive(scratch, r, step, take, said):
    """one level step's effect archive, its parts under names the program knows: the bytes, how many parts"""
    files, pics = E.convert(scratch, 'technic_%02d_%d' % (r['number'], step + 1), take, {}, 0, said, beta=E.shared_sizes(P.DATA)); by = {f[1]: f for f in files}; dats = sorted((f[1] for f in files if f[1].endswith('.dat')), key=lambda n: '_lazer_beam_' in n or '_fire_dress_' in n); new = []      # the program asks by number: Foverse first the ring, then the start's flames; Nagrants first the start, then the beam
    first = {'Foverse': ['eff_th_fire_ball_', 'eff_th_fire_dress_'], 'Nagrants': ['eff_th_light_lazer_st_', 'eff_th_light_lazer_beam_']}.get(r['name'])
    if first and [d[:len(f)] for d, f in zip(dats, first)] != first: raise SystemExit('%s: the parts are %s' % (r['name'], dats))
    for i, d in enumerate(dats): new.append(E.entry(G.PART_NAMES[i] + '.dat', by[d][2], [])); q = by[d[:-4] + '.ynt']; new.append(E.entry(G.PART_NAMES[i] + '.ynt', q[2], q[3]))
    gone = {d[:-4] + e for d in dats for e in ('.dat', '.ynt')}; return E.pack(new + [f for f in files if f[1] not in gone], pics, KEY ^ r['number'] << 8 ^ step), len(dats)


def make(scratch, folder):
    out, sizes = [], E.shared_sizes(P.DATA); shutil.rmtree(os.path.join(folder, 'effects'), ignore_errors=True); os.makedirs(os.path.join(folder, 'effects'))
    for r in wanted_rows():
        effects, said = [], []
        for step in range(3):
            name = 'eff_psp_technic_%02d_L%d.nbl' % (r['number'], step + 1); path = os.path.join(folder, 'effects', name); lack = set()
            while True:                                                       # what lies in Infinity's shared archive and the beta's lacks comes along in the technic's own
                said = []; raw, parts = archive(scratch, r, step, {'shared_pictures': sorted(lack)} if lack else {}, said); open(path, 'wb').write(raw); bad = E.picture_problems([path], set(sizes)); more = {b.split('names the picture ')[1].split(',')[0] for b in bad if 'names the picture ' in b} - lack
                if not more: break
                lack |= more
            bad += E.cell_problems([path], sizes)
            if bad: raise SystemExit(r['name'] + ':\n  ' + '\n  '.join(bad))
            effects.append({'file': name, 'sum': C.sha(raw), 'parts': parts, 'with': sorted(lack)})
        s = sheet(); out.append({'code': r['code'], 'name': r['name'], 'family': r['family'], 'kind': r['kind'], 'number': r['number'], 'entry': r['entry'], 'rows': b''.join(map(row_bytes, r['tiers'])).hex(), 'effects': effects, 'price': s['price'], 'rarity': s['rarity'],
                                 'texts': {l: [r['names'].get(l, r['name']), r['explain'][l]] for l in U.LANGS}, 'sheet': r}); print(r['code'], r['name'], [(e['file'], e['parts'], e['with']) for e in effects], '; '.join(said))
    json.dump(out, open(os.path.join(folder, 'technics.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def wanted(folder):
    w = json.load(open(os.path.join(folder, 'technics.json'), encoding='utf-8'))
    for o in w:
        for e in o['effects']:
            e['raw'] = open(os.path.join(folder, 'effects', e['file']), 'rb').read()
            if C.sha(e['raw']) != e['sum']: raise SystemExit(e['file'] + ' is not the one make wrote')
    return w


def release(folder, version):
    to = os.path.join(RELEASES, version)
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    want = wanted(folder)
    if [o['sheet'] for o in want] != wanted_rows(): raise SystemExit('the folder is not what sheets/pspi_technics.json says now: run make again')
    shutil.copytree(folder, to); json.dump({'version': version, 'technics': [o['name'] for o in want]}, open(os.path.join(to, 'release.json'), 'w'), indent=1); print(len(want), 'technics in', to)


# ---------------------------------------------------------------- the game's files
class Game(G.Game):
    def element(self, f): return P.by_name(self.param, 'itemTechParam_' + ELEMENT[f])
    def technic(self, f, k):
        """(entry, its three rows) of a kind, None past the file's kinds"""
        x = self.element(f); r = x.root()
        if k >= x.u32(r + 4): return None
        a, t = x.u32(r + 8) + ENTRY * k, x.u32(r + 12) + 3 * ROW * k; return bytes(x.d[a:a + ENTRY]), bytes(x.d[t:t + 3 * ROW])
    def step(self, number, i): f = P.by_name(self.param, 'itemTechList'); a = f.u32(f.root()) + ((number - 1) * 3 + i) * 4; return bytes(f.d[a:a + 4])
    def step_set(self, number, i, b): f = P.by_name(self.param, 'itemTechList'); a = f.u32(f.root()) + ((number - 1) * 3 + i) * 4; f.d[a:a + 4] = b
    def lines(self, l, code): n, g, i = P.text_place(code); f = next(f for f in self.texts[l] if f.name == P.lang_file(n, l)); return f, P.text_groups(bytes(f.d)), g, i


def grow_param(g, fam, kinds):
    """The element's file with that many kinds; the new ones are empty."""
    f = g.element(fam); r = f.root(); n = f.u32(r + 4)
    if n >= kinds: return
    f.insert(f.u32(r + 8) + ENTRY * n, EMPTY * (kinds - n)); r = f.root(); f.insert(f.u32(r + 12) + 3 * ROW * n, bytes(3 * ROW * (kinds - n)), keep=()); r = f.root(); f.set32(r + 4, kinds)


def grow_names(g, codes, own):
    """a name line for every one of these codes"""
    for l in U.LANGS:
        for c in codes:
            f, gs, a, i = g.lines(l, c)
            if i >= len(gs[a]): own.setdefault('lines %s %s %d' % (l, f.name, a), len(gs[a])); gs[a] += [''] * (i + 1 - len(gs[a])); f.d = bytearray(P.text_write(bytes(f.d), gs))


def shrink_names(g, own):
    for q, n in own.items():
        w = q.split()
        if w[0] == 'lines':
            f = next(f for f in g.texts[w[1]] if f.name == w[2]); gs = P.text_groups(bytes(f.d)); a = int(w[3])
            while len(gs[a]) > n and not gs[a][-1].strip(): gs[a].pop()
            f.d = bytearray(P.text_write(bytes(f.d), gs))


def grow_texts(g, codes, own, rep):
    """A name line and an explanation entry for every one of these codes. A group of explanations that is too short is copied behind the last entry, with empty ones after it, and the index points there."""
    grow_names(g, codes, own)
    parts = {l: X.afs_parts(g.raw[U.EXPL[l]]) for l in U.LANGS}; count = len(parts['AE'][0]); need = {}
    for c in codes:
        n, a, i = P.text_place(c); k = P.EXPLAIN_LISTS.index(n)
        if i >= g.index.size(k, a, count): need[k, a] = max(need.get((k, a), 0), i + 1)
    if not need: return
    if any(len(p[0]) != count for p in parts.values()): raise SystemExit('the explanation archives differ in length; nothing changed')
    at = count; empty = X.entry_bytes('')
    for (k, a), n in sorted(need.items()):
        first, size = g.index.first(k, a), g.index.size(k, a, count)
        if at + n > X.CAP: raise SystemExit('the explanation archives have no room; nothing changed')
        for l in U.LANGS: p = parts[l][0]; p.extend(p[first:first + size] + [empty] * (n - size))
        own.setdefault('group %d %d' % (k, a), [first, at, n]); own['group %d %d' % (k, a)][1:] = [at, n]; g.index.set_first(k, a, at); rep.append('explanations: group %d of list %d has %d entries now, from %d' % (a, k, n, at)); at += n
    for l in U.LANGS: g.raw[U.EXPL[l]] = X.afs_build(parts[l][0], parts[l][1], l)
    g.grown = True; g.index = X.Index(P.by_name(g.param, 'itemExplaneIndex'), g.orig(g.data))


def shrink_texts(g, codes, own, rep):
    """grow_texts backwards, as far as nobody else built on it."""
    parts = {l: X.afs_parts(g.raw[U.EXPL[l]]) for l in U.LANGS}; blanks = lambda at, n0, n: all(X.blank(X.entry_text(g.entries[l].get(e) or parts[l][0][e])) for l in U.LANGS for e in range(at + n0, at + n)); empty = X.entry_bytes('')
    for q, (first, at, n) in sorted(((q, v) for q, v in own.items() if q.startswith('group ')), key=lambda x: -x[1][1]):
        k, a = map(int, q.split()[1:]); size = g.orig(g.data)[0].size(k, a, g.orig(g.data)[1])
        if g.index.first(k, a) != at or not blanks(at, size, n): rep.append('the longer group %d of explanations stays: something else uses it' % a); continue
        g.index.set_first(k, a, first)
        if all(len(p[0]) == at + n for p in parts.values()): [p[0].__delitem__(slice(at, None)) for p in parts.values()]
        else:      # another tool's stand behind: ours are emptied, or the list before would seem to go on with them (2026-12-27)
            for l in U.LANGS:
                for e in range(at, at + n): parts[l][0][e] = empty; g.entries[l].pop(e, None)
            rep.append('the %d explanations from %d on are empty now and stay, since another tool put some behind them' % (n, at))
        g.entries = {l: {e: b for e, b in v.items() if e < len(parts[l][0])} for l, v in g.entries.items()}
    for l in U.LANGS: g.raw[U.EXPL[l]] = X.afs_build(parts[l][0], parts[l][1], l)
    g.grown = True; g.index = X.Index(P.by_name(g.param, 'itemExplaneIndex'), g.orig(g.data))
    shrink_names(g, own)


def finish(g):
    raw = dict(g.raw); g.finish()
    if getattr(g, 'grown', False): [g.new.setdefault(U.EXPL[l], raw[U.EXPL[l]]) for l in U.LANGS]


def add_effect(g, name, raw, own, rep, c):
    """an archive at the end of xf_ItemTechAll, or the one there renewed: its entry"""
    entries = [C.afs_name(n) for n in g.tech_names]
    if name not in entries:
        if len(g.tech) >= G.A.TECH_COUNT: raise SystemExit('%s is full (%d); nothing changed' % (G.TECH, G.A.TECH_COUNT))
        row = bytearray(g.tech_names[-1]); row[:32] = name.encode().ljust(32, b'\0'); row[0x2C:0x30] = struct.pack('<I', len(raw)); g.tech.append(raw); g.tech_names.append(bytes(row)); rep.append('%s: effect %s, entry %d' % (c, name, len(g.tech) - 1)); entries.append(name)
    i = entries.index(name)
    if g.tech[i] != raw:
        if own.get('effect ' + name) != C.sha(g.tech[i]): raise SystemExit(name + ' is there and is another file; nothing changed')
        row = bytearray(g.tech_names[i]); row[0x2C:0x30] = struct.pack('<I', len(raw)); g.tech[i], g.tech_names[i] = raw, bytes(row); rep.append('%s: effect renewed' % name)
    own['effect ' + name] = C.sha(raw); return i


def item(g, o, own, rep):
    """stars, price, name and explanation of a disk"""
    c = o['code']; U.rarity(g, c, o['rarity'], own, rep); U.price(g, c, o['price'], own, rep)
    for l, (name, text) in o['texts'].items():
        have, said = g.text(l, c), g.explain(l, c)
        if have != name:
            if have and own.get('name %s %s' % (l, c), [0, 0])[1] != have: raise SystemExit('%s is called %r (%s); nothing changed' % (c, have, l))
            own['name %s %s' % (l, c)] = [own.get('name %s %s' % (l, c), [have])[0], name]; g.set_text(l, c, name)
        if said != text:
            if not X.blank(said) and own.get('explain %s %s' % (l, c), [0, 0])[1] != said: raise SystemExit('%s has a text already (%s): %r; nothing changed' % (c, l, said))
            at, size = P.read_afs(g.raw[U.EXPL[l]])[0][g.entry(c)]; own['explain %s %s' % (l, c)] = [own.get('explain %s %s' % (l, c), [g.raw[U.EXPL[l]][at:at + size].hex()])[0], text]; g.entries[l][g.entry(c)] = X.entry_bytes(text); rep.append('%s: name and explanation (%s)' % (c, l))


def item_out(g, c, own):
    if g.common.get(c) == own.get('stars ' + c): g.common.set(c, 0xC0)
    slot, key = P.value_slot(g.values, c); m, a = g.values.u16(slot), g.values.u32(slot + 4); ks = [g.values.u32(a + 8 * i) for i in range(m)]
    if key in ks and g.values.u32(a + 8 * ks.index(key) + 4) == own.get('price ' + c): C.cut(g.values, a + 8 * ks.index(key), 8); slot, _ = P.value_slot(g.values, c); g.values.set16(slot, m - 1)
    for l in U.LANGS:
        x, y = own.get('name %s %s' % (l, c)), own.get('explain %s %s' % (l, c))
        if x and g.text(l, c) == x[1]: g.set_text(l, c, x[0])
        if y and g.explain(l, c) == y[1]: g.entries[l][g.entry(c)] = bytes.fromhex(y[0])


def item_wrong(g, o):
    c = o['code']; bad = ['rarity or price'] if g.common.get(c) != o['rarity'] or P.value_get(g.values, c)[0] != o['price'] else []
    return bad + ['name or explanation (%s)' % l for l, (name, text) in o['texts'].items() if g.text(l, c) != name or g.explain(l, c) != text]


def put(g, want, st):
    rep, own = [], st.setdefault('own', {}); grow_texts(g, [o['code'] for o in want], own, rep)
    for o in want:
        c, f, k = o['code'], o['family'], o['kind']; entry, rows = bytes.fromhex(o['entry']), bytes.fromhex(o['rows']); have = g.technic(f, k); own.setdefault('kinds %d' % f, g.element(f).u32(g.element(f).root() + 4)); grow_param(g, f, k + 1)
        if g.technic(f, k) != (entry, rows):
            was = g.technic(f, k); key = 'row %d %d' % (f, k)
            if was[0][0] and own.get(key, [0, 0])[1] != C.sha(was[0] + was[1]): raise SystemExit('itemTechParam holds another technic at %s; nothing changed' % c)
            own[key] = [own.get(key, [(was[0] + was[1]).hex()])[0], C.sha(entry + rows)]; x = g.element(f); r = x.root(); a, t = x.u32(r + 8) + ENTRY * k, x.u32(r + 12) + 3 * ROW * k; x.d[a:a + ENTRY] = entry; x.d[t:t + 3 * ROW] = rows; rep.append('%s %s: its numbers' % (c, o['name']))
        for i, e in enumerate(o['effects']):
            at = struct.pack('>HH', add_effect(g, e['file'], e['raw'], own, rep, c), G.FIRST_PART); now = g.step(o['number'], i)
            if now != at:
                if now != b'\xff' * 4: raise SystemExit('itemTechList holds %s for %s; nothing changed' % (now.hex(), c))
                g.step_set(o['number'], i, at); rep.append('%s: itemTechList %s' % (c, at.hex()))
        item(g, o, own, rep)
    finish(g); return rep


def problems(g, want):
    bad, entries = [], [C.afs_name(n) for n in g.tech_names]
    for o in want:
        say = lambda t: bad.append('%s %s: %s' % (o['code'], o['name'], t))
        if g.technic(o['family'], o['kind']) != (bytes.fromhex(o['entry']), bytes.fromhex(o['rows'])): say('numbers')
        for i, e in enumerate(o['effects']):
            if e['file'] not in entries or g.tech[entries.index(e['file'])] != e['raw']: say('no effect ' + e['file'])
            elif g.step(o['number'], i) != struct.pack('>HH', entries.index(e['file']), G.FIRST_PART): say('itemTechList')
        [say(x) for x in item_wrong(g, o)]
    return bad


def everything(g, want, skip_tables=()):
    """All the files say about the rest: must be the same before and after."""
    codes = {o['code'] for o in want}; files = {e['file'] for o in want for e in o['effects']}; out = G.others(g, []); places = {P.text_place(c) for c in codes}
    out['stars'] = {q: v for q, v in out['stars'].items() if '%02x%02x%02x%02x' % (q[0], q[2], q[3], q[1]) not in codes}; out['prices'] = {q: v for q, v in out['prices'].items() if '%08x' % q[2] not in codes}
    out['effects'] = {n: s for n, s in out['effects'].items() if n not in files}; out['tables'] = {n: s for n, s in out['tables'].items() if not n.startswith(('itemExplaneIndex', *skip_tables))}
    count = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); mine = {(P.EXPLAIN_LISTS.index(P.text_place(c)[0]), *P.text_place(c)[1:]) for c in codes}
    for l in U.LANGS:
        d = g.raw[U.EXPL[l]]; ents = P.read_afs(d)[0]; told = {}
        for k in range(8):
            for a in range(g.index.n[k]):
                f = g.index.first(k, a)
                for i in range(g.index.size(k, a, count)):
                    t = X.entry_text(d[ents[f + i][0]:sum(ents[f + i])]) if f + i < len(ents) else None
                    if (k, a, i) not in mine and not X.blank(t): told[k, a, i] = t
        out['texts ' + l] = told; out['names ' + l] = {q: s for q, s in out['names ' + l].items() if s.strip() and (q[0].replace('_%s.' % l, '_AE.'), *q[1:]) not in places}
    return out


def others(g, want):
    out = everything(g, want, ('itemTechParam_',)); at = {(o['family'], o['kind']) for o in want}; steps = {(o['number'] - 1) * 3 + i for o in want for i in range(3)}
    out['technics'] = {(f, k): repr(g.technic(f, k)) for f in ELEMENT for k in range(10) if (f, k) not in at and g.technic(f, k) and g.technic(f, k) != (EMPTY, bytes(3 * ROW))}; out['tech list'] = [x if i not in steps else '' for i, x in enumerate(out['tech list'])]
    x = P.by_name(g.param, 'itemTechParam_11EnemyB'); out['enemies'] = C.sha(bytes(x.d)); return out


def effects_out(g, files, rep):
    entries = [C.afs_name(n) for n in g.tech_names]; n = len(entries)
    while n and entries[n - 1] in files: n -= 1
    if n < len(entries): g.tech, g.tech_names = g.tech[:n], g.tech_names[:n]; rep.append('%d effects out' % (len(entries) - n))
    left = [e for e in entries[:n] if e in files]
    if left: rep.append('effects that stay, since another tool put entries behind them: ' + ', '.join(left))


def take_out(g, st, want):
    own, rep = st.get('own', {}), []; entries = [C.afs_name(n) for n in g.tech_names]
    for o in want:
        c, f, k = o['code'], o['family'], o['kind']; v = own.get('row %d %d' % (f, k)); now = g.technic(f, k)
        if not v or not now or C.sha(now[0] + now[1]) != v[1]: continue
        was = bytes.fromhex(v[0]); x = g.element(f); r = x.root(); a, t = x.u32(r + 8) + ENTRY * k, x.u32(r + 12) + 3 * ROW * k; x.d[a:a + ENTRY] = was[:ENTRY]; x.d[t:t + 3 * ROW] = was[ENTRY:]
        for i, e in enumerate(o['effects']):
            if e['file'] in entries and g.step(o['number'], i)[:2] == struct.pack('>H', entries.index(e['file'])): g.step_set(o['number'], i, b'\xff' * 4)
        item_out(g, c, own); rep.append('%s %s: out' % (c, o['name']))
    for q, n in own.items():
        if q.startswith('kinds '):
            f = int(q[6:]); x = g.element(f)
            while x.u32(x.root() + 4) > n and g.technic(f, x.u32(x.root() + 4) - 1) == (EMPTY, bytes(3 * ROW)):
                r = x.root(); k = x.u32(r + 4) - 1; x.set32(r + 4, k); C.cut(x, x.u32(r + 12) + 3 * ROW * k, 3 * ROW); r = x.root(); C.cut(x, x.u32(r + 8) + ENTRY * k, ENTRY)
    effects_out(g, {e['file'] for o in want for e in o['effects']}, rep); shrink_texts(g, [o['code'] for o in want], own, rep); finish(g); return rep


def lacks(want):
    """what the installed game patch must already hold for these files"""
    path = os.path.join(P.GAME, 'patches', '534507E9 - PSU Private Server.patch.toml'); t = open(path, encoding='utf-8').read().lower() if os.path.exists(path) else ''
    return [r['id'] for r in U.load('game_patch.json') if r['id'].startswith('technics-') and r['address'][2:].lower() not in t]


# ---------------------------------------------------------------- the same for every tool of this kind (tools/pspi_bullets.py uses it too)
def run(tool, a, what, folder, names, need_patch):
    """check, go, undo with a tool's wanted, problems, put, take_out, others, KEPT, RELEASES"""
    opt = lambda k, d: os.path.abspath(a[a.index(k) + 1]).replace('\\', '/') if k in a else d; data = opt('--data', P.DATA); P.DATA = data; want = tool.wanted(folder); brief = lambda L: C.brief(L, '--all' in a); real = C.is_game(data)
    state = P.read_json(os.path.join(data, tool.KEPT, 'made.json'), {}); fresh = lambda: (U.Game.first.clear(), Game(data))[1]
    if what == 'check':
        if real and need_patch: print('NOT READY: the game patch installed lacks %d rows (%s ...)' % (len(need_patch), need_patch[0]))
        bad = tool.problems(fresh(), want)
        if not bad: print('all %d %s are in, as they should be' % (len(want), names)); return
        print('%d thing(s) not in:' % len(bad)); print('\n'.join('  ' + b for b in brief(bad))); print('go would:'); print('\n'.join('  ' + r for r in brief(tool.put(fresh(), want, state)))); return
    if P.game_running() and real: raise SystemExit('close the game first (it reads these files when it starts)')
    if real and not os.path.exists(os.path.join(folder, 'release.json')): raise SystemExit('these files are not a release (%s/<version>): the game is not filled from here' % tool.RELEASES)
    if real and what == 'go' and need_patch: raise SystemExit('the game patch installed lacks rows of these files (%s ...): install the new version first; nothing changed' % need_patch[0])
    with C.Locks(data, '--locked' not in a):
        g, st, kept = fresh(), P.read_json(os.path.join(data, tool.KEPT, 'made.json'), {}), os.path.join(data, tool.KEPT); raw = dict(g.raw)
        if what == 'go':
            before = tool.others(g, want); rep = tool.put(g, want, st); g.new = {n: b for n, b in g.new.items() if b != raw[n]}
            if g.new:
                os.makedirs(kept, exist_ok=True); sums = st.setdefault('files', {})
                for n in g.new:
                    P.backup(n) if real else None
                    if n in sums: sums[n] = {'before': sums[n]['before'], 'after': C.sha(g.new[n])} if sums[n]['after'] == C.sha(raw[n]) else {'before': '', 'after': ''}; continue
                    with open(os.path.join(kept, n), 'wb') as f: f.write(raw[n])
                    sums[n] = {'before': C.sha(raw[n]), 'after': C.sha(g.new[n])}
                with open(os.path.join(kept, 'made.json'), 'w') as f: json.dump(st, f, indent=1)
                C.write(data, g.new, raw)
            back = fresh(); bad = tool.problems(back, want) + U.same(before, tool.others(back, want))
            if bad: raise SystemExit('read back wrong, run undo: ' + '; '.join(bad[:20]))
            print('\n'.join(brief(rep)) or 'everything is in already'); print('written:', ', '.join(g.new) or 'nothing'); print('read back: they are in, everything else is as it was')
        else:
            if not st: print('nothing of this tool is in the game files'); return
            if real and '--held-checked' not in a: raise SystemExit('a character who knows one of these would name an art the game no longer has. Sure that nobody does: undo with --held-checked')
            before = tool.others(g, want); rep = tool.take_out(g, st, want)
            for n, s in st.get('files', {}).items():
                p = os.path.join(kept, n)
                if s['after'] and s['after'] == C.sha(raw[n]) and os.path.exists(p):
                    b = open(p, 'rb').read()
                    if C.sha(b) == s['before']: g.new[n] = b; rep.append(n + ': the very bytes from before')
            g.new = {n: b for n, b in g.new.items() if b != raw[n]}; C.write(data, g.new, raw); shutil.rmtree(kept, ignore_errors=True); bad = U.same(before, tool.others(fresh(), want)); print('\n'.join(brief(rep))); print('written:', ', '.join(g.new) or 'nothing')
            if bad: raise SystemExit('something else changed: ' + '; '.join(bad[:20]))


def sheets():
    s = sheet(); arts, det, val, cat, shop = [], [], [], [], []; first = max([r['order'] for r in U.load('shop_items.json') if r['counter'] == G.COUNTER and TAG not in r['source']] + [-1]) + 1; folder = next(x['folder'] for x in U.load('item_catalog.json') if x['item'].startswith('06') and TAG not in x['source'])
    for i, r in enumerate(wanted_rows()):
        c, e = r['code'], bytes.fromhex(r['entry']); src = 'pspi_technics.json; ' + TAG; tiers = []
        for t in r['tiers']:
            b = row_bytes(t); data = e + b[0x1C:0x20] + bytes([b[0xF], b[0x18], b[0], b[1]]) + b[2:0xC] + b[0x16:0x18]; tiers.append({'head': data[:12].hex(), 'pairs': data[12:].hex(), 'exp': t['exp'], 'exp_step': t['exp_step'], 'attack': t['attack'], 'attack_growth': t['attack_growth'], 'accuracy': t['status_level'], 'accuracy_growth': 0})
        arts.append({'id': 'technic-%02x%02x' % (r['family'], r['kind']), 'code': c, 'category': 'technic', 'disk': c, 'name': r['name'], 'family': r['family'], 'kind': r['kind'], 'starter': False, 'max_level': 30, 'attack_percent': tiers[0]['attack'], 'accuracy_percent': tiers[0]['accuracy'], 'pp_cost': r['tiers'][0]['pp'], 'exp': tiers[0]['exp'],
                     'tiers': tiers, 'wiki': 'none: %s, numbers from Infinity brought to our scale' % ('only in Phantasy Star Portable 2 Infinity' if r['only_infinity'] else 'first in Phantasy Star Portable 2, also in Infinity'), 'source': src})
        d = next(x for x in U.load('item_details.json') if x['item'] == '06010100'); det.append({**{k: v for k, v in d.items() if k not in ('id', 'item', 'source')}, 'id': 'item-' + c, 'item': c, 'source': src}); sell = P.sell_of(1000, s['price']); val.append({'id': 'value-' + c, 'item': c, 'price': s['price'], 'sell': sell, 'source': src})
        cat.append({'id': 'item-' + c, 'item': c, 'name': r['name'], 'folder': folder, 'price': s['price'], 'sell': sell, 'source': src}); shop.append({'id': '%s-%s' % (G.COUNTER, c), 'counter': G.COUNTER, 'order': first + i, 'item': c, 'name': r['name'], 'price': s['price'], 'source': src})
    tag, G.TAG = G.TAG, TAG
    for name, new, key in (('photon_arts.json', arts, 'code'), ('item_details.json', det, 'item'), ('item_values.json', val, 'item'), ('item_catalog.json', cat, 'item'), ('shop_items.json', shop, 'id')): G.rows_into(name, new, key)
    G.TAG = tag
    # what they do to a creature (added 2026-12-26): the rows player_ailments.py and player_reactions.py read from the files once these are in the game
    bits = [0, 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80, 0x100, 0x200, 0x400]; name = {int(r['bit'], 16): r['id'] for r in U.load('ailments.json')}; ail, react = [], []
    for r in wanted_rows():      # Diverse does no harm, so its hits never get to these
        t = r['tiers']; react.append({'kind': 'technic', 'code': r['code'], 'name': r['name'], 'does': [x['reaction'] for x in t], 'beta_does': [x['reaction'] for x in t]})
        if t[0]['status']: b = bits[t[0]['status']]; ail.append({'kind': 'technic', 'code': r['code'], 'name': r['name'], 'status': name[b], 'bit': '%X' % b, 'levels': [x['status_level'] for x in t], 'beta_levels': [x['status_level'] for x in t], 'always': 0})
    every = {r['code'] for r in sheet()['rows']}
    for n, new in (('player_ailments.json', ail), ('player_reactions.json', react)):
        path = os.path.join(P.SHEETS, n); text = open(path, encoding='utf-8', newline='').read(); d = json.loads(text); rows = [r for r in d['rows'] if r['code'] not in every]; at = max(i for i, r in enumerate(rows) if r['kind'] == 'technic') + 1; d['rows'] = rows[:at] + new + rows[at:]
        out = json.dumps({k: v for k, v in d.items() if k != 'rows'}, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in d['rows']) + '\n ]\n}\n'
        with open(path, 'w', encoding='utf-8', newline='') as f: f.write(out.replace('\n', '\r\n' if '\r\n' in text else '\n'))
        print('%s: %d row(s)' % (n, len(new)))


def main():
    a = sys.argv[1:]; what = a[0] if a else ''
    if what == 'make' and len(a) == 3: return make(a[1], os.path.abspath(a[2]))
    if what == 'release' and len(a) == 3: return release(os.path.abspath(a[1]), a[2])
    if what == 'sheets': return sheets()
    if what == 'patch':
        import pspi_technics_code as K
        return K.patch()
    if what not in ('check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    folder = os.path.abspath(a[1]); run(sys.modules[__name__], a, what, folder, 'technics', lacks(None))


if __name__ == '__main__': main()
