"""The exclusive grinder "???+10", 0F012800 (added 2026-12-30; request: '1 grinder +10 that can be used as a grinder for any grinder counter for any weapon C-S ... We will refer to it in the code as exclusive grinder and ???+10'). Dev tool, never shipped.

usage: python -I -X utf8 tools/exclusive_grinder.py install [--data <DATA folder>] [--dry]    the game files (FILES), then run tools/item_tables.py go
       python -I -X utf8 tools/exclusive_grinder.py check   [--data <DATA folder>]            reads the files back; exit 1 on a problem
       python -I -X utf8 tools/exclusive_grinder.py undo    [--data <DATA folder>] [--dry]    takes out what install put in, then tools/item_tables.py go
       python -I -X utf8 tools/exclusive_grinder.py sheets                                    its rows in this checkout's sheets (then tools/gen.py)

Where it comes from. PSP Infinity has no grinder: its smith strengthens a weapon up to ten times for Meseta (its WindowText_J), and only the texts of the old grinder bases are left in it. The beta has AOTI's forty grinders,
C/B/A/S from +1 to +10 (0F010000 to 0F012700, itemRefineParam: how many in a stack, rank in the low three bits, strength above). A grinder serves its own rank and all below (823595E0; SEGA's text for the S ones says "for S, A, B, or
C-grade weapons"), and S is the highest a weapon has. So this one is a forty-first: rank S, a strength of its own (10), which sheets/grind_rates.json gives its chances: the first grind never fails, high up to +10.
What is written, all found as it is and changed in place, so what other tools put in stays:
 - ga_ItemParam.nbl itemCommonInfo: type 0F's group reaches number 40; itemRefineParam: a forty-first row; itemExplaneIndex: the goggles' two explanations stand at the end of the list now, so that the place behind the grinders' forty is this one's
 - ga_Text_AE/F/G.nbl ItemGeneralText group 34 line 40: its name, the same in all three
 - xf_ItemExplaneTex_AE/F/G.afs: its explanation, and the goggles' two copied to the end (two of the 58 entries that were left on 2026-12-27; item_explain.py ROOM)
No price row: it can't be bought, and a shop gives nothing for it. The byte +13 of the item (80: SEGA's own "This item cannot be sold.", 823DF1F0) comes from sheets/item_details.json with the bag."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import item_explain as X, pack_check, pc_items as P, room_ticket as T      # noqa: E401, E402

CODE, NUMBER, NAME = '0f012800', 40, '???+10'
STACK, RANK, STRENGTH, RARITY = 99, 4, 10, 0x0A      # RARITY as Grinder S+10's
GROUP, GOGGLES = 34, 35                              # ItemGeneralText's groups
LANGS = ('AE', 'F', 'G')
TEXT = {'AE': "A grinder from Emun\nOhka's mine. For any\nS, A, B, or C-grade\nweapon.\nIt can't be sold.",
        'F': "Broyeur de la mine\nd'Emun Ohka, pour\ntoute arme cat.\nS/A/B/C.\nNe se vend pas.",
        'G': 'Verstärker aus der\nMine von Emun Ohka,\nfür Waffenklassen\nS, A, B und C.\nUnverkäuflich.'}
TEXTS, EXPLAINS = {l: P.lang_text(l) for l in LANGS}, {l: P.EXPLAIN.replace('_AE.', '_%s.' % l) for l in LANGS}
FILES = (P.PARAM,) + tuple(TEXTS.values()) + tuple(EXPLAINS.values())
SHEET_WHY = "the exclusive grinder, ???+10 (request 2026-12-30: '1 grinder +10 that can be used as a grinder for any grinder counter for any weapon C-S'); tools/exclusive_grinder.py"


class Game:
    def __init__(self, data):
        self.data = data; self.raw = {n: open(os.path.join(data, n), 'rb').read() for n in FILES}
        self.param = P.read_nbl(os.path.join(data, P.PARAM)); self.common = P.Common(P.by_name(self.param, 'itemCommonInfo')); self.refine = P.by_name(self.param, 'itemRefineParam')
        self.index = X.Index(P.by_name(self.param, 'itemExplaneIndex')); self.list = P.EXPLAIN_LISTS.index('ItemGeneralText_AE.bin')
        self.texts = {l: P.read_nbl(os.path.join(data, n)) for l, n in TEXTS.items()}; self.parts = {}
        for l, n in EXPLAINS.items(): d, names = X.afs_parts(self.raw[n]); self.parts[l] = (list(d), names)

    def general(self, l): return P.by_name(self.texts[l], P.lang_file('ItemGeneralText_AE.bin', l)[:-4])
    def groups(self, l): return P.text_groups(bytes(self.general(l).d))
    def names(self, l): return self.groups(l)[GROUP]
    def set_names(self, l, names): f = self.general(l); g = P.text_groups(bytes(f.d)); g[GROUP] = names; f.d = bytearray(P.text_write(bytes(f.d), g))
    def rows(self): f = self.refine; r = f.root(); n, t = f.u32(r), f.u32(r + 4); return [bytes(f.d[t + 2 * i:t + 2 * i + 2]) for i in range(n)]
    def first(self, g): return self.index.first(self.list, g)
    def words(self, l, e): d = self.parts[l][0]; return X.entry_text(d[e]) if e < len(d) else None
    def there(self): return len(self.rows()) > NUMBER

    def out(self):
        new = dict(self.raw); was = Game(self.data)
        for n, now, then in [(P.PARAM, self.param, was.param)] + [(TEXTS[l], self.texts[l], was.texts[l]) for l in LANGS]:
            b = P.pack_nbl(now)
            if b != P.pack_nbl(then): new[n] = b
        for l in LANGS:
            if self.parts[l][0] != was.parts[l][0]: new[EXPLAINS[l]] = X.afs_build(*self.parts[l], l)
        return new


def rest(g):
    """Everything these files say about anything else: what must come out as it was."""
    c = g.common; items, words = {}, {}
    for t, v, e in c.all_entries():
        bp, cnt, ng, starts, counts, _, _ = c.groups(e)
        for k in range(ng):
            for i in range(counts[k]):
                at = bp + starts[k] + i
                if (t, k, i) != (0xF, 0, NUMBER): items[t, v, k, i] = (c.f.d[at] if at < len(c.f.d) else None, starts[k] + i < cnt)
    names = {(l, f.name): [[s for i, s in enumerate(ls) if (gr, i) != (GROUP, NUMBER)] if f is g.general(l) else ls for gr, ls in enumerate(P.text_groups(bytes(f.d)))] for l in LANGS for f in g.texts[l]}
    for l in LANGS:
        d = g.parts[l][0]; files = {f.name[:-4]: P.text_groups(bytes(f.d)) for f in g.texts[l]}
        for k in range(8):
            gr = files.get(P.lang_file(P.EXPLAIN_LISTS[k], l)[:-4]) or files.get(P.EXPLAIN_LISTS[k][:-4]) or []
            for n in range(g.index.n[k]):
                f = g.index.first(k, n); own = min([x for x in g.index.firsts() if x > f] + [len(d)]) - f      # a list with more names than explanations reads on into the next one's (the boards' does): not its own
                words[l, k, n] = [d[f + i] for i in range(min(own, len(gr[n]) if n < len(gr) else 0)) if (k, n, i) != (g.list, GROUP, NUMBER)]
    others = {f.name: bytes(f.d) for f in g.param if not f.name.startswith(('itemCommonInfo', 'itemRefineParam', 'itemExplaneIndex'))}
    return items, words, names, others, g.rows()[:NUMBER]


def put_in(g):
    if len(g.rows()) != NUMBER: raise SystemExit('%d rows of grinders, not the 40 of AOTI: another tool wrote there; nothing changed' % len(g.rows()))
    a, b = g.first(GROUP), g.first(GOGGLES); n = len(g.parts['AE'][0])
    if b != a + NUMBER or any(len(g.parts[l][0]) != n for l in LANGS): raise SystemExit("the explanations of the goggles are not right behind the grinders' (%d, %d); nothing changed" % (a, b))
    many = len(g.groups('AE')[GOGGLES])
    if n + many > X.CAP: raise SystemExit('no room for %d explanations: %d of %d' % (many, n, X.CAP))
    for l in LANGS: d = g.parts[l][0]; d.extend(d[b:b + many]); d[b] = X.entry_bytes(TEXT[l])
    g.index.set_first(g.list, GOGGLES, n)
    f = g.refine; r = f.root(); t = f.u32(r + 4)
    if t + 2 * NUMBER != r: raise SystemExit('itemRefineParam is built another way; nothing changed')
    f.insert(r, struct.pack('>BB', STACK, STRENGTH << 3 | RANK) + b'\0\0'); f.set32(f.root(), NUMBER + 1)
    g.common.extend(CODE, {NUMBER: RARITY})
    for l in LANGS:
        names = g.names(l)
        if len(names) != NUMBER: raise SystemExit('%s: %d names of grinders; nothing changed' % (TEXTS[l], len(names)))
        g.set_names(l, names + [NAME])


def take_out(g):
    a, b, n = g.first(GROUP), g.first(GOGGLES), len(g.parts['AE'][0]); many = len(g.groups('AE')[GOGGLES])
    for l in LANGS: d = g.parts[l][0]; d[a + NUMBER:a + NUMBER + many] = d[b:b + many]
    if b + many == n:
        for l in LANGS: del g.parts[l][0][b:]
    g.index.set_first(g.list, GOGGLES, a + NUMBER)
    f = g.refine; r = f.root(); f.set32(r, NUMBER); T.cut(f, f.u32(r + 4) + 2 * NUMBER, 4)
    c = g.common; e = c.entry(CODE); bp, cnt, ng, starts, counts, gs, gc = c.groups(e)
    c.f.d[gc] = NUMBER; c.f.set16(e + 4, NUMBER); T.cut(c.f, bp + starts[0] + NUMBER, 4)
    for l in LANGS: g.set_names(l, g.names(l)[:NUMBER])


def problems(data):
    g, bad = Game(data), []
    if not g.there(): return ['the exclusive grinder is not in the game files']
    if g.rows()[NUMBER] != bytes((STACK, STRENGTH << 3 | RANK)): bad.append('itemRefineParam row 40 is ' + g.rows()[NUMBER].hex())
    if g.common.get(CODE) != RARITY: bad.append('itemCommonInfo says %s of %s' % (g.common.get(CODE), CODE))
    for l in LANGS:
        if g.names(l)[NUMBER:] != [NAME]: bad.append('%s names it %r' % (TEXTS[l], g.names(l)[NUMBER:]))
        if g.words(l, g.first(GROUP) + NUMBER) != TEXT[l]: bad.append('%s: its explanation is %r' % (EXPLAINS[l], g.words(l, g.first(GROUP) + NUMBER)))
    if 'goggles' not in (g.words('AE', g.first(GOGGLES)) or ''): bad.append('the goggles lost their explanation')
    return bad


def run(data, what, dry):
    P.DATA = data
    if not dry and T.real(data) and P.game_running(): raise SystemExit('close the game first (it reads these files when it starts)')
    with T.Lock(T.real(data) and not dry):
        g = Game(data); before = rest(g)
        if g.there() == (what == 'install'): print('nothing to do'); return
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
    detail = bytearray(0x14); detail[0:2] = struct.pack('<H', STACK); detail[6], detail[7], detail[8] = RANK, 0x80, STRENGTH      # 80: SEGA's own "This item cannot be sold."
    done = 0
    for name, row in (('item_catalog.json', {'id': 'item-' + CODE, 'item': CODE, 'name': NAME, 'folder': 'Consumables - Grinders', 'price': 0, 'sell': 0, 'source': SHEET_WHY}),
                      ('item_details.json', {'id': 'item-' + CODE, 'item': CODE, 'detail': '0' * 48, 'tail': bytes(detail).hex(), 'equip': '0' * 32, 'pp_seconds': 0, 'grind_pp': '0' * 20, 'grind_atp': '0' * 20, 'source': SHEET_WHY}),
                      ('item_values.json', {'id': 'value-' + CODE, 'item': CODE, 'price': 0, 'sell': 0, 'source': 'no price: it is only earned; ' + SHEET_WHY}),
                      ('grind_rates.json', {'id': 'exclusive-grinder', 'plus': 10, 'strength': STRENGTH, 'first_percent': 100, 'high_percent': 90, 'high_below': 10, 'low_percent': 15, 'none_from': 10,
                                            'source': "ours, by the user's pattern for +1 to +5 from its own number (2026-11-14's +3 rule): never fails from +0, high below +10, where a weapon ends. " + SHEET_WHY})):
        d = T.load(name); at = next((i for i, r in enumerate(d['rows']) if r['id'] == row['id']), None)
        if at is None: d['rows'].append(row)
        else: d['rows'][at] = row
        done += T.save(name, d)
    print(done, 'sheets changed')


def main():
    a = sys.argv[1:]; data = a[a.index('--data') + 1] if '--data' in a else P.DATA
    if a[:1] in (['install'], ['undo']): return run(data, a[0], '--dry' in a)
    if a[:1] == ['check']: b = problems(data); print('\n'.join(b) or '%s %s is in, rank S, strength %d' % (CODE, NAME, STRENGTH)); return bool(b)
    if a[:1] == ['sheets']: return sheets()
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main())
