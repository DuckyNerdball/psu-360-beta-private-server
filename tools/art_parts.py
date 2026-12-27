"""sheets/art_parts.json: the second and third part of a skill art, each with a power of its own (added 2026-12-26). Dev tool, never shipped.
usage: python -X utf8 tools/art_parts.py <DATA folder of the game> <folder of saved re-psupedia pages>
A skill gains a part at level 11 and at 21. A hit names the part in its weapon word's top three bits (the player's game: 821E2738, 823ABA90: 1, 2, 3; 0 is a plain blow), and Sega's server takes that part's attack (823E01B0, 823DFBC0): the row of
itemSkillParam_<family> (0x24 bytes a tier) has part 1 at +12 and its growth at +16, parts 2 and 3 at +1C and +1E, growth +20 and +21. Accuracy, targets and what it does to the one struck are the row's, for all parts alike.
parts: [a tier of 10 levels][part 2, part 3]: attack, growth, and wiki, [lowest, highest] over the tier, where re-psupedia's Xbox 360 table has it: the source the creator chose for part 1 (tools/wiki_arts.py, photon_arts.json). null: no such part. from: wiki, its own page or the table part 1 is from; Skills page, the wiki's second table, moved by what the two differ where both have a number; Sega's
proportion, where neither has one. An art without wiki numbers has Sega's rows in every part. strong: weapons whose row +5 is not 10: their
arts hit that many tenths as hard (823A7FF0)."""
import collections, html, json, os, re, struct, sys
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_items as P      # noqa: E402

TIERS = 3


class Tables(HTMLParser):
    """Every table as rows of cells, a cell over n columns n times; and the headings before each."""
    def __init__(self): super().__init__(); self.tables, self.row, self.cell, self.span, self.head, self.text = [], None, None, 1, None, ''
    def handle_starttag(self, tag, attrs):
        if tag == 'table': self.tables.append((self.head, []))
        elif tag == 'tr' and self.tables: self.row = []
        elif tag in ('td', 'th') and self.row is not None: self.cell, self.span = '', int(dict(attrs).get('colspan', '1') or 1)
        elif re.fullmatch('h[1-6]', tag): self.text = ''; self.head = None
    def handle_data(self, d):
        if self.cell is not None: self.cell += d
        elif self.head is None: self.text += d
    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None: self.row.append((html.unescape(self.cell).strip(), self.span)); self.cell = None
        elif tag == 'tr' and self.row is not None and self.tables: self.tables[-1][1].append(self.row); self.row = None
        elif re.fullmatch('h[1-6]', tag): self.head = self.text.strip()


def bands(rows):
    """{part: [(low, high) for LV1-10 to LV41-50; low None: the page has "?-220%"; None: nothing known]} of a table with Att. lines"""
    out, width, att = {}, None, False
    for r in rows:
        if any(re.match(r'LV ?1 ?-', c[0]) for c in r): width = next(c[1] for c in r if re.match(r'LV ?1 ?-', c[0]))
    for r in rows if width else []:
        cells = [c for c in r if c[0]]; first = cells[0][0] if cells else ''
        if re.match(r'Att', first): att = True
        elif re.match(r'(Acc|PP|Tar|Hit)', first): att = False
        at = next((k for k, c in enumerate(cells[:2]) if re.fullmatch(r'(?:Pt\.|Att\.) ?[123]', c[0])), None)
        if not att or at is None: continue
        line = []
        for t, span in cells[at + 1:]:
            m = re.fullmatch(r'(\d+|\?+)%?(?:\s*-\s*(\d+|\?+)%?)?', t.replace('\xa0', ' ')); lo, hi = (m[1], m[2] or m[1]) if m else ('?', '?')
            line += [None if not hi.isdigit() else (int(lo) if lo.isdigit() else None, int(hi))] * max(1, round(span / width))
        out[int(cells[at][0][-1])] = line
    return out


def settle(own, other, part, first, sega):
    """[(low, high, from)] for the three tiers of a part. own: the table part 1 was read from; other: the wiki's second table (the Skills page), an older state of the same numbers. first: part 1's bands; sega: [(part 1, this part) as (attack, growth)]."""
    a, b, out = own.get(part) or [], other.get(part) or [], [None] * TIERS; get = lambda x, k: x[k] if k < len(x) else None
    for k in range(TIERS):
        x, y = get(a, k), get(b, k); full = lambda v: v and v[0] is not None
        if full(x): out[k] = (*x, 'wiki')
        elif x:      # only the high end: the low one as far off as in the other table, else as in the next tier
            near = y if full(y) else next((v for v in a[k + 1:] if full(v)), None)
            if near: out[k] = (x[1] - (near[1] - near[0]), x[1], 'wiki, its low end by the ' + ('Skills page' if near is y else 'next tier'))
        elif full(y):      # nothing in its own table: the other one's, moved by what they differ in the nearest tier both know
            both = [t for t in range(5) if get(a, t) and get(b, t)]; near = min(both, key=lambda t: abs(t - k)) if both else None
            by = a[near][1] - b[near][1] if both else first[k][1] - (get(other.get(1) or [], k) or first[k])[1]
            out[k] = (y[0] + by, y[1] + by, 'Skills page' + (' %+d' % by if by else ''))
    ends = lambda row: (row[0], row[0] + 9 * row[1])
    for k in range(TIERS):
        if out[k] or not sega[k][1] or sega[k][1][0] <= 0: continue
        near = next((t for t in sorted(range(TIERS), key=lambda t: abs(t - k)) if out[t] and out[t][2] != "Sega's proportion"), None)      # the same part in another tier, else part 1 of this tier: Sega's proportion between the two
        base, was = (out[near][:2], ends(sega[near][1])) if near is not None else (first[k], ends(sega[k][0]))
        out[k] = (*(round(v * n / w) for v, n, w in zip(base, ends(sega[k][1]), was)), "Sega's proportion")
    return out


