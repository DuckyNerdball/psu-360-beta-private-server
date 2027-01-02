"""The parts of Gawik's Desert Arms Shop that were missing (added 2026-12-30; the user: 'for the missing items fix them from aoti'). Dev tool, never shipped.

usage: python -I -X utf8 tools/arms_parts.py install [--data <DATA folder>] [--dry]    the game files (FILES), then run tools/item_tables.py go
       python -I -X utf8 tools/arms_parts.py check   [--data <DATA folder>]            reads the files back; exit 1 on a problem
       python -I -X utf8 tools/arms_parts.py undo    [--data <DATA folder>] [--dry]    no items any more, as SEGA left them; then tools/item_tables.py go
       python -I -X utf8 tools/arms_parts.py sheets                                    their rows in this checkout's sheets (then tools/gen.py)

Why they were missing. AOTI's disc has their names (ga_Text_AE.nbl, ItemGeneralText groups 6 and 13) and the beta has explanations for most, but they are no items there: itemCommonInfo says FF (switched off) for 0707 36, 38,
39, 43 and 44, the table of 0707 ends at 51 (before Note Seed's 52), the metals' group 070E has no numbers at all, and none has a price. SEGA switched them on online later. tools/pc_items.py takes only what AOTI's tables
call an item, so it passed them by. Numbers and names here are AOTI's (names in F and G: AOTI 360's own files), the stars are PSUPedia's (re-psupedia.info, each item's page), the price is what AOTI's tables give the parts
beside them, but Titania's, whose selling price PSUPedia has (5000).
What is written, all found as it is and changed in place, so what other tools put in stays:
 - ga_ItemParam.nbl itemCommonInfo: 0707 up to 52, 070E up to 15; only ITEMS get their stars, the other metals stay no items
 - ga_Text_AE/F/G.nbl ItemGeneralText: the names, in all three
 - xf_ItemExplaneTex_AE/F/G.afs and itemExplaneIndex: the metals have room for 15 explanations and need 22: the seven gems behind them (070F) move to the end of the list, as tools/exclusive_grinder.py did with the goggles,
   and the seven places are the new metals' (SEGA's own words for a metal and a gem). Seven more of the 4,608 entries
 - xf_ItemShopData.afs item00ValueData: the prices. Edel Harp and Edel Elym have none: SEGA's are bound to the account, a shop gives nothing for them (byte +13, 80: "This item cannot be sold.", comes with the bag)"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import item_explain as X, pack_check, pc_items as P, room_ticket as T      # noqa: E401, E402

NONE = 0xC0
# code: (name, stars, price, bound)
ITEMS = {'07073600': ("Flowen's Soul", 7, 10000, 0), '07073800': ("Donoph's Soul", 9, 10000, 0), '07073900': ("Jou'un's Soul", 14, 10000, 0), '07074300': ('Edel Elym', 15, 0, 1), '07074400': ('Edel Harp', 15, 0, 1),
         '07075200': ('Note Seed', 3, 5000, 0), '070e0200': ('Armania', 9, 10000, 0), '070e0400': ('Morbinia', 11, 10000, 0), '070e0500': ('Titania', 12, 100000, 0), '070e0800': ('Rubinad', 9, 10000, 0),
         '070e0f00': ('Recnad', 13, 100000, 0), '070e1500': ('Lithnia', 13, 100000, 0)}
rarity = lambda stars: min(stars - 1, 11)      # the game keeps 0 to 11 and shows one more (823DF1A0)
PARTS, METALS, GEMS = 6, 13, 14                # ItemGeneralText's groups: 0707, 070E, 070F
OLD, NEW = {PARTS: 82, METALS: 15}, {PARTS: 83, METALS: 22}
LIKE = {k: 9 for k in range(15, 21)}; LIKE[21] = 0      # whose explanation a new metal has: gems as Tormad ("A gemstone. Durable and works well with Im-photons.", PSUPedia's words for Recnad), Lithnia as Copernia
LANGS = ('AE', 'F', 'G')
TEXTS, EXPLAINS = {l: P.lang_text(l) for l in LANGS}, {l: P.EXPLAIN.replace('_AE.', '_%s.' % l) for l in LANGS}
FILES = (P.PARAM, P.SHOP) + tuple(TEXTS.values()) + tuple(EXPLAINS.values())
WHY = "a part of Gawik's Desert Arms Shop (request 2026-12-30: 'for the missing items fix them from aoti'): number and name AOTI's, stars PSUPedia's; tools/arms_parts.py"
place = lambda code: (int(code[2:4], 16) - 1, int(code[4:6], 16))


def lang_groups(l):
    """AOTI 360's own ItemGeneralText in one language."""
    path = os.path.join(P.AOTI if l == 'AE' else P.AOTI_TEXT, TEXTS[l])
    return P.text_groups(bytes(P.by_name(P.read_nbl(path), P.lang_file('ItemGeneralText_AE.bin', l)[:-4]).d))


