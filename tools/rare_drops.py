"""What a rare mission drops when it comes by luck (added 2026-12-29, the user: "Yes, Infinity drops"): writes sheets/rare_drops.json's rows from Phantasy Star Portable 2 Infinity's own drop files. Dev tool, never shipped.

usage: python -X utf8 tools/rare_drops.py <infdrop.pkl> <quests.json> <ga_TextDic folder> [--dev <game folder's dev>]
  <infdrop.pkl>  su_ItemAreaDrop.pac's 710 packages as {number: {file: (bytes, place, pointers)}} (read off the disc by E:/psu-work/vehicles/work/infdrop.py)
  <quests.json>  the disc's missions (E:/psu-work/pspi/quests.py)
  <ga_TextDic folder>  Weapon.bin and Other.bin: the disc's names (English). Its weapons have our numbers, its shields and units mostly not: every thing is found by its name

How the disc drops (its program 08ABD2D0 to 08ABDE0C). A place has 5 packages by the creatures' level (1 to 99, 100 to 199, 200 up) times 4; in each: a.unr the place's things, e.unr the creatures', o.unr the boxes'.
  A creature first throws for its treasures: by the level's step (9, 29, 49, 74, 99, 124 ...) one or two of its five, the rarer first, each by its own chance of 50,000. Then, one after another until one hits: its row of
  three things, the place's list, Meseta. An urgent mission's "Drop Rate: +300%" multiplies the treasures only (08ABC86C).
  (The place's list is disks, taken since 2026-12-30.)
  A box has a list by its number and by the level's step of 25, three things thrown for one after another.
What a box of gear holds beside gear (medicine, disks) stands in it with the disc's own chance and takes nothing from the gear's.
Plant Recovery itself is not on the disc: its maps are Portable 1's. Its two creatures are: their own rows are used. For its boxes the sheet's settings say which of the disc's are taken: those of the 14 missions that have
Pannons or a SEED-Vance. An item our server doesn't have is left out (Infinity has many of its own)."""
import collections, json, os, pickle, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SHEET = os.path.join(HERE, '..', 'sheets', 'rare_drops.json')
a = sys.argv; DEV = a[a.index('--dev') + 1] if '--dev' in a else 'E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev'
PACK = pickle.load(open(a[1], 'rb')); S = json.load(open(SHEET, encoding='utf-8')); SET = S['settings']; BONUS = json.load(open(os.path.join(HERE, '..', 'sheets', 'infinity_drops.json'), encoding='utf-8'))
u16 = lambda d, o, n: struct.unpack_from('<%dH' % n, d, o); NONE = '00000000'; MESETA = '12000000'
PLACE = 0      # sn 0000 to 1999: a ship and a Linear Line; the places' creature and box files are alike anyway (checked below)
STEPS = [9, 29, 49, 74, 99, 124, 149, 174, 199, 224]; TREASURES = [(0, 0), (1, 0), (2, 1), (3, 2), (4, 3), (1, 0), (2, 1), (3, 2), (4, 3), (2, 0), (4, 2)]      # 08E3CFE8, 08E3CFD0: the first and the last of the five it throws for
NAMES = {}
for f in ('All Items.json', 'Imported Items.json'):
    for x in json.load(open(os.path.join(DEV, f), encoding='utf-8-sig')): NAMES.setdefault(x['item'].lower(), x['name'])


def names_of(f):
    """[[names] of each group]: u16 groups, groups + 1 x u16 first line, lines + 1 x u16 first letter, the letters' places in the list of letters, that list"""
    d = open(os.path.join(a[3], f), 'rb').read(); u = lambda o: struct.unpack_from('<H', d, o)[0]; n = u(0); g = [u(2 + 2 * i) for i in range(n + 1)]; at = 4 + 2 * n; o = [u(at + 2 * i) for i in range(g[-1] + 1)]; p = at + 2 * (g[-1] + 1)
    e = p + o[-1]; e += e & 1; L = d[e:].decode('utf-16le'); t = [''.join(L[c] for c in d[p + o[i]:p + o[i + 1]]) for i in range(len(o) - 1)]; return [t[g[i]:g[i + 1]] for i in range(n)]


WEAPON, OTHER = names_of('Weapon.bin'), names_of('Other.bin'); MAKER = (0, 28, 55, 82)      # each maker's first group of weapons; Tenora's and Yohmei's have no shield (type 1C)
SHIELDS, UNITS = 46, 50      # the first group of the four makers' line shields, and of the four kinds of units
OLD = {m['old'] for m in json.load(open(os.path.join(HERE, '..', 'sheets', 'mag_types.json'), encoding='utf-8'))['mags']}      # numbers our R- and T-Mags had once: other weapons' on the disc
plain = lambda n: ''.join(c for c in n.lower().replace('weave', 'line') if c.isalnum())
BY = {(c[:2], plain(n)): c for c, n in reversed(list(NAMES.items())) if c not in OLD}
TYPOS = {'01010d03', '01020903', '01030500', '01060203', '010e0600', '01120303', '01130003', '01080303', '01080103', '01080003', '01080203', '01180001'}      # the same thing, written a little differently


