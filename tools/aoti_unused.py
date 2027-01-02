"""The whips and slicers AOTI has beyond the eight sold there (added 2026-12-29: 'there should be way more whips than just 2', 'there are c grade whips in aoti'). Dev tool, never shipped.
Used by tools/unused_weapons.py, which puts them into the game like every weapon Sega left unused (batches 6: ranks C and B, 7: A and S).

usage: python -X utf8 tools/aoti_unused.py add      their rows and drops in sheets/unused_weapons.json (then change what you like by hand; a row that is there stays)
       python -X utf8 tools/aoti_unused.py check-catalogue [<catalogue.json>]      every code against the catalogue of AOTI's missing weapons: name, stars, slot, model (preflight runs it too, on the copy in the repo)
       python -X utf8 tools/aoti_unused.py numbers  how the numbers compare with Sega's own of Portable

Where each thing comes from (E:/psu-work/whips/items/CENSUS.md):
 - the model: the first twelve have theirs in the beta already (itemWeaponList names it, slots 305, 306, 310-313, 315, 316, 320-323); the others' stand in the AOTI 360 add-on's xf_ItemWeaponAll.afs under
   IW_<type>_<maker>_<number>.nbl, with nothing in its item tables pointing at them. They are laid out as the beta's (the way the mags came in, ~/psu-work/items/mags/models.py) and added to the archive's end.
   rr.ynj, the slicers' flying blade, comes along; the beta's own slicer archives have none.
 - number: the item's, the same in AOTI's rows and in Portable (258 names of 258 agree); check-catalogue holds every code against the other team's catalogue. The number in a model's file name is another one.
 - name, stars and rank: Sega's, from Phantasy Star Portable (English text, itemWeaponParam_12/13, itemCommonInfo); the twelve's also in the 2010 online table. No name here is made up.
 - numbers: Vish Tien, Vish Kuseb, Fuma-hiken and Kubiri-hiken have Sega's own row in AOTI's ga_tbl.nbl (PC), as Vish and Hiken have theirs; it is taken as it is. All others by the rule of
   tools/unused_numbers.py. But that has four whips and four slicers to learn from, and AOTI's have much less accuracy and a lower requirement than the beta's scale gives their rank: by the rule alone a whip
   of 1 star would have more accuracy than Vish. So each number is also held against AOTI's own line: x how far the line's weapon of the same stars (below 7: its first, Vish or Hiken) is from the rule.
   A Kubara copy is its original x what its online number is of the original's (the 2010 table has eight pairs); the three it lacks take the ratio of the first pair.
 - description: AOTI's for the twelve in three languages; Portable 2's English for the others, in all three languages.
 - element and status: Sega's rows (AOTI's for the four, Portable's for the others); a status the beta has no number for is left out.
 - boards: AOTI's list keeps a place for each of the twelve (0d0a4b, 4c, 50-53, 55, 56, 5a-5d), and Portable 2's board texts name the materials: Vestaline or Vulcaline, Slaterian, the maker's wood."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

AFS = 'E:/psu-work/items/aoti/xf_ItemWeaponAll.afs'
PORTABLE2 = 'E:/psu-work/pspiarts/work/p2_explain.json'      # Portable 2's descriptions, by list; 44 GRM whips, 46 Tenora's, 47 Kubara's, 49 Yohmei slicers, 51 Kubara's
TEXTS = {'0c00': 44, '0c02': 46, '0c03': 47, '0d01': 49, '0d03': 51}
def batch_of(stars): return 6 if stars < 7 else 7      # ranks C and B come first ('C and B before the rest', 2026-12-29); 8 and 9 are free, 10 and up belong to AOTI's other types

#        code: (name, stars, element, percent, status, its level, board, slot and file of its model in AOTI 360's archive)
# The code is the item's number, the same in AOTI's rows and in Portable (E:/psu-work/aotimissing/catalogue.json). The file's last number is only the model's place + 1: what an AOTI row names in its byte 2.
IN_BETA = {
    '010c0702': ('Vish Tien', 8, 'light', 32, '', 0, '0d0a4b00', 452, 'IW_12_3_08.nbl'),
    '010c0802': ('Vish Kuseb', 9, 'fire', 36, 'stun', 2, '0d0a4c00', 453, 'IW_12_3_09.nbl'),
    '010c0003': ('Vishic', 8, '', 0, 'confusion', 2, '0d0a5000', 457, 'IW_12_4_01.nbl'),
    '010c0103': ('Vish Adac', 10, '', 0, 'confusion', 2, None, 458, 'IW_12_4_02.nbl'),
    '010c0203': ('Vish Fearac', 11, '', 0, 'confusion', 2, None, 459, 'IW_12_4_03.nbl'),
    '010c0303': ('Vish Diragac', 12, '', 0, 'confusion', 2, None, 460, 'IW_12_4_04.nbl'),
    '010d0701': ('Fuma-hiken', 8, '', 0, '', 0, '0d0a5500', 473, 'IW_13_2_08.nbl'),
    '010d0801': ('Kubiri-hiken', 9, '', 0, '', 0, '0d0a5600', 474, 'IW_13_2_09.nbl'),
    '010d0003': ('Hikec', 8, '', 0, '', 0, None, 478, 'IW_13_4_01.nbl'),
    '010d0103': ('Shura-hikec', 10, '', 0, '', 0, None, 479, 'IW_13_4_02.nbl'),
    '010d0203': ('Sanzu-hikec', 11, '', 0, '', 0, None, 480, 'IW_13_4_03.nbl'),
    '010d0303': ('Asura-hikec', 12, '', 0, '', 0, None, 481, 'IW_13_4_04.nbl'),
}
IN_AOTI = {
    '010c0002': ('Vi Dorre', 1, '', 0, 'poison', 1, None, 445, 'IW_12_3_01.nbl'),
    '010c0102': ('Vi Budd', 2, '', 0, 'poison', 1, None, 446, 'IW_12_3_02.nbl'),
    '010c0202': ('Vi Gudde', 3, '', 0, 'poison', 1, None, 447, 'IW_12_3_03.nbl'),
    '010c0302': ('Vi Irra', 4, '', 0, 'poison', 1, None, 448, 'IW_12_3_04.nbl'),
    '010c0402': ('Vi Orre', 5, '', 0, 'poison', 1, None, 449, 'IW_12_3_05.nbl'),
    '010c0502': ('Vi Bapp', 6, '', 0, 'poison', 1, None, 450, 'IW_12_3_06.nbl'),
    '010c0403': ('Vi Buc', 6, '', 0, 'confusion', 2, None, 462, 'IW_12_4_06.nbl'),
    '010c0503': ('Splac', 8, '', 0, 'confusion', 2, None, 463, 'IW_12_4_07.nbl'),
    '010c0603': ('Sonic Splendoc', 10, '', 0, 'confusion', 2, None, 464, 'IW_12_4_08.nbl'),
    '010c0703': ('Amore Rose', 5, 'fire', 18, '', 0, None, 461, 'IW_12_4_05.nbl'),
    '010c0803': ('Gigas Spinner', 10, '', 0, 'stun', 2, None, 465, 'IW_12_4_09.nbl'),
    '010c0600': ('Splasher', 7, 'ice', 21, '', 0, None, 441, 'IW_12_1_08.nbl'),
    '010c0700': ('Peace Breaker', 8, 'lightning', 22, '', 0, None, 442, 'IW_12_1_09.nbl'),
    '010c0800': ('Bloody Shower', 9, 'fire', 23, '', 0, None, 443, 'IW_12_1_10.nbl'),
    '010c0900': ('Sonic Splendor', 10, 'light', 33, '', 0, None, 444, 'IW_12_1_11.nbl'),
    '010d0001': ('Beni-kunai', 1, 'fire', 16, '', 0, None, 466, 'IW_13_2_01.nbl'),
    '010d0101': ('Ai-kunai', 2, 'ice', 18, '', 0, None, 467, 'IW_13_2_02.nbl'),
    '010d0201': ('Hisu-kunai', 3, '', 0, '', 0, None, 468, 'IW_13_2_03.nbl'),
    '010d0301': ('Kou-kunai', 4, 'lightning', 22, '', 0, None, 469, 'IW_13_2_04.nbl'),
    '010d0401': ('Kara-kunai', 5, 'ground', 24, '', 0, None, 470, 'IW_13_2_05.nbl'),
    '010d0501': ('Fuji-kunai', 6, 'dark', 26, '', 0, None, 471, 'IW_13_2_06.nbl'),
    '010d0403': ('Kunaic', 6, 'light', 25, '', 0, None, 483, 'IW_13_4_06.nbl'),
    '010d0503': ('Rappy Fan', 4, 'light', 21, '', 0, None, 482, 'IW_13_4_05.nbl'),
    '010d0603': ('Blitzgazer', 10, '', 0, '', 0, None, 484, 'IW_13_4_07.nbl'),
}
SEGAS = {      # AOTI's rows of ga_tbl.nbl (PC, c350fa9e8747437372770fde752308a5); the seconds as AOTI's 360 rows of the same line have them (whips 408 for 263 PP, slicers 277 for 311)
    '010c0702': dict(pp=271, atp=209, ata=123, need=251, atp_low=126, seconds=420), '010c0802': dict(pp=279, atp=226, ata=156, need=274, atp_low=137, seconds=432),
    '010d0701': dict(pp=320, atp=422, ata=126, need=284, atp_low=310, seconds=285), '010d0801': dict(pp=329, atp=461, ata=171, need=310, atp_low=351, seconds=293)}
LINE = {12: ('010c0602', '010c0702', '010c0802', '010c0902', '010c0a02', '010c0b02'), 13: ('010d0601', '010d0701', '010d0801', '010d0901', '010d0a01', '010d0b01')}      # AOTI's own line, 7 to 12 stars
COPY_OF = {'010c0003': '010c0602', '010c0103': '010c0902', '010c0203': '010c0a02', '010c0303': '010c0b02', '010d0003': '010d0601', '010d0103': '010d0901', '010d0203': '010d0a01', '010d0303': '010d0b01',
           '010c0403': '010c0502', '010c0503': '010c0600', '010c0603': '010c0900', '010d0403': '010d0501'}      # Vi Buc of Vi Bapp, Splac of Splasher, Sonic Splendoc of Sonic Splendor, Kunaic of Fuji-kunai: by their description or their model's shape
# Portable's own attack of each, only for the comparison `numbers` prints
PORTABLE = {'010c0602': 184, '010c0002': 29, '010c0102': 43, '010c0202': 65, '010c0302': 90, '010c0402': 118, '010c0502': 141, '010c0702': 217, '010c0802': 252, '010c0600': 147, '010c0700': 174, '010c0800': 201, '010c0900': 229,
            '010d0601': 233, '010d0001': 36, '010d0101': 55, '010d0201': 82, '010d0301': 115, '010d0401': 149, '010d0501': 179, '010d0701': 275, '010d0801': 319}
# In AOTI's itemEnemyDrop the Kakuwane gives the whips, the Zamvapas (the Galvapas' kin, which the beta lacks) the slicers; the others are what Sega's table gives blades, as in the batches before
FAMILY = {12: ('kakuwane', 'ubakurada', 'rappy-poreck'), 13: ('galvapas', 'orgdus')}


def model_of(code): return {**IN_BETA, **IN_AOTI}[code][7:9]      # (slot, file name) in AOTI 360's archive


def numbers_of(num, code, names):
    """(numbers, own): see the head of this file."""
    import unused_numbers as N, unused_weapons as U
    F = ('pp', 'atp', 'ata', 'need'); t, m = U.kind_of(code), U.maker_of(code); stars = names[code][1]; line, sega = (2 if t == 12 else 1), {w['code']: w for w in num.have}
    rule = lambda m, st: num.of(t, m, st, None)[0]; atl = lambda c: SEGAS.get(c) or {k: sega[c][k] for k in F}
    if code in SEGAS: n = {k: SEGAS[code][k] for k in F}
    elif code in COPY_OF:
        o = COPY_OF[code]; base = numbers_of(num, o, names)[0] if o in names else atl(o); known = lambda c: num.net.get((t, N.key(names[c][0] if c in names else sega[c]['name'])))
        a, b = (known(code), known(o)) if known(code) and known(o) else (known('01%02x0003' % t), known(LINE[t][0])); n = {k: round(base[k] * a[k] / b[k]) for k in F}
    else:
        like = max(stars, 7); q = {k: atl(LINE[t][like - 7])[k] / rule(line, like)[k] for k in F}; n = {k: round(rule(m if m < 3 else line, stars)[k] * q[k]) for k in F}
    r = rule(m, stars); low = SEGAS[code]['atp_low'] if code in SEGAS else round(n['atp'] * (.6 if t == 12 else .8)); sec = SEGAS[code]['seconds'] if code in SEGAS else round(n['pp'] * (408 / 263 if t == 12 else 277 / 311))      # AOTI: the lowest hit and the time to refill, of every whip and slicer
    return {**n, 'atp_low': low, 'seconds': sec}, {k: round(n[k] / r[k], 2) for k in F}


def words(code):
    """Its description in three languages, and whose it is."""
    import item_explain as X, pc_items as P, unused_weapons as U
    if code in IN_BETA:
        n, g, i = P.text_place(code); pc = X.Pc(); w = {l: pc.text(l, P.EXPLAIN_LISTS.index(n), g, i) for l in U.LANGS}
        if all(w.values()): return w, 'AOTI (xf_ItemExplaneTex, three languages)'
    t = json.load(open(PORTABLE2, encoding='utf-8'))[TEXTS[code[2:4] + code[6:]]][int(code[4:6], 16)]
    if not t: raise SystemExit('no description for ' + code)
    return {l: t for l in U.LANGS}, 'Portable 2 (English in all three)'


def recipe(name, code, stars, element):
    """Portable 2's board texts name the materials; how many: as AOTI's boards of Vish and Hiken, the same line one star below. A Kubara board: what the tool gives every Kubara board of the rank."""
    import unused_weapons as U
    r = U.recipe_of(name, code, stars, None, element, None)
    if U.maker_of(code) != 3: r['materials'] = [[r['materials'][0][0], 7], [r['materials'][1][0], 3], [r['materials'][2][0], 3]]; r['rate'] = 74
    return r


def rows():
    import unused_weapons as U, unused_numbers as N, pc_items as P
    s = U.sheet(); have = {r['code'] for r in s['rows']}; num = N.Numbers(P.DATA, have | set(IN_BETA) | set(IN_AOTI)); stock = {}
    for r in U.load('shop_items.json'):
        if U.TAG not in r.get('source', ''): stock.setdefault(r['item'], []).append(r['counter'])
    out = []
    for code, (name, stars, el, pct, st, lv, board, _, _) in {**IN_BETA, **IN_AOTI}.items():
        t, m = U.kind_of(code), U.maker_of(code); rank = N.rank(stars); net = num.net.get((t, N.key(name))); numbers, own = numbers_of(num, code, {**IN_BETA, **IN_AOTI})
        text, whose = words(code); r = dict(code=code, name=name, type=U.TYPES[t], maker=U.MAKERS[m], rank=U.RANKS[rank], stars=stars, install=True,
            online={'stars': net['stars'], 'pp': net['pp'], 'atp': net['atp'], 'ata': net['ata'], 'need': net['need']} if net else None, numbers=numbers, own=own, stronger=num.stronger(t, rank, numbers), element=el, element_percent=pct,
            status=st, status_level=lv, glow=0, sound=0, price=U.PRICES[stars], shops=stock[U.SOLD_LIKE[m if m < 3 else 2, rank]] if rank < 3 else [])
        if board: r['board'] = dict(code=board, price=U.BOARD_PRICES[stars], shops=stock[U.BOARD_LIKE[m]], **recipe(name, code, stars, el))
        r['batch'] = batch_of(stars); r['words'] = text
        r['from'] = 'name, stars, rank: Portable; model: %s; numbers: %s; description: %s' % ('the beta' if code in IN_BETA else "AOTI 360's " + model_of(code)[1], "AOTI's own row" if code in SEGAS else 'its original x the online ratio' if code in COPY_OF else 'the rule, held against AOTI\'s line', whose)
        if code in IN_AOTI: r['aoti_model'] = model_of(code)[1]
        out.append(r)
    return out


def drops(new, had):
    """A and S weapons with no board, once for both batches: the weapon itself, as rare as in the batches before (S 0.3% from level 75, A 0.5% from level 50), shared out over the kinds of creature that give them in AOTI."""
    out, load = [], {}
    for r in sorted(new, key=lambda r: (-r['stars'], r['code'])):
        if r['rank'] not in 'AS' or 'board' in r: continue
        fam = FAMILY[int(r['code'][2:4], 16)]; k = min(fam, key=lambda e: (load.get(e, 0), fam.index(e))); load[k] = load.get(k, 0) + 1
        out.append({'item': r['code'], 'name': r['name'], 'from': k, 'percent': .3 if r['rank'] == 'S' else .5, 'level': 75 if r['rank'] == 'S' else 50, 'why': r['rank'] + ' weapon'})
    return had + out


CATALOGUE, COPY = 'E:/psu-work/aotimissing/catalogue.json', os.path.join(HERE, 'aoti_unused_catalogue.json')


def catalogue_problems(rows, has, sheet=()):
    """What of this list, and of the sheet's rows of batches 6 and 7, is not what the catalogue says of the same code. has: {code: (name, stars, slot, file)}."""
    by, bad = {r['code']: r for r in rows}, []
    for c, (name, stars, slot, file) in has.items():
        r = by.get(c)
        if r is None: bad.append('%s %s: the catalogue has no such weapon' % (c, name)); continue
        if name not in (r['name'], r['other_spelling']): bad.append('%s is %s in the catalogue, not %s' % (c, r['name'], name))
        if stars != r['stars']: bad.append('%s %s: %s stars in the catalogue, not %d' % (c, name, r['stars'], stars))
        if [slot] != r['aoti_slots'] or file != r['file']: bad.append("%s %s: AOTI's model %s %s in the catalogue, not %d %s" % (c, name, r['aoti_slots'], r['file'], slot, file))
    mine = {r['code']: r for r in sheet if r.get('batch') in (6, 7)}
    if sheet: bad += ['%s: in the sheet or in this list only' % c for c in sorted(set(mine) ^ set(has))]
    for c, r in mine.items():
        if c in has and (r['name'], r['stars']) != has[c][:2] or c in IN_AOTI and r.get('aoti_model') != has[c][3] or r['batch'] != batch_of(r['stars']): bad.append('%s %s: the sheet says something else' % (c, r['name']))
    return bad + ['%s %s is in the catalogue, not here' % (c, r['name']) for c, r in by.items() if c not in has]


