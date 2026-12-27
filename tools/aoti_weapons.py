"""What of AOTI's weapons nobody could get (added 2026-12-26: 'there are weapons from AOTI that are still missing', 'there should be r-mags or t-mags in the aoti files but you never imported them').
Dev tool, never shipped. sheets/aoti_weapons.json says what and where each comes from; server/Data/AotiWeapons.cs lets creatures and bosses drop them.
 - three mags: Delpi and Shato (T-Mags, as wands), Sonichi (R-Mag, as a machinegun), the way the nine came in 0.6.374 (~/psu-work/items/mags/stage.py): AOTI's row, texts, price, stars, model, class rules;
 - four synthesis boards with AOTI's recipes, for weapons that were in without a source: Melan Knuckle, Rappy Tippies, Dallgunrod, Granahodora;
 - stars and a price for the Psycho Wand, which had none.
AOTI's boards of Shato and Sonichi stay out: their numbers (35, 92) lie behind the ends of the text lists, and the program has room for 101 more texts in all. These two drop whole, as they do in AOTI.

usage: python -X utf8 tools/aoti_weapons.py make    <folder>             items.json and models/: what go writes, read from AOTI's files and the sheet
       python -X utf8 tools/aoti_weapons.py release <folder> <version>   copied once to E:/PSU backups/aotiweapons-release/<version>
       python -X utf8 tools/aoti_weapons.py check|go|undo <folder> [--data <DATA>] [--game <game folder>] [--locked] [--held-checked] [--all]
       python -X utf8 tools/aoti_weapons.py sheets <folder>              their rows in the other sheets (then tools/gen.py, build the server)
go writes the item files of DATA, and with a game folder dev/Imported Items.json (three rows: the server knows an R-Mag by them) and the mag table patch made from it, as the Item Manager does.
undo takes only this tool's work out, whatever unused_weapons.py, used_items.py, aoti_boards.py, yak_maga.py or new_class.py did before or after. A bag that still holds one of the three mags would name
an item the game no longer has; the other weapons stay items either way."""
import json, os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import item_explain as X        # noqa: E402
import pc_items as P            # noqa: E402
import pspi_clothes as C        # noqa: E402
import unused_weapons as U      # noqa: E402

TAG, KEPT, RELEASES = 'tools/aoti_weapons.py', 'AOTI weapons backup', 'E:/PSU backups/aotiweapons-release'
SHEET = os.path.join(P.SHEETS, 'aoti_weapons.json')
IMPORTED, MAGS = 'dev/Imported Items.json', 'patches/534507E9 - Item Manager mags.patch.toml'
STAGE, MODELS = os.path.join(P.STAGE, 'mags', 'stage.py'), os.path.join(P.STAGE, 'mags', 'models.py')      # the nine's own scripts; only what they define is used
BASE = {10: 1, 11: 2, 12: 3}


def sheet(): return json.load(open(SHEET, encoding='utf-8'))
def defined(path, end):
    """What a script defines before the line that starts its work."""
    t = open(path, encoding='utf-8').read(); assert t.count(end) == 1, (path, end); ns = {'__file__': path, '__name__': 'defined'}; had = list(sys.path); exec(compile(t[:t.index(end)], path, 'exec'), ns); sys.path[:] = had; return ns


# ---------------------------------------------------------------- made from AOTI's files

