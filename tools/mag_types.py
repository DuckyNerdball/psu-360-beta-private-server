"""AOTI's twelve mags under AOTI's own numbers, 011A.. (T-Mags) and 011B.. (R-Mags), in the game's files (added 2026-12-26). Dev tool, never shipped. sheets/mag_types.json says which and what they are
numbered now; the program takes the two types with tools/mag_types_patch.py.
The mags under their numbers of today (wands and machineguns) stay in the files as they are: a bag that names one, now or after an undo, always names an item. go adds
 - ga_ItemParam.nbl: itemWeaponParam_26STMag and _27SSMag (the wands' and machineguns' files with the mags' rows of today, only the number in byte 2 is new), the rows of the types 1A and 1B behind the
   others in itemWeaponList (the program looks for them at places 27 and 28; 26 are its own hand-held things), with the models the mags have already, their stars, and two groups more in the four makers' lists
   of itemExplaneIndex;
 - ga_Text and xf_ItemExplaneTex in three languages: names in two new groups; the texts go over entries nobody can ask for any more (old places of groups tools/item_explain.py moved), so no entry is added;
 - xf_ItemShopData.afs: a price each;
 - with a game folder: dev/Imported Items.json (the server knows an R-Mag by its row there) and the mag table patch made from it. Every R-Mag must be in that table: the program fires it by it.

usage: python -X utf8 tools/mag_types.py make    <folder> [--data <DATA>]      items.json and models/: what go writes, from a DATA folder that has the twelve (tools/aoti_weapons.py go)
       python -X utf8 tools/mag_types.py release <folder> <version>            copied once to E:/PSU backups/aotimags-release/<version>
       python -X utf8 tools/mag_types.py check|go|undo <folder> [--data <DATA>] [--game <game folder>] [--locked] [--held-checked] [--all] [--left]
       python -X utf8 tools/mag_types.py sheets <folder>                       what the server says about them, into sheets/mag_types.json (then tools/gen.py, build the server)
Which hand holds the T-Mags the server installed says (sheets/mag_types.json left_hand); on a practice copy without a game folder, --left. go again after the switch moved: only that changes.
undo takes only this tool's work out, whatever the other tools did before or after. The server turns the bags' mags back to today's numbers when types is 0; undo comes after that."""
import copy, json, os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import aoti_weapons as A        # noqa: E402  (the Item Manager's two files)
import item_explain as X        # noqa: E402
import mag_types_patch as M     # noqa: E402
import pc_items as P            # noqa: E402
import pspi_clothes as C        # noqa: E402
import unused_weapons as U      # noqa: E402

TAG, KEPT, RELEASES = 'tools/mag_types.py', 'Mag types backup', 'E:/PSU backups/aotimags-release'
SHEET = os.path.join(P.SHEETS, 'mag_types.json')
STEMS = {0x1A: 'itemWeaponParam_26STMag', 0x1B: 'itemWeaponParam_27SSMag'}
LIKE, PLACE = {0x1A: 25, 0x1B: 23}, {0x1A: 26, 0x1B: 27}      # whose file; the place in itemWeaponList, from 0 (tools/mag_types_patch.py list)
FIRST, LAST, NUMBERS = 1560, 1680, 14                        # itemWeaponList: where the beta's ends, where ours does; numbers a maker
LISTS = [P.EXPLAIN_LISTS.index(m) for m in P.MAKERS]


def sheet(): return json.load(open(SHEET, encoding='utf-8'))
kind, maker, number = U.kind_of, U.maker_of, U.number_of
def list_at(g, c): f = P.by_name(g.param, 'itemWeaponList'); return f, f.root() + ((PLACE[kind(c)] * 4 + maker(c)) * 15 + number(c)) * 4
def table(g, t): return next((f for f in g.param if f.name.startswith(STEMS[t])), None)


# ---------------------------------------------------------------- made from the mags as they are