def mine(): return {c: (v[0], v[1], v[7], v[8]) for c, v in {**IN_BETA, **IN_AOTI}.items()}


def check_catalogue(path=None):
    """(problems, where from). Reads the catalogue when it is there and renews the repo's copy of the columns it needs; else the copy."""
    path = path or CATALOGUE; keep = ('code', 'name', 'other_spelling', 'stars', 'aoti_slots', 'model', 'file')
    if os.path.exists(path):
        rows = [r for r in json.load(open(path, encoding='utf-8'))['rows'] if r['code'][:4] in ('010c', '010d')]
        if os.path.exists(AFS):
            with open(AFS, 'rb') as f:
                n = struct.unpack('<4sI', f.read(8))[1]; t = f.read(8 * n + 8); f.seek(struct.unpack_from('<I', t, 8 * n)[0]); names = [x[:32].split(b'\0')[0].decode() for x in struct.iter_unpack('48s', f.read(48 * n)) for x in x]
            for r in rows: r['file'] = names[r['aoti_slots'][0]]
            with open(COPY, 'w', encoding='utf-8', newline='\n') as f: f.write('[\n' + ',\n'.join('  ' + json.dumps({k: r[k] for k in keep}, ensure_ascii=False) for r in rows) + '\n]\n')
    else: path = COPY
    import unused_weapons as U
    return catalogue_problems(json.load(open(COPY, encoding='utf-8')), mine(), U.sheet()['rows']), path