DISKS = {4: 0, 5: 13, 6: 23}      # the first group of the skills, bullets and technics
SAME = {('03', 'Shiftaride'): 'Agtaride', ('03', 'Debanride'): 'Defbaride', ('04', 'Ikku Hikku'): 'Ikk Hikk', ('04', 'Chueiji Tosshin'): 'Chuei Jitotsushin', ('06', 'Anti'): 'Reverser', ('02', 'Rabol Dunga'): 'Rabol Danga',
        ('08', 'Giga / Guard'): 'Giga / Guard S', ('08', 'Giga / Legs'): 'Giga / Legs S', ('08', 'Solid / Power'): 'Solid / Power S', ('08', 'Solid / Hit'): 'Solid / Hit S'}      # one thing under two names (2026-12-30)
named = lambda kind, name: None if name in ('', '0') else BY.get((kind, plain(SAME.get((kind, name), name))))


def ours(c):
    """The disc's number as ours, or None: a thing we don't have"""
    k, t, n, m = bytes.fromhex(c)
    if k == 1:
        g = WEAPON[MAKER[m] + t - 1] if m < 4 and MAKER[m] + t - 1 < len(WEAPON) else []; name = g[n] if n < len(g) else ''
        return c if c not in OLD and (c in TYPOS or c in NAMES and plain(NAMES[c]) == plain(name)) else BY.get(('01', plain(name))) if name not in ('', '0') else None
    if k in (2, 8):
        g = OTHER[SHIELDS + m if k == 2 else UNITS + t - 1] if (m < 4 if k == 2 else 1 <= t <= 4) else []; name = g[n] if n < len(g) else ''
        return named(c[:2], name)
    if k == 3 and t == 1: return named('03', OTHER[30][n]) if n < len(OTHER[30]) else None      # medicine
    if k in DISKS: g = OTHER[DISKS[k] + t - 1] if DISKS[k] + t - 1 < len(OTHER) else []; return named('%02x' % k, g[n]) if n < len(g) else None      # disks, by their name: some technics have another number (added 2026-12-30)
    return None      # kind 0B: the disc's own badges and stones; 0304: the disc's list has no name for them


ENEMY = {'pannon': 4, 'bel-pannon': 5, 'seed-vance': 48, 'seed-vitace': 49}      # the disc's list of names (08EB9C04)
HIGHER = {'pannon': 'bel-pannon', 'seed-vance': 'seed-vitace'}      # one row of the disc's level table each: who plays it from level 50 on
code = lambda d, o: '00000000' if d[o:o + 4] == bytes(4) else ours(d[o:o + 4].hex()) or 'gone' + d[o:o + 4].hex()
pack = lambda level: (PLACE * 5 + (0 if level < 100 else 1 if level < 200 else 2)) * 4
step = lambda level: next((i for i, s in enumerate(STEPS) if level <= s), len(STEPS))


def table(level, f):
    d, at, _ = PACK[pack(level)][f]; root = struct.unpack_from('<I', d, 8)[0]; return d, root, lambda o: struct.unpack_from('<I', d, o)[0] - at


def creatures(level):
    d, r, p = table(level, 'e.unr'); nr, nk = u16(d, r, 2); rows, kinds = p(r + 4), p(r + 8); out = {}
    for i in range(nk):
        o = kinds + 0x2A * i; w = rows + 16 * d[o + 1]
        out.setdefault(d[o], dict(row=[code(d, w + 4 * j) for j in range(3)], cuts=u16(d, w + 12, 2), t=u16(d, o + 2, 3), chance=u16(d, o + 8, 5), meseta=u16(d, o + 0x12, 2), treasure=[code(d, o + 0x16 + 4 * j) for j in range(5)]))
    return out