def main(data, pages):
    arts = [r for r in json.load(open(os.path.join(P.SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows'] if r['category'] == 'skill']; files = {int(f.name[15:17]): f for f in P.read_nbl(os.path.join(data, P.PARAM)) if f.name.startswith('itemSkillParam_')}
    def parse(p): t = Tables(); t.feed(open(p, encoding='utf-8', errors='replace').read()); return t.tables
    whole, rows, odd = parse(os.path.join(pages, 'Skills.html')), [], []
    for a in arts:
        f, k = files[a['family']], a['kind']; d, r = bytes(f.d), f.root(); at = f.u32(r + 8 + 4 * k); assert at, a['name']; own = [x.get('wiki_attack') for x in a['tiers']]
        page = os.path.join(pages, a['name'].replace(' ', '_') + '.html'); tables = [bands(t) for _, t in parse(page)] if os.path.exists(page) else []
        skills = next((x for x in (bands(t) for h, t in whole if h and h.replace('[edit] ', '') == a['name']) if x.get(1)), {})
        same = lambda b: b.get(1) and [list(x) if x and x[0] is not None else None for x in b[1][:TIERS]] == own
        if any(own):
            mine = next((b for b in tables + [skills] if same(b)), None)
            if mine is None: odd.append((a['name'], 'no table agrees with part 1', own)); mine = {}
        parts, raw = [], []
        for i in range(TIERS):
            row = d[at + 0x24 * i:][:0x24]; first = struct.unpack_from('>h', row, 0x12)[0], row[0x16]; assert first == (a['tiers'][i]['attack'], a['tiers'][i]['attack_growth']), (a['name'], i, first)
            raw.append((first, [(struct.unpack_from('>h', row, 0x1C + 2 * q)[0], row[0x20 + q]) for q in (0, 1)]))
        got = {p: settle(mine, {} if mine is skills else skills, p, own, [(f1, l[p - 2]) for f1, l in raw]) for p in (2, 3)} if any(own) else {}
        for i in range(TIERS):
            line = []
            for p in (2, 3):
                v, g = raw[i][1][p - 2]; w = got[p][i] if got else None
                line.append({'attack': v, 'growth': g, **({'wiki': [w[0], w[1]], 'from': w[2]} if w else {})} if v > 0 else None)
                if w and v <= 0: odd.append((a['name'], 'tier', i + 1, 'part', p, 'only in the wiki', w))
            parts.append(line)
        if any(x for t in parts for x in t): rows.append({'code': a['code'], 'name': a['name'], 'parts': parts})
    names, strong = {r['item']: r['name'] for r in json.load(open(os.path.join(P.SHEETS, 'item_catalog.json'), encoding='utf-8'))['rows']}, []
    for f in P.read_nbl(os.path.join(data, P.PARAM)):
        if not f.name.startswith('itemWeaponParam_'): continue
        r, d = f.root(), bytes(f.d)
        for v in range(4):
            t = f.u32(r + 8 + v * 4)
            for n in range(0xE if t else 0):
                i = struct.unpack_from('b', d, r + 0x18 + n + v * 0xE)[0]
                if i >= 0 and d[t + i * 0x40 + 5] != 10: c = '01%02x%02x%02x' % (int(f.name[16:18]), n, v); strong.append({'code': c, 'name': names.get(c, ''), 'tenths': d[t + i * 0x40 + 5]})
    head = {'sheet': 'art_parts', 'about': ' '.join(__doc__.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(__doc__.split('pages>\n')[1].split()) + ' Played by BagFile.StatsOf; damage_rules art_parts_count.', 'columns': ['code', 'name', 'parts']}
    with open(os.path.join(P.SHEETS, 'art_parts.json'), 'w', encoding='utf-8', newline='\n') as o:
        o.write(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in rows) + '\n ],\n "strong": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in strong) + '\n ]\n}\n')
    print(len(arts), 'skills,', len(rows), 'with more parts;', dict(collections.Counter((x.get('from') or "Sega's row, as part 1").split(' +')[0].split(' -')[0] for r in rows for t in r['parts'] for x in t if x))); [print('  odd', x) for x in odd]


if __name__ == '__main__': main(*sys.argv[1:3])