class Game:
    def __init__(self, data):
        self.data = data; self.raw = {n: open(os.path.join(data, n), 'rb').read() for n in FILES}
        self.param = P.read_nbl(os.path.join(data, P.PARAM)); self.common = P.Common(P.by_name(self.param, 'itemCommonInfo'))
        self.index = X.Index(P.by_name(self.param, 'itemExplaneIndex')); self.list = P.EXPLAIN_LISTS.index('ItemGeneralText_AE.bin')
        self.texts = {l: P.read_nbl(os.path.join(data, n)) for l, n in TEXTS.items()}; self.parts = {}
        for l, n in EXPLAINS.items(): d, names = X.afs_parts(self.raw[n]); self.parts[l] = (list(d), names)
        self.slot, self.values = P.value_file(self.raw[P.SHOP])

    def general(self, l): return P.by_name(self.texts[l], P.lang_file('ItemGeneralText_AE.bin', l)[:-4])
    def groups(self, l): return P.text_groups(bytes(self.general(l).d))
    def set_names(self, l, group, names): f = self.general(l); g = P.text_groups(bytes(f.d)); g[group] = names; f.d = bytearray(P.text_write(bytes(f.d), g))
    def first(self, g): return self.index.first(self.list, g)
    def words(self, l, e): d = self.parts[l][0]; return X.entry_text(d[e]) if e < len(d) else None
    def there(self): return all(self.common.get(c) not in (None, NONE) for c in ITEMS)
    def none(self): return all(self.common.get(c) in (None, NONE) for c in ITEMS)

    def out(self):
        new = dict(self.raw); was = Game(self.data)
        for n, now, then in [(P.PARAM, self.param, was.param)] + [(TEXTS[l], self.texts[l], was.texts[l]) for l in LANGS]:
            b = P.pack_nbl(now)
            if b != P.pack_nbl(then): new[n] = b
        b = P.pack_nbl([self.values])
        if b != P.pack_nbl([was.values]): new[P.SHOP] = P.write_afs(self.raw[P.SHOP], {self.slot: b})
        for l in LANGS:
            if self.parts[l][0] != was.parts[l][0]: new[EXPLAINS[l]] = X.afs_build(*self.parts[l], l)
        return new