def box(level, number):
    """{item: share of a broken box}"""
    d, r, p = table(level, 'o.unr'); o = p(r + 4) + 0x48 * number + 0x12 * (min(level, 249) // 25 % 4); left, got = 1.0, collections.Counter()
    for c, t in zip([code(d, o + 4 * j) for j in range(3)], u16(d, o + 12, 3)): got[c] += left * t / 50000; left *= 1 - t / 50000
    got.pop(NONE, None); return got


def treasures(e, level):
    """{item: chance a kill}, the rarer first"""
    hi, lo = TREASURES[step(level)]; left, got = 1.0, collections.Counter()
    for i in range(hi, lo - 1, -1): got[e['treasure'][i]] += left * e['chance'][i] / 50000; left *= 1 - e['chance'][i] / 50000
    return got


good = lambda c: c[:2] in BONUS['good'] or c[:2] == '01'


def bonus(got):
    """The urgent missions' bonus as sheets/infinity_drops.json has it: a roll's good things times 4, up to its cap; the rest makes room"""
    g, o = sum(v for c, v in got.items() if good(c)), sum(v for c, v in got.items() if not good(c))
    f = max(1.0, min(1 + SET['bonus_percent'] / 100, BONUS['cap'] / 100 / g)) if g else 1.0; h = min(1.0, (1 - g * f) / o) if o else 1.0
    return {c: v * (f if good(c) else h) for c, v in got.items()}


def creature(kind, level):
    """one kill: {item: chance}, and the Meseta's (chance, from, to)"""
    e = creatures(level)[ENEMY[kind]]; got = collections.Counter(bonus(treasures(e, level))); left = 1 - sum(got.values());      # the bonus is the treasures' alone, as on the disc (08ABC86C): its row and disks stay as they are
    t = [x / 50000 for x in e['t']]; lo = 0
    for c, cut in zip(e['row'], list(e['cuts']) + [50000]):
        if c != NONE: got[c] += left * t[0] * max(0, cut - lo) / 50000; lo = max(lo, cut)
    d, r, p = table(level, 'a.unr'); n = struct.unpack_from('<I', d, r)[0]; at = p(r + 4); b = min(level, 249) // 25; lo = 0; area = left * (1 - t[0]) * t[1]
    for i in range(n):
        cut = u16(d, at + 24 * i + 4, 10)[b] if i < n - 1 else 50000; got[code(d, at + 24 * i)] += area * max(0, cut - lo) / 50000; lo = max(lo, cut)
    f = lambda v: v + level * v // 5; money = left * (1 - t[0]) * (1 - t[1]) * t[2]
    got = {c: v for c, v in got.items() if c in NAMES}; return got, (min(money, 1 - sum(got.values())), f(e['meseta'][0]), f(max(e['meseta'][0], e['meseta'][1] - 1)))


def main():
    assert len({PACK[k * 20]['e.unr'][0] for k in range(34)}) == len({PACK[k * 20]['o.unr'][0] for k in range(34)}) == 1      # every place alike
    disc = json.load(open(a[2], encoding='utf-8')); foes, boxes = collections.Counter(), collections.Counter()

    def walk(o, e, b):
        if isinstance(o, dict):
            if isinstance(o.get('enemy'), str): e[o['enemy']] += 1
            if o.get('box_type') is not None: b[o['box_type']] += 1
            for v in o.values(): walk(v, e, b)
        elif isinstance(o, list):
            for v in o: walk(v, e, b)
    index = {x['name']: x['name_index'] for v in disc['enemy_rows'].values() for x in v if x['name']}; took = []
    for q in disc['quests']:
        if q['rank'] != 'C' or not q['name']: continue
        e, b = collections.Counter(), collections.Counter(); walk(q['blocks'], e, b)
        if e['Pannon'] or e['SEEDVance']: took.append(q['name'][:-2].strip()); foes.update(e.keys()); boxes.update(b.keys())
    rows, lost = [], collections.Counter()
    for rank, level in SET['disc_level'].items():
        def add(kind, who, got, money=None):
            for c, v in sorted(got.items(), key=lambda x: -x[1]):
                if round(v * 100, 4) > 0: rows.append(dict(id='%s-%s-%s-%s' % (rank.lower(), kind, who, c), rank=rank, kind=kind, **{'from': str(who)}, item=c, name=NAMES[c], percent=round(v * 100, 4), amount=1, amount_max=0))
            if money and money[0] > 0: rows.append(dict(id='%s-%s-%s-meseta' % (rank.lower(), kind, who), rank=rank, kind=kind, **{'from': str(who)}, item=MESETA, name='Meseta', percent=round(money[0] * 100, 4), amount=money[1], amount_max=money[2]))
        for who in ('pannon', 'seed-vance'): add('enemy', who, *creature(HIGHER[who] if level >= SET['higher_from'] else who, level))
        # the first kind of box: the treasures of those missions' creatures, each as rare beside the others as the disc has it
        pool, kinds = collections.Counter(), creatures(level)
        for f in foes:
            e = kinds.get(index.get(f, -1))
            if e:
                for c, v in treasures(e, level).items():
                    if c in NAMES and good(c): pool[c] += v
                    else: lost[c] += 1
        total = sum(pool.values()); add('box', 0, {c: v / total * SET['treasure_box_percent'][rank] / 100 for c, v in pool.items()})
        # the second: the gear boxes those missions have, one of them at random
        lists = [g for g in ({c: v for c, v in box(level, n).items() if c in NAMES} for n in sorted(boxes) if n not in SET['not_these_boxes']) if any(good(c) for c in g)]; mix = collections.Counter()
        for g in lists:
            for c, v in g.items(): mix[c] += v / len(lists)
        add('box', 1, bonus(mix))
    S['rows'] = rows; S['missions_taken'] = sorted(took)
    open(SHEET, 'w', encoding='utf-8', newline='\n').write(json.dumps({k: v for k, v in S.items() if k != 'rows'}, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    print(len(took), 'missions of the disc,', len(rows), 'rows; not on this server:', len(lost), 'things')


if __name__ == '__main__': main()