def param_file(g, t, rows):
    """The wands' or machineguns' file with these rows only: {(maker, number): 0x40 bytes}."""
    f = copy.deepcopy(g.table(LIKE[t])); f.name = STEMS[t] + '.ynr'
    for m in range(4):
        r = f.root(); at, n = f.u32(r + 8 + m * 4), sum(x != 0xFF for x in f.d[r + 0x18 + m * 14:r + 0x26 + m * 14])
        if at: C.cut(f, at, n * 0x40); r = f.root(); f.set32(r + 8 + m * 4, 0); f.ptrs.remove(r + 8 + m * 4)
        f.d[r + 0x18 + m * 14:r + 0x26 + m * 14] = b'\xff' * 14
    for (m, i), row in sorted(rows.items()): P.weapon_add(f, m, i, row)
    return f


def make(folder):
    if os.path.exists(os.path.join(folder, 'items.json')): raise SystemExit(folder + ' is filled already: take a new one')
    g = U.Game(P.DATA); out = {'mags': [], 'files': {}}; rows = {0x1A: {}, 0x1B: {}}; os.makedirs(os.path.join(folder, 'models'), exist_ok=True); datas, names = C.afs_read(g.raw[U.AFS]); imported = {r['item']: r for r in P.read_json(os.path.join(P.DEV, 'Imported Items.json'), [])}
    for r in sheet()['mags']:
        c, old = r['code'], r['old']; row = g.row(old)
        if row is None: raise SystemExit('%s %s is not in these files (tools/aoti_weapons.py go)' % (old, r['name']))
        new = bytearray(row); new[2] = number(c); rows[kind(c)][maker(c), number(c)] = bytes(new); slot, piece = g.model(old); d = U.details(g.table(LIKE[kind(c)]), bytes(new)); f = C.afs_name(names[slot]); ext = imported[old]
        o = {'code': c, 'old': old, 'name': r['name'], 'row': bytes(new).hex(), 'stars': g.common.get(old), 'price': P.value_get(g.values, old)[0], 'names': {l: g.text(l, old).strip() for l in U.LANGS}, 'explain': {l: g.explain(l, old) for l in U.LANGS},
             'server': d, 'extra': {k: ext[k] for k in ('magFrom', 'magTech', 'magWait', 'magGap', 'magShots', 'magKind') if k in ext}}
        if o['names']['AE'] != r['name'] or not all(o['explain'].values()) or o['stars'] is None or not o['price']: raise SystemExit('%s: name, text, stars or price missing' % old)
        if (kind(c) == 0x1B) != ('magWait' in o['extra']): raise SystemExit('%s: no attack row in dev/Imported Items.json' % old)
        if slot >= U.MODELS: open(os.path.join(folder, 'models', f), 'wb').write(datas[slot]); o['model'] = {'file': f, 'sum': C.sha(datas[slot]), 'piece': piece}      # aoti_weapons.py's, the same entry whoever comes first
        out['mags'].append(o)
    for t in rows: f = param_file(g, t, rows[t]); out['files'][f.name] = {'bytes': bytes(f.d).hex(), 'ptrs': f.ptrs}
    json.dump(out, open(os.path.join(folder, 'items.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for o in out['mags']: print(o['code'], 'was', o['old'], o['name'], o['stars'] + 1, 'stars', o['price'], o.get('model', {}).get('file', ''), o['extra'])


def wanted(folder):
    w = json.load(open(os.path.join(folder, 'items.json'), encoding='utf-8'))
    for o in w['mags']:
        if 'model' in o:
            o['model']['bytes'] = open(os.path.join(folder, 'models', o['model']['file']), 'rb').read()
            if C.sha(o['model']['bytes']) != o['model']['sum']: raise SystemExit(o['model']['file'] + ' is not the one make wrote')
    return w


def release(folder, version):
    to = os.path.join(RELEASES, version)
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    wanted(folder); shutil.copytree(folder, to); stamp(to, version); print(to)


def stamp(folder, version):
    """What the installed patch must have for these files: every row of ours, and the room for the models."""
    out = {'version': version}
    for left, name in ((0, 'right'), (1, 'left')):
        rows = M.rows(sheet(), 1, left); out[name] = {'patch': {**{r['address'][2:]: '%08X' % int(r['value'], 16) for r in rows if r['type'] == 'be32'}, **{'%08X' % a: '%08X' % v for a, v in U.PATCH.items()}}, 'code': [r['value'] for r in rows if r['type'] == 'bytes']}
    with open(os.path.join(folder, 'release.json'), 'w') as f: json.dump(out, f, indent=1)


def holds_left(game):
    exe = os.path.join(game, 'psu-private-server', 'PSUPrivateServer.exe'); return os.path.exists(exe) and MARK_LEFT.encode('utf-16-le') in open(exe, 'rb').read()


def lacks(folder, game, left=False):
    """What the game folder lacks for these files, in plain words."""
    p = os.path.join(folder, 'release.json')
    if not os.path.exists(p): return ['these files are not a release (%s/<version>): the game is not filled from here' % RELEASES]
    out, rel, patch = [], json.load(open(p))['left' if left else 'right'], os.path.join(game, 'patches', '534507E9 - PSU Private Server.patch.toml'); t = open(patch, encoding='utf-8').read() if os.path.exists(patch) else ''
    have = {int(a, 16): int(v, 16) for a, v in re.findall(r'^\s*address = 0x([0-9A-Fa-f]+)\s*\n\s*value = 0x([0-9A-Fa-f]{1,8})\s*$', t, re.M)}; miss = [a for a, v in rel['patch'].items() if not U.fits(have.get(int(a, 16)), int(v, 16))]
    if miss or any(c.upper() not in t.upper() for c in rel['code']): out.append('the GAME PATCH installed does not know the weapon types 1A and 1B (sheets/mag_types.json types 1; %d rows of it are missing)' % (len(miss) + sum(c.upper() not in t.upper() for c in rel['code'])))
    exe = os.path.join(game, 'psu-private-server', 'PSUPrivateServer.exe'); b = open(exe, 'rb').read() if os.path.exists(exe) else b''
    if MARK.encode('utf-16-le') not in b: out.append('the SERVER installed keeps the mags as wands and machineguns (sheets/mag_types.json types 1, gen, build)')
    return out


MARK, MARK_LEFT = 'T-Mags and R-Mags are weapon types of their own', 'T-Mags are held in the left hand'      # server/Generated/MagTypes.g.cs has them only while types, and left_hand, is 1
ITEM_FILE = 'ga_ItemParam.nbl'
HAND_AT, TAIL_HAND = 0x51, 11      # in a type's file, from its root; in an item's tail. 1 right, 2 left


def in_hand(want, left):
    """The same mags for the hand the server installed holds them in: one byte of the T-Mags' file and one of each T-Mag's item. Changes want."""
    n = STEMS[0x1A] + '.ynr'; b = bytearray.fromhex(want['files'][n]['bytes']); b[struct.unpack_from('>I', b, 8)[0] + HAND_AT] = 2 if left else 1; want['files'][n]['bytes'] = bytes(b).hex()
    for o in want['mags']:
        if kind(o['code']) == 0x1A: t = bytearray.fromhex(o['server']['tail']); t[TAIL_HAND] = 2 if left else 1; o['server']['tail'] = bytes(t).hex()
    return want


# ---------------------------------------------------------------- into the game's files

def windows(g):
    """Four runs of 14 explanation entries that no group reaches: for the GRM and Kubara lists' two new groups each."""
    n = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); asked = {g.index.first(k, i) + j for k in range(8) for i in range(g.index.n[k]) for j in range(g.index.size(k, i, n))}; run = 0
    orig, n0 = g.orig(g.data); arts = P.EXPLAIN_LISTS.index('ItemAbilityText_AE.bin')      # the arts' lists as Sega has them: tools/pspi_technics.py and pspi_bullets.py move these for longer ones and come back to them with an undo (2026-12-27)
    asked |= {orig.first(arts, i) + j for i in range(13, orig.n[arts]) for j in range(orig.size(arts, i, n0))} | {r[2] for r in g.more.values()}
    for e in range(n):
        run = 0 if e in asked else run + 1
        w = [e + 1 - (4 - i) * NUMBERS for i in range(4)]      # none may begin where one of Sega's lists did that was shorter: such a one never counts as longer (item_explain.Index.end)
        if run >= 4 * NUMBERS and all(x >= n0 or x not in orig.firsts() or orig.end(x, n0) - x >= NUMBERS for x in w): return w
    raise SystemExit('no run of %d explanation entries that nobody reads; nothing changed' % (4 * NUMBERS))


def ours_in(f, v, want):
    """The twelve and their hand are in this file as v has them; others beside them (tools/aoti_mags.py, 2026-12-29) don't matter."""
    a, b = f, P.File(f.name, bytes.fromhex(v['bytes']), v['ptrs']); t = int(f.name[16:18])
    def row(x, c): r = x.root(); at, k = x.u32(r + 8 + maker(c) * 4), x.d[r + 0x18 + maker(c) * 14 + number(c)]; return bytes(x.d[at + k * 0x40:at + k * 0x40 + 0x40]) if at and k != 0xFF else None
    return all(row(a, o['code']) == row(b, o['code']) for o in want['mags'] if kind(o['code']) == t)
def hand_of(f): return f.d[f.root() + HAND_AT]
def beside(f, want): r, t = f.root(), int(f.name[16:18]); return [c for m in range(4) for i in range(14) for c in ['01%02x%02x%02x' % (t, i, m)] if f.d[r + 0x18 + m * 14 + i] != 0xFF and c not in {o['code'] for o in want['mags']}]


def put(g, want, st):
    rep, own = [], st.setdefault('own', {}); mags = want['mags']
    for n, v in want['files'].items():
        f = next((f for f in g.param if f.name == n), None)
        if f is None: g.param.append(P.File(n, bytes.fromhex(v['bytes']), v['ptrs'])); own['file ' + n] = C.sha(bytes.fromhex(v['bytes'])); rep.append('%s: %d mags' % (n, sum(o['code'][2:4] == n[16:18] or kind(o['code']) == int(n[16:18]) for o in mags)))
        elif bytes(f.d).hex() != v['bytes'] and beside(f, want):
            if not ours_in(f, v, want): raise SystemExit(n + ' has another row for one of the twelve; nothing changed')
            h = hand_of(P.File(n, bytes.fromhex(v['bytes']), v['ptrs']))
            if hand_of(f) != h: f.d[f.root() + HAND_AT] = h; rep.append(n + ': the T-Mags for the other hand')
        elif bytes(f.d).hex() != v['bytes']:
            if own.get('file ' + n) != C.sha(bytes(f.d)): raise SystemExit(n + ' is there already and is another; nothing changed')
            f.d = bytearray.fromhex(v['bytes']); own['file ' + n] = C.sha(bytes(f.d)); rep.append(n + ': the T-Mags for the other hand')
    # the models: the same entries the mags of today use
    f = P.by_name(g.param, 'itemWeaponList'); have = (len(f.d) - f.root()) // 4
    if have < FIRST: raise SystemExit('itemWeaponList has %d entries, not %d; nothing changed' % (have, FIRST))
    if have < LAST: f.insert(len(f.d), b'\xff' * ((LAST - have) * 4)); own['list'] = have; rep.append('itemWeaponList: %d entries for the two types' % (LAST - have))
    datas, names = C.afs_read(g.raw[U.AFS]); slots = {C.afs_name(r): i for i, r in enumerate(names)}; grown = False
    for o in mags:
        c, m = o['code'], o.get('model')
        if m:
            if m['file'] not in slots:
                if len(datas) >= U.MODEL_ROOM: raise SystemExit('no room for the model of %s; nothing changed' % o['name'])
                row = bytearray(names[0]); row[:32] = m['file'].encode().ljust(32, b'\0'); row[0x2C:0x30] = struct.pack('<I', len(m['bytes'])); slots[m['file']] = len(datas); datas.append(m['bytes']); names.append(bytes(row)); grown = True
            elif datas[slots[m['file']]] != m['bytes']: raise SystemExit(m['file'] + ' is in the game already and is another model; nothing changed')
            entry = slots[m['file']], m['piece']
        else: entry = g.model(o['old'])
        f, a = list_at(g, c); new = struct.pack('>HH', *entry); now = bytes(f.d[a:a + 4])
        if now != new:
            if now != b'\xff' * 4 and now.hex() != own.get('model ' + c): raise SystemExit('itemWeaponList has %s for %s; nothing changed' % (now.hex(), c))
            f.d[a:a + 4] = new; own['model ' + c] = new.hex(); rep.append('%s %s: model %d, as %s' % (c, o['name'], entry[0], o['old']))
    if grown: g.new[U.AFS] = C.afs_write(g.raw[U.AFS], datas, names)
    # stars and prices
    for o in sorted(mags, key=lambda o: (maker(o['code']), kind(o['code']), number(o['code']))):
        while g.common.get(o['code']) is None and g.common.groups(g.common.entry(o['code']))[2] < 0x1B: g.common.add_groups('011b00' + o['code'][6:])
        U.rarity(g, o['code'], o['stars'], own, rep); U.price(g, o['code'], o['price'], own, rep)
    # names: groups 26 and 27 of every maker's file, so that no number of theirs is asked for past a file's end
    for l in U.LANGS:
        for m, mk in enumerate(P.MAKERS):
            f = next(x for x in g.texts[l] if x.name == P.lang_file(mk, l)); gs = P.text_groups(bytes(f.d)); mine = [[next((o['names'][l] for o in mags if (kind(o['code']), maker(o['code']), number(o['code'])) == (t, m, i)), '') for i in range(NUMBERS)] for t in (0x1A, 0x1B)]
            if len(gs) not in (25, 27): raise SystemExit('%s has %d groups, not 25; nothing changed' % (f.name, len(gs)))
            if gs[25:] == mine or len(gs) == 27 and all((gs[25 + t][i] == x) for t in (0, 1) for i, x in enumerate(mine[t]) if x): continue      # other mags' names may stand beside them
            if len(gs) == 27 and own.get('names %s %d' % (l, m)) != C.sha(repr(gs[25:]).encode()): raise SystemExit('%s: other names for the two types; nothing changed' % f.name)
            f.d = bytearray(P.text_write(bytes(f.d), gs[:25] + mine)); own['names %s %d' % (l, m)] = C.sha(repr(mine).encode()); rep.append('%s: the two types\' names' % f.name)
    # texts
    grow = [k for k in LISTS if g.index.n[k] == 25]
    if grow and len(grow) != 4: raise SystemExit('itemExplaneIndex: some makers\' lists have the two groups, some not; nothing changed')
    if grow:
        w = windows(g); f = P.by_name(g.param, 'itemExplaneIndex'); own['groups'] = w
        for m, k in enumerate(LISTS):      # GRM's and Kubara's own; the other two makers have no mags: their groups begin where GRM's do
            f.insert(X.Index(f, g.orig(g.data)).at[k] + 50, struct.pack('>HH', *(w[2:] if m == 3 else w[:2])))
        g.index = X.Index(f, g.orig(g.data)); rep.append('their texts at entries %s that nobody read, no entry added' % ', '.join('%d-%d' % (x, x + NUMBERS - 1) for x in w))
    for o in mags:
        e = g.entry(o['code'])
        if e is None: raise SystemExit('%s: no place for its text; nothing changed' % o['code'])
        for l, s in o['explain'].items():
            if g.explain(l, o['code']) == s: continue
            a, n = P.read_afs(g.raw[U.EXPL[l]])[0][e]; own.setdefault('entry %s %d' % (l, e), g.raw[U.EXPL[l]][a:a + n].hex()); g.entries[l][e] = X.entry_bytes(s)
    g.finish(); return rep


def problems(g, want):
    bad, datas = [], C.afs_read(g.raw[U.AFS])[0]
    for n, v in want['files'].items():
        f = next((f for f in g.param if f.name == n), None)
        if f is None or (bytes(f.d).hex() != v['bytes'] or f.ptrs != v['ptrs']) and not (beside(f, want) and ours_in(f, v, want) and hand_of(f) == hand_of(P.File(n, bytes.fromhex(v['bytes']), v['ptrs']))): bad.append(n)
    f = P.by_name(g.param, 'itemWeaponList')
    if bad or (len(f.d) - f.root()) // 4 < LAST or any(g.index.n[k] != 27 for k in LISTS): return bad + ['the two types\' places']
    for o in want['mags']:
        c = o['code']; f, a = list_at(g, c); slot, piece = f.u16(a), f.u16(a + 2)
        if (o['model']['bytes'] != datas[slot] or piece != o['model']['piece'] if 'model' in o and slot < len(datas) else (slot, piece) != g.model(o['old'])): bad.append('%s %s: not its model' % (c, o['name']))
        if g.common.get(c) != o['stars'] or P.value_get(g.values, c)[0] != o['price']: bad.append('%s: stars or price' % c)
        if any((g.text(l, c) or '').strip() != n for l, n in o['names'].items()) or any(g.explain(l, c) != s for l, s in o['explain'].items()): bad.append('%s: name or text' % c)
    n = len(P.read_afs(g.raw[U.EXPL['AE']])[0])
    if any(g.index.first(k, i) + NUMBERS > n for k in LISTS for i in (25, 26)): bad.append('a text past the archive\'s end')
    return bad


def take_out(g, st, want):
    own, rep = st.get('own', {}), []; more = [c for f in g.param if f.name in want['files'] for c in beside(f, want)]
    if more: raise SystemExit('first take out the other mags (tools/unused_weapons.py undo of their batches): %s; nothing changed' % ', '.join(more[:8]))
    for n in want['files']:
        f = next((f for f in g.param if f.name == n), None)
        if f is not None and own.get('file ' + n) == C.sha(bytes(f.d)): g.param.remove(f); rep.append(n + ' out')
    if 'groups' in own and all(g.index.n[k] == 27 and g.index.first(k, 25) == own['groups'][2 * (m == 3)] for m, k in enumerate(LISTS)):
        for k, v in own.items():
            w = k.split()
            if w[0] == 'entry' and any(g.entry(o['code']) == int(w[2]) and g.explain(w[1], o['code']) == o['explain'][w[1]] for o in want['mags']): g.entries[w[1]][int(w[2])] = bytes.fromhex(v)
        f = P.by_name(g.param, 'itemExplaneIndex')
        for k in LISTS: C.cut(f, X.Index(f, g.orig(g.data)).at[k] + 50, 4)
        g.index = X.Index(f, g.orig(g.data)); rep.append('their texts out, what stood there back')
    for l in U.LANGS:
        for m, mk in enumerate(P.MAKERS):
            f = next(x for x in g.texts[l] if x.name == P.lang_file(mk, l)); gs = P.text_groups(bytes(f.d))
            if len(gs) == 27 and own.get('names %s %d' % (l, m)) == C.sha(repr(gs[25:]).encode()): f.d = bytearray(P.text_write(bytes(f.d), gs[:25]))
    f = P.by_name(g.param, 'itemWeaponList')
    for o in want['mags']:
        if (len(f.d) - f.root()) // 4 < LAST: break
        f, a = list_at(g, o['code'])
        if bytes(f.d[a:a + 4]).hex() == own.get('model ' + o['code']): f.d[a:a + 4] = b'\xff' * 4
    if 'list' in own and (len(f.d) - f.root()) // 4 == LAST and bytes(f.d[f.root() + own['list'] * 4:]) == b'\xff' * ((LAST - own['list']) * 4): C.cut(f, f.root() + own['list'] * 4, (LAST - own['list']) * 4); rep.append('itemWeaponList as long as before')
    U.take_out(g, {'own': {k: v for k, v in own.items() if k.split()[0] in ('stars', 'price')}}, [])      # and the models no weapon names any more
    g.finish(); return rep


def others(g, want):
    """Everything the files say about all the rest: the same before and after."""
    mine = {int(o['code'], 16) for o in want['mags']}; o = U.others(g, []); own = {g.entry(x['code']) for x in want['mags']} if g.index.n[LISTS[0]] == 27 else set()
    o['list'] = o['list'][:FIRST]; o['stars'] = {k: v for k, v in o['stars'].items() if k[0] != 1 or k[2] < 0x1A}; o['prices'] = {k: v for k, v in o['prices'].items() if k[2] not in mine}
    for l in U.LANGS: o['names ' + l] = {k: v for k, v in o['names ' + l].items() if 'Weapon' not in k[0] or k[1] < 25}; d = g.raw[U.EXPL[l]]; o['texts ' + l] = {i: C.sha(d[a:a + s]) for i, (a, s) in enumerate(P.read_afs(d)[0]) if i not in own}
    return o


def same(a, b):
    bad = U.same({k: v for k, v in a.items() if not k.startswith('texts ')}, b)
    for l in U.LANGS: x, y = a['texts ' + l], b['texts ' + l]; bad += ['texts %s %d' % (l, i) for i in x if i in y and x[i] != y[i]][:3] + (['texts %s: %d entries' % (l, abs(len(x) - len(y)))] if not 0 <= len(x) - len(y) <= 12 else [])
    return bad


# ---------------------------------------------------------------- the game folder's two files of the Item Manager

def imported_rows(want):
    return [{'item': o['code'], 'name': o['name'], 'category': 'Mags', 'type': 'R-Mags' if 'magWait' in o['extra'] else 'T-Mags', 'price': o['price'], 'sell': P.sell_of(U.SELL, o['price']), 'from': 'The mag %s under AOTI\'s own number (%s)' % (o['old'], TAG), 'detail': o['server']['detail'],
             'tail': o['server']['tail'], 'equip': o['server']['equip'], 'grindPp': o['server']['grind_pp'], 'grindAtp': o['server']['grind_atp'], 'aoti': o['code'], **o['extra']} for o in want['mags']]


def game_files(want, game, put_in):
    """(path, bytes) of the two files as they would be; [] when they are so already."""
    a, b = os.path.join(game, A.IMPORTED), os.path.join(game, A.MAGS); raw, now = open(a, 'rb').read(), open(b, 'rb').read(); text = raw.decode('utf-8-sig'); rows = json.loads(text); mine = {o['code'] for o in want['mags']}; add = imported_rows(want) if put_in else []
    rest = [r for r in rows if r['item'].lower() not in mine]; made = lambda rs: A.mag_patch(rs, now.decode('utf-8')).encode()
    if [r for r in rows if r['item'].lower() in mine] == add and made(rows) == now: return []
    if now not in (made(rows), made(rest), made(rest + imported_rows(want))): raise SystemExit('%s is not what the Item Manager writes from %s; nothing changed' % (A.MAGS, A.IMPORTED))      # the last two: this tool was stopped between the two files
    new = rest + add
    return [(a, (b'\xef\xbb\xbf' if raw[:3] == b'\xef\xbb\xbf' else b'') + A.rows_text(text, mine, add).encode('utf-8')), (b, A.mag_patch(new, now.decode('utf-8')).encode('utf-8'))]


def main():
    a = sys.argv[1:]; what = a[0] if a else ''; opt = lambda k, d: os.path.abspath(a[a.index(k) + 1]).replace('\\', '/') if k in a else d
    if what == 'release' and len(a) == 3: return release(os.path.abspath(a[1]), a[2])
    if what not in ('make', 'check', 'go', 'undo', 'sheets') or len(a) < 2: raise SystemExit(__doc__)
    folder, data = os.path.abspath(a[1]), opt('--data', P.DATA); P.DATA = data
    if what == 'make': return make(folder)
    want = wanted(folder)
    if what == 'sheets': return sheets(want)
    game = opt('--game', P.GAME if C.is_game(data) else ''); left = '--left' in a or game and holds_left(game); in_hand(want, left); short = lacks(folder, game, left) if game else []; brief = lambda L: C.brief(L, '--all' in a)
    for x in short: print('NOT READY:', x)
    if what == 'check':
        if game and not short: print('ready: the patch and the server installed are ones these files fit')
        bad = problems(U.Game(data), want) + (['%s: the twelve mags' % os.path.basename(p) for p, _ in game_files(want, game, True)] if game else [])
        if not bad: print('all in: %d mags under their own numbers' % len(want['mags'])); return
        print('%d thing(s) not in:' % len(bad)); print('\n'.join('  ' + b for b in brief(bad))); print('go would:'); print('\n'.join('  ' + r for r in brief(put(U.Game(data), want, U.state(data, KEPT))))); return
    if P.game_running() and C.is_game(data): raise SystemExit('close the game first (it reads these files when it starts)')
    with U.Locks(data, '--locked' not in a):
        g, st, kept = U.Game(data), U.state(data, KEPT), os.path.join(data, KEPT); raw = dict(g.raw)
        if what == 'go':
            if short: raise SystemExit('nothing changed')
            more = game_files(want, game, True) if game else []; before = others(g, want); rep = put(g, want, st); g.new = {n: b for n, b in g.new.items() if b != raw[n]}
            if g.new:
                os.makedirs(kept, exist_ok=True); sums = st.setdefault('files', {})
                for n in g.new:
                    P.backup(n)
                    if n in sums: sums[n] = {'before': sums[n]['before'], 'after': C.sha(g.new[n])} if C.sha(raw[n]) in (sums[n]['after'], sums[n]['before']) else {'before': '', 'after': ''}; continue      # as this tool left it, or not reached by a go that was stopped
                    with open(os.path.join(kept, n), 'wb') as f: f.write(raw[n])
                    sums[n] = {'before': C.sha(raw[n]), 'after': C.sha(g.new[n])}
                with open(os.path.join(kept, 'made.json'), 'w', encoding='utf-8') as f: json.dump(st, f, indent=1)
            # the item file last: the server takes the types only when it has them (MagTypes.Settle), so a go that is stopped halfway leaves today's mags in play; go again finishes it
            os.makedirs(kept, exist_ok=True); A.write_game(more, kept, True)
            if g.new: C.write(data, {n: g.new[n] for n in sorted(g.new, key=lambda n: n == ITEM_FILE)}, raw)
            U.Game.first.clear(); back = U.Game(data); bad = problems(back, want) + same(before, others(back, want)) + (['the Item Manager\'s files'] if game and game_files(want, game, True) else [])
            if bad: raise SystemExit('read back wrong, run undo: ' + '; '.join(bad[:20]))
            print('\n'.join(brief(rep)) or 'everything is in already'); print('written:', ', '.join(list(g.new) + [os.path.basename(p) for p, _ in more]) or 'nothing'); print('read back: they are in, everything else is as it was')
        else:
            if not st: print('nothing of this tool is in the game files'); return
            if C.is_game(data) and '--held-checked' not in a: raise SystemExit('first a server with types 0 in sheets/mag_types.json has to run once: it gives every mag its number of today back (its log says how many). Done, and no other game folder shares these bags: undo with --held-checked')
            rep = take_out(g, st, want); more = game_files(want, game, False) if game else []
            for n, s in st.get('files', {}).items():
                p = os.path.join(kept, n)
                if s['after'] and s['after'] == C.sha(raw[n]) and os.path.exists(p) and C.sha(open(p, 'rb').read()) == s['before'] and not U.shorter(g, n, open(p, 'rb').read()): g.new[n] = open(p, 'rb').read(); rep.append(n + ': the very bytes from before')
            g.new = {n: b for n, b in g.new.items() if b != raw[n]}; C.write(data, {n: g.new[n] for n in sorted(g.new, key=lambda n: n != ITEM_FILE)}, raw); A.write_game(more, kept, False); shutil.rmtree(kept, ignore_errors=True)
            print('\n'.join(brief(rep))); print('written:', ', '.join(list(g.new) + [os.path.basename(p) for p, _ in more]) or 'nothing')


def sheets(want):
    """The twelve as the server knows them, beside their old numbers: gen.py uses them only while types is 1."""
    s = sheet(); by = {o['code']: o for o in want['mags']}
    for r in s['mags']: o = by[r['code']]; r.update(price=o['price'], sell=P.sell_of(U.SELL, o['price']), **o['server'])
    head = {k: v for k, v in s.items() if k not in ('rows', 'mags')}; line = lambda r: '  ' + json.dumps(r, ensure_ascii=False)
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join(map(line, s['rows'])) + '\n ],\n "mags": [\n' + ',\n'.join(map(line, s['mags'])) + '\n ]\n}\n')
    print(len(by), 'mags in', SHEET)


if __name__ == '__main__':
    main()