def rest(g):
    """Everything these files say about anything else: what must come out as it was."""
    mine = {(int(c[2:4], 16) - 1, int(c[4:6], 16)) for c in ITEMS}; c = g.common; items, words = {}, {}
    for t, v, e in c.all_entries():
        bp, cnt, ng, starts, counts, _, _ = c.groups(e)
        for k in range(ng):
            for i in range(counts[k]):
                at = bp + starts[k] + i; b = c.f.d[at] if at < len(c.f.d) and starts[k] + i < cnt else None
                if t == 7 and k in OLD and (k, i) not in mine and b == NONE: continue      # no item before and after
                if t != 7 or (k, i) not in mine: items[t, v, k, i] = b
    new = lambda gr, i: gr in OLD and ((gr, i) in mine or i >= OLD[gr])
    names = {(l, f.name): [[s for i, s in enumerate(ls) if not new(gr, i)] if f is g.general(l) else ls for gr, ls in enumerate(P.text_groups(bytes(f.d)))] for l in LANGS for f in g.texts[l]}
    for l in LANGS:
        d = g.parts[l][0]; files = {f.name[:-4]: P.text_groups(bytes(f.d)) for f in g.texts[l]}
        for k in range(8):
            gr = files.get(P.lang_file(P.EXPLAIN_LISTS[k], l)[:-4]) or files.get(P.EXPLAIN_LISTS[k][:-4]) or []
            for n in range(g.index.n[k]):
                f = g.index.first(k, n); own = min([x for x in g.index.firsts() if x > f] + [len(d)]) - f
                many = min(own, len(gr[n]) if n < len(gr) else 0)
                if k == g.list and n == METALS: many = OLD[METALS]
                words[l, k, n] = [d[f + i] for i in range(many) if not (k == g.list and n == PARTS and i >= OLD[PARTS])]
    others = {f.name: bytes(f.d) for f in g.param if not f.name.startswith(('itemCommonInfo', 'itemExplaneIndex'))}
    prices = {}; v = g.values; r = v.root()
    for t in range(15):
        count, table = v.u32(r + t * 8), v.u32(r + t * 8 + 4)
        for i in range(count):
            n, rate, at = v.u16(table + i * 8), v.u16(table + i * 8 + 2), v.u32(table + i * 8 + 4)
            prices[t, i] = rate, [(v.u32(at + j * 8), v.u32(at + j * 8 + 4)) for j in range(n) if '%08x' % v.u32(at + j * 8) not in ITEMS]
    return items, words, names, others, prices


def put_in(g):
    a, b, n = g.first(METALS), g.first(GEMS), len(g.parts['AE'][0]); many = len(g.groups('AE')[GEMS])
    if b != a + OLD[METALS] or many != NEW[METALS] - OLD[METALS] or any(len(g.parts[l][0]) != n for l in LANGS): raise SystemExit("the gems' explanations are not right behind the metals' (%d, %d, %d); nothing changed" % (a, b, many))
    if n + many > X.CAP: raise SystemExit('no room for %d explanations: %d of %d' % (many, n, X.CAP))
    for l in LANGS:
        d = g.parts[l][0]; d.extend(d[b:b + many])
        for k, like in LIKE.items(): d[a + k] = d[a + like]
        real = lang_groups(l); all_names = g.groups(l)
        for gr in OLD:
            names = list(all_names[gr])
            if len(names) != OLD[gr] or len(real[gr]) < NEW[gr]: raise SystemExit('%s: %d names in group %d; nothing changed' % (TEXTS[l], len(names), gr))
            names += real[gr][OLD[gr]:NEW[gr]]
            for c in ITEMS:
                if place(c)[0] == gr: names[place(c)[1]] = real[gr][place(c)[1]].strip()
            g.set_names(l, gr, names)
    g.index.set_first(g.list, GEMS, n)
    for c in ('07075200', '070e1500'): g.common.extend(c, {})
    for c, (_, stars, price, _) in ITEMS.items():
        g.common.set(c, rarity(stars))
        if price: P.value_put(g.values, c, price)


def take_out(g):
    a, b, n = g.first(METALS), g.first(GEMS), len(g.parts['AE'][0]); many = NEW[METALS] - OLD[METALS]
    if b == a + OLD[METALS]: raise SystemExit('the gems are where SEGA has them, but the parts are items: not as this tool leaves it; nothing changed')
    for l in LANGS:
        d = g.parts[l][0]; d[a + OLD[METALS]:a + NEW[METALS]] = d[b:b + many]
        if b + many == n: del d[b:]
        for gr in OLD:
            names = g.groups(l)[gr][:OLD[gr]]
            for c in ITEMS:
                if gr == PARTS == place(c)[0] and place(c)[1] < OLD[PARTS]: names[place(c)[1]] = ''
            g.set_names(l, gr, names)
    g.index.set_first(g.list, GEMS, a + OLD[METALS])
    for c in ITEMS:
        g.common.set(c, NONE)
        slot, key = P.value_slot(g.values, c); v = g.values; k, at = v.u16(slot), v.u32(slot + 4)
        for j in range(k):
            if v.u32(at + j * 8) == key: v.set16(slot, k - 1); T.cut(v, at + j * 8, 8); break