def make(folder):
    if os.path.exists(os.path.join(folder, 'items.json')): raise SystemExit(folder + ' is filled already: take a new one')
    s, g = sheet(), U.Game(P.DATA); out = {'mags': [], 'boards': [], 'worth': s['worth']}; os.makedirs(os.path.join(folder, 'models'), exist_ok=True)
    m = defined(STAGE, 'for acode, (t, m, i) in WANT.items():'); d = defined(MODELS, 'def main():'); pc, names = X.Pc(), P.FgNames()
    adata, anames, aents = d['nyob'].afsx.entries(d['AOTI_AFS']); pieces = U.C.afs_read(g.raw[U.AFS])[0]
    for r in s['mags']:
        c, a = r['code'], r['aoti']; b = bytes.fromhex(a); at, ai, am = b[1], b[2], b[3]; t = U.kind_of(c); mk = U.maker_of(c); i = U.number_of(c); A = m['arows'][at][(am, ai)]
        assert m['name_of'](m['anm'], at, am, ai) == r['name'], (a, r['name'])
        assert t in (23, 25) and am == mk and g.row(c) is None, c
        row, notes = m['convert'](t, mk, i, A); rank = row[0x16] & 0xF
        if at == 27: row[0x18:0x1C] = bytes.fromhex(m['mode']([x[0x18:0x1C].hex() for x in m['brows'][t].values() if x[0x16] == rank], None))      # AOTI's R-Mags carry no PP: the beta's machineguns' of the rank, as the five others
        mask, how = m['class_mask'](at, rank); row[0x10:0x12] = struct.pack('>H', mask); price = m['value'](m['avals'], a)[0]; stars = m['acommon'].get(a) + 1
        want = m['pcm'][m['al'][((at - 1) * 4 + am) * 20 + A[2]]]; slot = [x for x, k in enumerate(m['aom']) if k == want]; assert len(slot) == 1, (a, want, slot)
        old = g.model(r['piece_of']); to = [f['name'][:-4] for f in U.nbl.part(pieces[old[0]])['files'] if f['name'].endswith('.ynj') and f['name'].startswith('wp_')]; o, n = aents[slot[0]]; raw = adata[o:o + n]
        made, renamed, order = d['build'](raw, to); d['check'](made, raw, to, order); f = 'AW_%s.nbl' % c; open(os.path.join(folder, 'models', f), 'wb').write(made)
        k = P.EXPLAIN_LISTS.index(P.aoti_text_place(a)[0]); _, h, line = P.aoti_text_place(a); it = {'code': c, 'name': r['name'], 'aoti_code': a}; fg, whose = names.names(it, P.text_place(c)); more = {'magFrom': a + ' (AOTI 360)'}
        if at == 27:
            fire, raw_row = m['mag_row'](a); more.update(fire); how += '; attack row itemBulletParam_27MagAt ' + raw_row
        else: more['magTech'] = 1
        out['mags'].append({**it, 'stars': stars, 'rank': rank, 'price': price, 'row': bytes(row).hex(), 'model': {'file': f, 'sum': C.sha(made), 'piece': old[1], 'aoti': anames[slot[0]]}, 'names': {'AE': r['name'], **fg},
                            'explain': {l: pc.text(l, k, h, line) for l in U.LANGS}, 'server': U.details(g.table(t), bytes(row)), 'extra': more, 'how': how + '; ' + '; '.join(notes) + '; F and G names: ' + whose})
    import used_items as S
    aoti = S.Aoti(); alias = {r['aoti']: r['code'] for r in s['mags']}; ab, av = P.read_nbl(os.path.join(P.AOTI, P.BOARD)), P.value_file(open(os.path.join(P.AOTI, P.SHOP), 'rb').read())[1]
    ap, ac = P.by_name(P.read_nbl(os.path.join(P.AOTI, P.PARAM)), 'itemBoardParam'), P.Common(P.by_name(P.read_nbl(os.path.join(P.AOTI, P.PARAM)), 'itemCommonInfo'), 2); back, _ = P.failure_map(P.read_nbl(P.original(P.BOARD)), ab)
    for r in s['boards']:
        c = r['code']; k = int(c[2:4], 16); t = U.board_table(c); o, mats = P.board_recipe(ab, t, P.board_rows(ab, t)[c]); o = bytearray(o)
        for i, e in enumerate(P.output_entries(bytes(o))):
            if e[0] == '00000000': continue
            assert alias.get(e[0], e[0]) == r['product'], (c, e); o[4 + i * 0x14:8 + i * 0x14] = bytes.fromhex(r['product']); o[0x14 + i * 0x14:0x18 + i * 0x14] = struct.pack('>I', back(P.KINDS[BASE[k] - 1], e[3])[0])
        fg, _ = names.names({'code': c, 'name': '[B] ' + r['name']}, P.text_place(c)); row = P.aoti_groups_row(ap, k, U.number_of(c), 2)
        out['boards'].append({'code': c, 'name': r['name'], 'product': r['product'], 'price': P.value_get(av, c)[0], 'stars': min(12, ac.get(c) + 1), 'row': bytes([row[0], 5]).hex(), 'param': c + '01', 'output': bytes(o).hex(), 'materials': [x.hex() for x in mats],
                              'names': {'AE': '[B] ' + r['name'], **fg}, 'explain': {}})
        o = out['boards'][-1]; own = {'materials': materials(o, {})}      # AOTI's words for its kind, our stars, and the materials its recipe really asks for (AOTI's text of the Granahodora names another wood)
        for l in U.LANGS: o['explain'][l] = '\n'.join([('%s %d☆' if l == 'F' else '%s ☆%d') % (S.HEAD[l].match(aoti.text(l, c).split('\n')[0])[1], o['stars'])] + S.lines(g, l, own))
    json.dump(out, open(os.path.join(folder, 'items.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for o in out['mags']: print(o['code'], o['name'], o['stars'], 'stars', o['price'], o['model'], o['names'], o['extra'], '\n    ', o['how'][:330])
    for o in out['boards']: print(o['code'], o['names'], o['stars'], o['price'], o['row'], repr(o['explain']['AE']), P.output_entries(bytes.fromhex(o['output']))[:2])


def materials(o, names):
    """A recipe's materials as sheets/synthesis.json has them."""
    out = []
    for m in o['materials']:
        m = bytes.fromhex(m); ch = [(m[4 + j * 8:8 + j * 8].hex(), struct.unpack_from('>H', m, 8 + j * 8)[0]) for j in range(8)]; ch = [x for x in ch if x[0] != '00000000']; ch = list(dict.fromkeys(ch)) if len(set(ch)) == 1 else ch
        out.append({'how': struct.unpack_from('>I', m, 0)[0], 'item': ch[0][0], 'name': names.get(ch[0][0], ''), 'count': ch[0][1], 'choices': [{'item': i, 'name': names.get(i, ''), 'count': n} for i, n in ch]})
    return out


def wanted(folder):
    w = json.load(open(os.path.join(folder, 'items.json'), encoding='utf-8'))
    for o in w['mags']:
        o['model']['bytes'] = open(os.path.join(folder, 'models', o['model']['file']), 'rb').read()
        if C.sha(o['model']['bytes']) != o['model']['sum']: raise SystemExit(o['model']['file'] + ' is not the one make wrote')
    return w


def release(folder, version):
    to = os.path.join(RELEASES, version)
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    wanted(folder); shutil.copytree(folder, to)
    with open(os.path.join(to, 'release.json'), 'w') as f: json.dump({'version': version, 'patch': {'%08X' % a: '%08X' % v for a, v in U.PATCH.items()}}, f, indent=1)
    wanted(to); print(to)


def lacks(folder, want, game):
    if not os.path.exists(os.path.join(folder, 'release.json')): return ['these files are not a release (%s/<version>): the game is not filled from here' % RELEASES]
    return U.lacks(folder, [{'code': o['code'], 'name': o['name']} for o in want['mags']] + [{'code': o['code'], 'name': '[B] ' + o['name']} for o in want['boards']], game)


# ---------------------------------------------------------------- into the game's files

def words(g, o, own, rep):
    """Its name and explanation: only over a line that is empty or ours. A list that has no line for it yet (boards of kinds 10-12 before tools/used_items.py): left out, a later go adds it."""
    c = o['code']
    for l, n in o['names'].items():
        have = (g.text(l, c) or '').strip()
        if have == n.strip(): continue
        if have and have != own.get('name %s %s' % (l, c), ['', ''])[1] and have != o.get('over', {}).get(l): raise SystemExit('%s: %s is called %r; nothing changed' % (U.TEXTS[l], c, have))
        own.setdefault('name %s %s' % (l, c), [g.text(l, c) or '', n])[1] = n; put_name(g, l, c, n); rep.append('%s: %r (%s)' % (c, n, l))
    for l, n in o['explain'].items():
        e = g.entry(c); have = g.explain(l, c)
        if e is None or have == n: continue
        if (have or '').strip() and o['kind'] == 'board': continue      # another tool's words for it
        own.setdefault('explain %s %s' % (l, c), [have or '', n])[1] = n; g.entries[l][e] = X.entry_bytes(n); rep.append('%s: its text (%s)' % (c, l))


def put_name(g, l, c, n):
    f, k, i = P.text_place(c); t = next(x for x in g.texts[l] if x.name == P.lang_file(f, l)); gs = P.text_groups(bytes(t.d))
    if i >= len(gs[k]): raise SystemExit('%s has no line for %s; nothing changed' % (t.name, c))
    gs[k][i] = n; t.d = bytearray(P.text_write(bytes(t.d), gs))


def put(g, want, st):
    rep, own = [], st.setdefault('own', {}); datas, names = C.afs_read(g.raw[U.AFS]); slots = {C.afs_name(r): i for i, r in enumerate(names)}; grown = False
    for o in want['mags']:
        c, m = o['code'], o['model']; o['kind'] = 'mag'; o['over'] = {l: g.text(l, c) for l in U.LANGS} if g.model(c) == (0xFFFF, 0xFFFF) else {}      # a number whose own weapon has no model on the disc (Wandoc)
        if m['file'] not in slots:
            if len(datas) >= U.MODEL_ROOM: raise SystemExit('no room for the model of %s; nothing changed' % o['name'])
            row = bytearray(names[0]); row[:32] = m['file'].encode().ljust(32, b'\0'); row[0x2C:0x30] = struct.pack('<I', len(m['bytes'])); slots[m['file']] = len(datas); datas.append(m['bytes']); names.append(bytes(row)); grown = True
        elif datas[slots[m['file']]] != m['bytes']: raise SystemExit(m['file'] + ' is in the game already and is another model; nothing changed')
        if g.model(c) != (slots[m['file']], m['piece']):
            f, a = g.list_at(c); old = bytes(f.d[a:a + 4]).hex()
            if old != 'ffffffff' and old != own.get('list ' + c, [None, None])[1]: raise SystemExit('itemWeaponList has %s for %s; nothing changed' % (old, c))
            f.set16(a, slots[m['file']]); f.set16(a + 2, m['piece']); own['list ' + c] = [own.get('list ' + c, [old])[0], bytes(f.d[a:a + 4]).hex()]; rep.append('%s %s: AOTI\'s %s, entry %d' % (c, o['name'], m['aoti'], slots[m['file']]))
        have, new = g.row(c), bytes.fromhex(o['row'])
        if have is None: P.weapon_add(g.table(U.kind_of(c)), U.maker_of(c), U.number_of(c), new); rep.append('%s %s: row %s' % (c, o['name'], o['row']))
        elif have != new: raise SystemExit('%s has another row already; nothing changed' % c)
        own['row ' + c] = o['row']; U.rarity(g, c, o['stars'] - 1, own, rep); U.price(g, c, o['price'], own, rep); words(g, o, own, rep)
    if grown: g.new[U.AFS] = C.afs_write(g.raw[U.AFS], datas, names)
    for o in want['boards']:
        o['kind'] = 'board'; c, k, i, t = o['code'], int(o['code'][2:4], 16), U.number_of(o['code']), U.board_table(o['code']); f = P.by_name(g.param, 'itemBoardParam'); n, at = P.groups_rows(f, k); new = bytes.fromhex(o['row'])
        if i >= n: raise SystemExit('itemBoardParam has no row for %s; nothing changed' % c)
        if g.board_row(c) != new:
            if g.board_row(c).hex() not in ('1405', own.get('board row ' + c, ['', ''])[1]): raise SystemExit('itemBoardParam has %s for %s; nothing changed' % (g.board_row(c).hex(), c))
            own['board row ' + c] = [own.get('board row ' + c, [g.board_row(c).hex()])[0], o['row']]; f.d[at + i * 2:at + i * 2 + 2] = new
        out, mats = bytes.fromhex(o['output']), [bytes.fromhex(m) for m in o['materials']]; j = P.board_rows(g.boards, t).get(c)
        if j is None or U.recipe_read(g.boards, t, j) != (out, mats):
            if j is not None and 'recipe ' + c not in own: raise SystemExit('%s has another recipe already; nothing changed' % c)
            if j is None: j = P.by_name(g.boards, t + 'Param').u16(0x10); own['recipe ' + c] = [t, j, None, '00' * 0xA4, ['00' * 0x44] * 4]
            if j >= P.board_room(g.boards, t): raise SystemExit('%s: the %s recipes are full; nothing changed' % (c, t))
            U.recipe_write(g.boards, t, j, bytes.fromhex(o['param']), out, mats); rep.append('%s %s: recipe, row %d of %s' % (c, o['names']['AE'], j, t))
        U.rarity(g, c, o['stars'] - 1, own, rep); U.price(g, c, o['price'], own, rep); words(g, o, own, rep)
    for o in want['worth']: U.rarity(g, o['code'], o['stars'] - 1, own, rep); U.price(g, o['code'], o['price'], own, rep)
    g.finish(); return rep


def problems(g, want):
    bad, datas = [], C.afs_read(g.raw[U.AFS])[0]
    for o in want['mags']:
        c = o['code']; slot, piece = g.model(c); row = g.row(c)
        if row is None or row.hex() != o['row']: bad.append('%s %s: no row' % (c, o['name'])); continue
        if slot >= min(len(datas), U.MODEL_ROOM) or piece != o['model']['piece'] or datas[slot] != o['model']['bytes']: bad.append('%s %s: not its model' % (c, o['name']))
        if any((g.text(l, c) or '').strip() != n.strip() for l, n in o['names'].items()) or any(g.explain(l, c) != n for l, n in o['explain'].items()): bad.append('%s: name or text' % c)
    for o in want['boards']:
        c = o['code']; r = g.recipe(c)
        if g.board_row(c) != bytes.fromhex(o['row']) or r is None or r[1].hex() != o['output'] or [m.hex() for m in r[2]] != o['materials']: bad.append('%s: no recipe' % c)
        if any((g.text(l, c) or '').strip() != n.strip() for l, n in o['names'].items()): bad.append('%s: name' % c)
        if g.entry(c) is None: print('  note: %s has no line for a text here yet (tools/used_items.py makes them): run go again after it' % c)
        elif not (g.explain('AE', c) or '').strip(): bad.append('%s: no text' % c)
    for o in want['mags'] + want['boards'] + want['worth']:
        if g.common.get(o['code']) != o['stars'] - 1 or P.value_get(g.values, o['code'])[0] != o['price']: bad.append('%s: stars or price' % o['code'])
    return bad


def as_others(want):
    """This tool's items in the shape unused_weapons.others knows as its own."""
    b = want['boards'] + [None] * len(want['mags']); w = [{'code': o['code']} for o in want['mags'] + want['worth']]
    return w + [{'code': o['product'], 'board': {'code': o['code']}} for o in want['boards']]


def take_out(g, st, want):
    own = st.get('own', {}); rep = U.take_out(g, {'own': {k: v for k, v in own.items() if k.split()[0] not in ('name', 'explain')}}, [{'code': o['code'], 'name': o['name']} for o in want['mags']])
    for k, v in own.items():
        w = k.split()
        if w[0] == 'name' and g.text(w[1], w[2]) == v[1]: put_name(g, w[1], w[2], v[0])
        elif w[0] == 'explain' and g.entry(w[2]) is not None and g.explain(w[1], w[2]) == v[1]: g.entries[w[1]][g.entry(w[2])] = X.entry_bytes(v[0])
    g.finish(); return rep


# ---------------------------------------------------------------- the game folder's two files of the Item Manager

def imported_rows(want):
    out = []
    for o in want['mags']:
        d = o['server']; kind = 'R-Mags (as Machineguns)' if 'magWait' in o['extra'] else 'T-Mags (as Wands)'
        out.append({'item': o['code'], 'name': o['name'], 'category': 'Mags', 'type': kind, 'price': o['price'], 'sell': P.sell_of(7000, o['price']), 'from': 'Imported from AOTI (%s): %s' % (TAG, o['how']), 'detail': d['detail'], 'tail': d['tail'],
                    'equip': d['equip'], 'grindPp': d['grind_pp'], 'grindAtp': d['grind_atp'], 'aoti': o['aoti_code'], **o['extra']})
    return out


def mag_patch(rows, now):
    """The mag table as itemmanager/MagImport.cs WritePatch writes it, from the rows of dev/Imported Items.json; the head as the file has it."""
    mags = [r for r in rows if 'magWait' in r or 'magTech' in r][:200]; B = lambda r, k: max(0, min(255, int(r.get(k, 0)))); head = now[:now.index('    name = ')].replace('\r\n', '\n')
    out = [head + '    name = "Item Manager: R-Mags (%d)"' % len(mags), '    desc = "The imported R-Mags and their PSP attack rows (wait, gap, shots, bullet kind)"', '    author = "PSU 360 Beta Private Server Item Manager"', '    is_enabled = true']
    def word(at, v, why): out.extend([''] + (['    # ' + why] if why else []) + ['    [[patch.be32]]', '        address = 0x%08X' % at, '        value = 0x%08X' % v])
    word(0x8270B000, len(mags), 'how many')
    for i, r in enumerate(mags):
        word(0x8270B004 + i * 8, int(r['item'], 16), '%s (%s, PSP %s)' % (r['name'], r['item'], r.get('magFrom', '?'))); word(0x8270B008 + i * 8, B(r, 'magWait') << 24 | B(r, 'magGap') << 16 | B(r, 'magShots') << 8 | B(r, 'magKind'), None)
    return '\n'.join(out).replace('\n', '\r\n') + '\r\n'


def game_files(want, game, put_in):
    """(path, bytes) of the two files as they would be; [] when they are so already."""
    a, b = os.path.join(game, IMPORTED), os.path.join(game, MAGS); raw, now = open(a, 'rb').read(), open(b, 'rb').read(); text = raw.decode('utf-8-sig'); rows = json.loads(text); mine = {o['code'] for o in want['mags']}
    new = [r for r in rows if r['item'].lower() not in mine] + (imported_rows(want) if put_in else [])
    if [r for r in new if r['item'].lower() in mine] == [r for r in rows if r['item'].lower() in mine]: new = rows
    body = text if new is rows else rows_text(text, mine, imported_rows(want) if put_in else []); patch = mag_patch(new, now.decode('utf-8'))
    if new is not rows and mag_patch(rows, now.decode('utf-8')).encode() != now: raise SystemExit('%s is not what the Item Manager writes from %s; nothing changed' % (MAGS, IMPORTED))
    return [(p, x) for p, x, y in ((a, (b'\xef\xbb\xbf' if raw[:3] == b'\xef\xbb\xbf' else b'') + body.encode('utf-8'), raw), (b, patch.encode('utf-8'), now)) if x != y and new is not rows]


def rows_text(text, mine, add):
    """The list's text without our rows, wherever they stand, and with `add` behind the last; every other character stays."""
    at, spans = text.index('[') + 1, []
    while True:
        k = at
        while text[k] in ' \t\r\n,': k += 1
        if text[k] == ']': break
        row, end = json.JSONDecoder().raw_decode(text, k); spans.append((at, k, end, row)); at = end
    out, first = text[:text.index('[') + 1], True
    for a, k, e, row in spans:
        if row['item'].lower() in mine: continue
        out += (text[a:k].lstrip(',') if first else text[a:k]) + text[k:e]; first = False
    nl = '\r\n' if '\r\n' in text else '\n'
    for r in add: out += ('' if first else ',') + nl + '  {' + ','.join(P.js(k) + ':' + P.js(v) for k, v in r.items()) + '}'; first = False
    return out + text[at:]


def write_game(files, kept, keep):
    for p, x in files:
        if keep and not os.path.exists(os.path.join(kept, os.path.basename(p))): shutil.copy2(p, os.path.join(kept, os.path.basename(p)))
        with open(p + '.new', 'wb') as f: f.write(x)
        os.replace(p + '.new', p)


def main():
    a = sys.argv[1:]; what = a[0] if a else ''; opt = lambda k, d: os.path.abspath(a[a.index(k) + 1]).replace('\\', '/') if k in a else d
    if what == 'release' and len(a) == 3: return release(os.path.abspath(a[1]), a[2])
    if what not in ('make', 'check', 'go', 'undo', 'sheets') or len(a) < 2: raise SystemExit(__doc__)
    folder, data = os.path.abspath(a[1]), opt('--data', P.DATA); P.DATA = data
    if what == 'make': return make(folder)
    want = wanted(folder)
    if what == 'sheets': return sheets(want)
    game = opt('--game', P.GAME if C.is_game(data) else ''); short = lacks(folder, want, game) if game else []; brief = lambda L: C.brief(L, '--all' in a)
    for x in short: print('NOT READY:', x)
    if what == 'check':
        if game and not short: print('ready: the patch and the server installed are ones these files fit')
        bad = problems(U.Game(data), want) + (['%s: our three mags' % os.path.basename(p) for p, _ in game_files(want, game, True)] if game else [])
        if not bad: print('all in: %d mags, %d boards' % (len(want['mags']), len(want['boards']))); return
        print('%d thing(s) not in:' % len(bad)); print('\n'.join('  ' + b for b in brief(bad))); print('go would:'); print('\n'.join('  ' + r for r in brief(put(U.Game(data), want, U.state(data, KEPT))))); return
    if P.game_running() and C.is_game(data): raise SystemExit('close the game first (it reads these files when it starts)')
    with U.Locks(data, '--locked' not in a):
        g, st, kept = U.Game(data), U.state(data, KEPT), os.path.join(data, KEPT); raw = dict(g.raw)
        if what == 'go':
            if short: raise SystemExit('nothing changed')
            more = game_files(want, game, True) if game else []; seen = as_others(want); before = U.others(g, seen); rep = put(g, want, st); g.new = {n: b for n, b in g.new.items() if b != raw[n]}
            if g.new:
                os.makedirs(kept, exist_ok=True); sums = st.setdefault('files', {})
                for n in g.new:
                    P.backup(n)
                    if n in sums: sums[n] = {'before': sums[n]['before'], 'after': C.sha(g.new[n])} if sums[n]['after'] == C.sha(raw[n]) else {'before': '', 'after': ''}; continue
                    with open(os.path.join(kept, n), 'wb') as f: f.write(raw[n])
                    sums[n] = {'before': C.sha(raw[n]), 'after': C.sha(g.new[n])}
                with open(os.path.join(kept, 'made.json'), 'w', encoding='utf-8') as f: json.dump(st, f, indent=1)
                C.write(data, g.new, raw)
            os.makedirs(kept, exist_ok=True); write_game(more, kept, True)
            U.Game.first.clear(); back = U.Game(data); bad = problems(back, want) + U.same(before, U.others(back, seen)) + (['the Item Manager\'s files'] if game and game_files(want, game, True) else [])
            if bad: raise SystemExit('read back wrong, run undo: ' + '; '.join(bad[:20]))
            print('\n'.join(brief(rep)) or 'everything is in already'); print('written:', ', '.join(list(g.new) + [os.path.basename(p) for p, _ in more]) or 'nothing'); print('read back: they are in, everything else is as it was')
        else:
            if not st: print('nothing of this tool is in the game files'); return
            if C.is_game(data) and '--held-checked' not in a: raise SystemExit('a bag that holds Delpi, Shato or Sonichi would name an item the game no longer has. To stop the sales and drops set on to 0 in sheets/aoti_weapons.json (gen, server build). Sure that nobody has one: undo with --held-checked')
            rep = take_out(g, st, want); more = game_files(want, game, False) if game else []
            for n, s in st.get('files', {}).items():
                p = os.path.join(kept, n)
                if s['after'] and s['after'] == C.sha(raw[n]) and os.path.exists(p) and C.sha(open(p, 'rb').read()) == s['before'] and not U.shorter(g, n, open(p, 'rb').read()): g.new[n] = open(p, 'rb').read(); rep.append(n + ': the very bytes from before')
            g.new = {n: b for n, b in g.new.items() if b != raw[n]}; C.write(data, g.new, raw); write_game(more, kept, False); shutil.rmtree(kept, ignore_errors=True)
            print('\n'.join(brief(rep))); print('written:', ', '.join(list(g.new) + [os.path.basename(p) for p, _ in more]) or 'nothing')


# ---------------------------------------------------------------- the server's sheets

def sheets(want):
    s, g = sheet(), U.Game(P.DATA); src = 'aoti_weapons.json; ' + TAG; det, val, cat, shop, syn = [], [], [], [], []; names = {r['item']: r['name'] for r in U.load('item_catalog.json')}; names.update({r['item'].lower(): r['name'] for r in P.read_json(os.path.join(P.DEV, 'Imported Items.json'), [])})
    empty = {'detail': '0' * 48, 'tail': '63' + '0' * 38, 'equip': '0' * 32, 'pp_seconds': 0, 'grind_pp': '0' * 20, 'grind_atp': '0' * 20}
    def item(c, name, folder, price, d):
        sell = P.sell_of(P.value_get(g.values, c)[1], price)
        if d: det.append({'id': 'item-' + c, 'item': c, **d, 'source': src})
        val.append({'id': 'value-' + c, 'item': c, 'price': price, 'sell': sell, 'source': src}); cat.append({'id': 'item-' + c, 'item': c, 'name': name, 'folder': folder, 'price': price, 'sell': sell, 'source': src})
    for o in want['mags']: item(o['code'], o['name'], 'Weapons - ' + U.TYPES[U.kind_of(o['code'])], o['price'], o['server'])
    for o in want['boards']:
        item(o['code'], o['names']['AE'], 'Synthesis Boards - ' + {10: 'Melee Weapons', 11: 'Ranged Weapons', 12: 'Technique Weapons'}[int(o['code'][2:4], 16)], o['price'], empty); out = bytes.fromhex(o['output'])
        outputs = [{'product': e[0], 'name': o['name'], 'rate': e[1], 'element': e[2], 'rank': e[3], 'minutes': e[3] * 60} for e in P.output_entries(out) if e[0] != '00000000']
        syn.append({'id': 'synth-' + o['code'], 'board': o['code'], 'board_name': o['names']['AE'], 'table': U.board_table(o['code']), 'row': -1, 'board_byte': 1, 'product': o['product'], 'product_name': o['name'], 'rate': outputs[0]['rate'], 'rank': outputs[0]['rank'], 'minutes': outputs[0]['minutes'], 'materials': materials(o, names), 'outputs': outputs})
    for o in want['worth']: item(o['code'], o['name'], 'Weapons - ' + U.TYPES[U.kind_of(o['code'])], o['price'], None)
    price = {**{r['item']: r['price'] for r in U.load('item_values.json')}, **{o['code']: o['price'] for o in want['mags']}}
    for r in s['shops']:
        shop.append({'id': '%s-%s' % (r['counter'], r['item']), 'counter': r['counter'], 'order': r['order'], 'item': r['item'], 'name': r['name'], 'price': price[r['item']], 'source': r['source'] + '; ' + src})
    for r in s['counter']: shop += [{'id': '%s-%s' % (r['id'], x['item']), 'counter': r['id'], 'order': i, 'item': x['item'], 'name': x['name'], 'price': price[x['item']], 'source': src} for i, x in enumerate(s['counter_items'])]
    clerks = [{**r, 'source': r['source'] + '; ' + TAG} for r in s['counter']]
    for f, new, key in (('shops', clerks, 'id'), ('item_details', det, 'item'), ('item_values', val, 'item'), ('item_catalog', cat, 'item'), ('shop_items', shop, 'id'), ('synthesis', syn, 'board')):
        path = os.path.join(P.SHEETS, f + '.json'); text = open(path, encoding='utf-8', newline='').read(); d = json.loads(text); mine = {r[key] for r in new}; keep = [r for r in d['rows'] if TAG not in r.get('source', '') and r.get(key) not in mine]
        d['rows'] = keep + new; nl = '\r\n' if '\r\n' in text else '\n'; out = (json.dumps(d, indent=1, ensure_ascii=False) + ('\n' if text.endswith('\n') else '')).replace('\n', nl)
        if out != text:
            with open(path, 'w', encoding='utf-8', newline='') as h: h.write(out)
        print(f, len(new), 'rows')


if __name__ == '__main__':
    main()