def main():
    import unused_weapons as U
    if sys.argv[1:2] == ['check-catalogue']:
        bad, path = check_catalogue(*sys.argv[2:3]); print('\n'.join(bad) or 'all %d codes are as in %s: name, stars, slot, model' % (len(mine()), path))
        wrong = mine(); wrong['010c0403'], wrong['010c0703'] = wrong['010c0703'], wrong['010c0403']; seen = catalogue_problems(json.load(open(COPY, encoding='utf-8')), wrong)      # Vi Buc and Amore Rose changed round, as they were until 2026-12-29
        print('two codes changed round on purpose:', '%d problems, as it should be: %s' % (len(seen), seen[0]) if seen else 'NOT NOTICED'); sys.exit(bool(bad) or not seen)
    if sys.argv[1:] == ['numbers']:
        s = {r['code']: r for r in U.sheet()['rows']}; vish = {12: ('010c0602', 185), 13: ('010d0601', 366)}
        for c, a in PORTABLE.items():
            if c in s: b, h = vish[int(c[2:4], 16)]; print('%s %-14s %2d stars  ATP %3d = %.2f of %s; Portable %3d = %.2f' % (c, s[c]['name'], s[c]['stars'], s[c]['numbers']['atp'], s[c]['numbers']['atp'] / h, 'Vish' if b[3] == 'c' else 'Hiken', a, a / PORTABLE[b]))
        return
    if sys.argv[1:] != ['add']: raise SystemExit(__doc__)
    s = U.sheet(); have = {r['code'] for r in s['rows']}; new = [r for r in rows() if r['code'] not in have]
    for r in new: print(r['code'], r['name'], r['rank'], r['stars'], r['numbers'], r['own'], r['stronger'], 'board' if 'board' in r else 'shops %d' % len(r['shops']) if r['shops'] else 'drop')
    s['drops'] = drops(new, s['drops']); s['rows'] = sorted(s['rows'] + new, key=lambda r: r['code'])
    for k in ('words', 'from', 'aoti_model'):
        if k not in s['columns']: s['columns'].append(k)
    U.write_sheet(s); print(len(new), 'rows,', sum('board' in r for r in new), 'boards')


if __name__ == '__main__':
    main()