def problems(data):
    g, bad = Game(data), []
    if not g.there(): return ["the parts of Gawik's shop are not in the game files"]
    for c, (name, stars, price, _) in ITEMS.items():
        gr, k = place(c)
        if g.common.get(c) != rarity(stars): bad.append('itemCommonInfo says %s of %s' % (g.common.get(c), name))
        if g.groups('AE')[gr][k] != name: bad.append('%s is named %r' % (name, g.groups('AE')[gr][k]))
        if P.value_get(g.values, c)[0] != price: bad.append('%s costs %d' % (name, P.value_get(g.values, c)[0]))
        for l in LANGS:
            if not (g.groups(l)[gr][k] or '').strip(): bad.append('%s has no name in %s' % (name, l))
            if X.blank(g.words(l, g.first(gr) + k)): bad.append('%s has no explanation in %s' % (name, l))
    if 'different metals' not in (g.words('AE', g.first(METALS) + 21) or '') or 'gemstone' not in (g.words('AE', g.first(METALS) + 15) or ''): bad.append('a new metal has the wrong explanation')
    if 'mysterious' not in (g.words('AE', g.first(GEMS)) or ''): bad.append('the gems lost their explanations')
    return bad


def run(data, what, dry):
    P.DATA = data
    if not dry and T.real(data) and P.game_running(): raise SystemExit('close the game first (it reads these files when it starts)')
    with T.Lock(T.real(data) and not dry):
        g = Game(data); before = rest(g)
        if g.there() if what == 'install' else g.none(): print('nothing to do'); return
        if not (g.none() if what == 'install' else g.there()): raise SystemExit('only some of the parts are there: another tool wrote there; nothing changed')
        (put_in if what == 'install' else take_out)(g); after = rest(g)
        if after != before: raise SystemExit('something else would change (part %s); nothing written' % [i for i in range(5) if after[i] != before[i]])
        new = g.out(); todo = [n for n in FILES if new[n] != g.raw[n]]; bad = [m for n in todo if n.endswith('.nbl') for m in pack_check.problems(new[n])]
        if bad: raise SystemExit('a pack the game could not load would come out; nothing written:\n  ' + '\n  '.join(bad))
        print('would write:' if dry else 'writing:', ', '.join(todo))
        if dry: return
        for n in todo: P.backup(n); T.write(data, n, new[n], g.raw[n])
        if rest(Game(data)) != before or what == 'install' and problems(data): raise SystemExit('read back wrong: ' + '; '.join(problems(data)))
        print('read back right. Now tools/item_tables.py go')


def sheets():
    done = 0; rate = 500      # what a shop gives for materials, in 1/10000 (item00ValueData category 7)
    for name, row in ((n, r) for c, (item, stars, price, bound) in ITEMS.items() for n, r in (
            ('item_catalog.json', {'id': 'item-' + c, 'item': c, 'name': item, 'folder': 'Materials - Monster Parts' if c[:4] == '0707' else 'Materials - Gems', 'price': price, 'sell': P.sell_of(rate, price) if price else 0, 'source': WHY}),
            ('item_details.json', {'id': 'item-' + c, 'item': c, 'detail': '0' * 48, 'tail': bytes([99, 0, 0, 0, 0, 0, 0, 0x80 if bound else 0] + [0] * 12).hex(), 'equip': '0' * 32, 'pp_seconds': 0, 'grind_pp': '0' * 20, 'grind_atp': '0' * 20, 'source': WHY}),
            ('item_values.json', {'id': 'value-' + c, 'item': c, 'price': price, 'sell': P.sell_of(rate, price) if price else 0, 'source': ("bound to the account online: no shop takes it; " if bound else '') + WHY}))):
        d = T.load(name); at = next((i for i, r in enumerate(d['rows']) if r['id'] == row['id']), None)
        if at is None: d['rows'].append(row)
        else: d['rows'][at] = row
        done += T.save(name, d)
    print(done, 'rows changed')


def main():
    a = sys.argv[1:]; data = a[a.index('--data') + 1] if '--data' in a else P.DATA
    if a[:1] in (['install'], ['undo']): return run(data, a[0], '--dry' in a)
    if a[:1] == ['check']: b = problems(data); print('\n'.join(b) or 'all %d parts are in' % len(ITEMS)); return bool(b)
    if a[:1] == ['sheets']: return sheets()
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main())
