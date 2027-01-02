"""AOTI's other missing weapons (added 2026-12-29: 'Should I bring over all of AOTI's missing weapons after the whips?' - 'Yes, all of them'). Dev tool, never shipped. Whips and slicers: tools/aoti_unused.py.
Used by tools/unused_weapons.py, which puts them into the game like every weapon Sega left unused (batches from 10 on).

usage: python -X utf8 tools/aoti_missing.py add <batch>       that batch's rows and drops in sheets/unused_weapons.json (then change what you like by hand; a row that is there stays)
       python -X utf8 tools/aoti_missing.py again <batch>     the same after a change here: its rows and drops made anew
       python -X utf8 tools/aoti_missing.py past on | off     lets batch 16 in, whose numbers lie past 0D, or keeps it out (as it is)
       python -X utf8 tools/aoti_missing.py numbers <batch>   the numbers beside AOTI's, the online ones and the rule
       python -X utf8 tools/aoti_missing.py models <code> ... or all     lays AOTI's models out as the beta's and reads them back; writes nothing

Where each thing comes from (E:/psu-work/aotimissing/CATALOGUE.md; the same data in catalogue.json, which this reads):
 - code, name, stars, rank: Phantasy Star Portable's item table and English text. Portable numbers the weapons as AOTI's own item table does (Pit is 011a0000 in both, though its model file is IW_26_1_07: the
   file's number only counts files), and its archive names the models as AOTI 360's does (wp_xxx_sg_nw_02_19_r), so code, name and model belong together. No name here is made up;
 - model: the AOTI 360 add-on's xf_ItemWeaponAll.afs, laid out as the beta's. A motion AOTI calls <model>_00.ynm is the one the beta plays by itself as <model>.ynm;
 - numbers: AOTI's own row where it has one: AOTI 360's table, or its later PC table ga_tbl, whose 258 rows of AOTI 360's weapons are the same, number by number. Where Sega left filler there, the rule of
   tools/unused_numbers.py on the online numbers; where there are none, a line weapon gets what its line gives, and a one-off as much more or less than its line as in Portable. The time to refill PP: the rule's;
 - stars: AOTI's board list (the disc has the text of a board for every weapon of its own, in the order of type, maker and number, with stars and materials: boards.json) before the online ones (Kubara's one-offs) and Portable's; 12 are the most;
 - element, status: AOTI's row; a one-off AOTI has no row of: Portable's, a status only when the beta knows it;
 - where from: C and B in shops. A: the board at its maker's counters, a Kubara copy's at Kubara's. S: the board and, more seldom, the weapon from creatures. One-offs without a board: the weapon from creatures;
 - description: AOTI's in three languages where the disc has it, else Portable 2's (English) and ours in French and German (TEXTS below)."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

CATALOGUE = 'E:/psu-work/aotimissing/catalogue.json'
BOARDS = 'E:/psu-work/aotimissing/boards.json'      # AOTI's boards and whose they are (aotimissing/boards.py)
AFS = 'E:/psu-work/items/aoti/xf_ItemWeaponAll.afs'
MODELS = 'E:/psu-work/items/mags/models.py'      # what laid AOTI's mag models out; only what it defines is used
F = ('pp', 'atp', 'ata', 'need')
BATCHES = {
    # C and B in colours 01 to 06: the lines a new player can buy (the first of each stands in the game already); Ulrod is the beta's own, with name, text and model, and closes Yohmei's line of rods
    10: ('010f0101', '010f0201', '010f0301', '010f0401', '010f0501', '01100100', '01100200', '01100300', '01100400', '01100500', '01180100', '01180101', '01180200', '01180300', '01180400', '01180500'),
    # the same colours of the mags: GRM's and Yohmei's T-Mags, GRM's and TENORA WORKS' R-Mags
    11: ('011a0100', '011a0200', '011a0300', '011a0400', '011a0500', '011a0001', '011a0101', '011a0201', '011a0301', '011a0401', '011a0501',
         '011b0100', '011b0200', '011b0300', '011b0400', '011b0500', '011b0002', '011b0102', '011b0202', '011b0302', '011b0402', '011b0502'),
    12: 'blades', 13: 'guns', 14: 'mags', 15: 'taken', 16: 'more'}
AGAIN = [4]      # with batch 16: Ryo-Dagac stands on model place 0E, which is Cross Scar's number (01070e03)
HELD = {16}      # install false: in no other sheet, no server list, no patch row, until numbers past 0D are let in (`past on`)
# How an R-Mag fires: wait, gap (30 = a second), shots, the bullet's weapon type. AOTI has rows for some: Duke 60 10 1 20, Yactdike 90 10 3 20, Sonichi and the consoles 150 10 1 18. The others as in Portable, whose waits
# are half AOTI's in every row both have but one: GRM's one shot at C, two at B, three at A; TENORA WORKS' three, four and five, with a shotgun's bullet.
FIRE = {'line': {(0, 0): [60, 10, 1, 20], (0, 1): [60, 10, 2, 20], (0, 2): [90, 10, 3, 20], (2, 0): [80, 10, 3, 15], (2, 1): [70, 10, 4, 15], (2, 2): [60, 10, 5, 15]},
        **{c: [150, 10, 1, 18] for c in ('011b0703', '011b0803', '011b0903', '011b0a03', '011b0b03', '011b0c03', '011b0d03')},      # AOTI's own rows; Master System and Genesis have one that shows Sonichi's too
        **{c: [90, 10, 3, 15] for c in ('011b0003', '011b0103', '011b0203', '011b0303', '011b0403')}, '011b0503': [40, 10, 2, 15], '011b0e03': [20, 10, 3, 20]}      # Portable's, the wait doubled
# whose name or description names the creature
OF = {'Bil De Horn Axe': ['bil-de-vear'], 'Vanda Claw': ['vanda-orga'], 'Vanda Claws': ['vanda-orga'], 'Vapas Shooter': ['galvapas'], 'Laser Pannon': ['pannon'], 'Pannon Madog': ['pannon'], 'Koltova Madog': ['koltova'], 'Kakwane Madog': ['kakuwane'], 'Rappy Madog': ['rappy'],
      **{n: ['rogues-male', 'rogues-female'] for n in ('Pitoc', 'Pegic', 'Doric', 'Conic', 'Delpic', 'Koncuc', 'Dadajinjic', 'Rogadukuc', 'Graldikuc', 'Ebrozikuc', 'Fraudukuc', 'Elsralac', 'Shaguc', 'Shag Hoc')}}      # 'an imitation, popular with rogues'
MAGS = ['delnadian', 'magashi', 'seedmagashi']      # AOTI's Delnadian gives Shato and Sonichi; Magashi and his copy are of the same kind
# code: (French, German), where the disc has no words: after Portable 2's English
TEXTS = {
    '011a0001': ("Mag TECHNICS de Yohmei\npour débutants. Un\nlimiteur de puissance\nassure la sécurité. Idéal\npour découvrir les\nTECHNICS.", "TECHNIC-Mag von Yohmei\nfür Einsteiger. Ein Regler\nbegrenzt zur Sicherheit die\nLeistung. Ideal für alle,\ndenen TECHNICS neu sind."),
    '011a0101': ("Mag TECHNICS de Yohmei\npour débutants. Modèle\nde puissance standard,\nadapté à ceux qui veulent\ndépasser les bases.", "TECHNIC-Mag von Yohmei\nfür Einsteiger. Ein Modell\nmit Standardleistung für\nalle, die über die\nGrundlagen hinaus wollen."),
    '011a0201': ("Mag TECHNICS de Yohmei\npour débutants. Qui\nsait maîtriser cette arme\nn'est plus un novice.", "TECHNIC-Mag von Yohmei\nfür Einsteiger. Wer diese\nWaffe beherrscht, ist kein\nNeuling mehr."),
    '011a0301': ("Mag TECHNICS de Yohmei\nde niveau intermédiaire.\nModèle standard et\nmaniable, le plus répandu\nde sa gamme.", "TECHNIC-Mag von Yohmei\nfür Fortgeschrittene.\nEinfach zu benutzendes\nStandardmodell und das\nmeistverbreitete der Reihe."),
    '011a0401': ("Mag TECHNICS de Yohmei\nde niveau intermédiaire.\nÉquilibré et très utilisé\nmalgré sa faible\nconsommation d'énergie.", "TECHNIC-Mag von Yohmei\nfür Fortgeschrittene.\nTrotz geringen Energie-\nverbrauchs ausgewogen und\nweit verbreitet."),
    '011a0501': ("Mag TECHNICS de Yohmei\nde niveau intermédiaire.\nReste stable même à\nhautes performances, dans\nun boîtier robuste.", "TECHNIC-Mag von Yohmei\nfür Fortgeschrittene.\nBleibt auch bei hoher\nLeistung stabil und steckt\nin einem robusten Gehäuse."),
    '011b0002': ("Machine de soutien à\ndistance de TENORA WORKS,\nappréciée pour sa forme\nunique. Puissance instable:\nprudence aux novices.", "Fernkampfunterstützung von\nTENORA WORKS, beliebt für\nihre einzigartige Form. Die\nLeistung ist instabil:\nNeulinge seien vorsichtig."),
    '011b0102': ("Machine de soutien à\ndistance de TENORA WORKS,\nappréciée pour sa forme\nunique. Plus puissante,\nelle reste instable.", "Fernkampfunterstützung von\nTENORA WORKS, beliebt für\nihre einzigartige Form.\nStärker, doch die Leistung\nbleibt instabil."),
    '011b0202': ("Machine de soutien à\ndistance de TENORA WORKS,\nappréciée pour sa forme\nunique. Puissante mais\ndifficile à contrôler.", "Fernkampfunterstützung von\nTENORA WORKS, beliebt für\nihre einzigartige Form.\nStark, aber schwer zu\nkontrollieren."),
    '011b0302': ("Machine de soutien à\ndistance de TENORA WORKS\nqui enfreint plusieurs\nnormes: instable et d'une\npuissance criminelle.", "Fernkampfunterstützung von\nTENORA WORKS, die gegen\nmehrere Vorschriften\nverstößt: instabil und\nsträflich stark."),
    '011b0402': ("Machine de soutien à\ndistance de TENORA WORKS,\nappréciée pour sa forme\nunique. Un réacteur\npuissant la renforce.", "Fernkampfunterstützung von\nTENORA WORKS, beliebt für\nihre einzigartige Form. Ein\nHochleistungsreaktor macht\nsie stärker."),
    '011b0502': ("Machine de soutien à\ndistance de TENORA WORKS,\nappréciée pour sa forme\nunique. La plus puissante\ndu genre, mais instable.", "Fernkampfunterstützung von\nTENORA WORKS, beliebt für\nihre einzigartige Form. Die\nstärkste ihrer Art, doch es\nfehlt ihr an Stabilität."),
}


TEXTS.update({c: tuple(t) for c, t in json.load(open(os.path.join(HERE, 'aoti_missing_words.json'), encoding='utf-8')).items()})
SLIP = {'01120701', '01120503', '011a0603'}      # the board texts of Shinhakanoh and Kouhakanoc say 7 stars, one too few beside every table; Pushan's says 9 and asks for the metal of 14
PART = {'01070a03': '07072200', '01070b03': '07072200', '010a0903': '07072200', '010a0a03': '07072200', '010a0b03': '07072200'}      # Serafi Feather, as their boards say
ICE = {'01010203': 'lightning', '01010303': 'light'}      # Ice Sword Pi and Mil: Lum's twins, as Lum stands in the game since batch 1 (10 stars, its line's numbers, 29 percent), each with Portable's element
STATUS = {1: 'burn', 2: 'poison', 3: 'infection', 4: 'shock', 5: 'silence', 6: 'freeze', 7: 'sleep', 8: 'stun', 9: 'confusion'}


# AOTI's 13 whose number means something else in an old save or bag (E:/psu-work/whips/items/codes13.md; the first eight approved 2026-12-30). A number, once given out, never changes its meaning.
NUMBER = {'01190200': '01190900', '01190300': '01190a00', '01190400': '01190b00', '01190500': '01190c00', '01190700': '01190d00', '01190c03': '01190c03', '01190d03': '01190d01', '01170603': '01170902'}
LATER = {'01170100': '01170e00', '01170700': '01170f00', '01170800': '01171000', '01170a00': '01171100', '01170b00': '01171200'}      # GRM's five machineguns: past 0D, as GRM has none free


def number_here(c, r):
    """Its item number here: Sega's, or that of NUMBER and LATER."""
    return NUMBER.get(c) or LATER.get(c) or c


def boards(): return {r['code']: dict(r, board=b) for b, r in json.load(open(BOARDS, encoding='utf-8')).items()}


def catalogue():
    B = boards(); out = {r['code']: r for r in json.load(open(CATALOGUE, encoding='utf-8'))['rows']}
    for c, r in out.items():
        r['portable_stars'] = r['stars']
        if c in B and c not in SLIP: r['stars'] = B[c]['board_stars']
        elif c in ICE: r['stars'] = 10
        elif c not in B and c[6:] == '03' and r['online'] and 0 < r['online']['stars'] < 16 and r['type_number'] < 26: r['stars'] = r['online']['stars']      # a one-off no AOTI list names: the finished game's stars (Portable gave many of them others)
    return out


def codes(batch):
    """A batch's weapons. 12: every blade with a number that fits; 13: every gun, rod and wand; 14: the other mags; 15: the eight whose own number was taken; 16: what stands past the 14 numbers a maker has (tools/weapon_more.py)."""
    b = BATCHES[batch]
    if not isinstance(b, str): return b
    if b == 'taken': return list(NUMBER)
    if b == 'more': return [c for c, r in catalogue().items() if r['in_game'] == 'no' and r.get('team') is None and 'brand' not in r and (r['number'] > 13 or c in LATER)]
    done = {c for x in BATCHES.values() if not isinstance(x, str) for c in x}; t = {'blades': range(1, 12), 'guns': range(14, 26), 'mags': (26, 27)}[b]
    return [c for c, r in catalogue().items() if r['in_game'] == 'no' and r['type_number'] in t and r['number'] < 14 and 'code_taken' not in r and 'brand' not in r and c not in done]


# ---------------------------------------------------------------- the models

_was = {}
def like(t, m):
    """(the part number, the names the program looks for in the archive) of a weapon of this type the beta has a model for, of the maker if there is one."""
    import pc_items as P, unused_weapons as U
    if not _was:
        p = os.path.join(P.DATA, P.BACKUP); f = P.by_name(P.read_nbl(os.path.join(p, P.PARAM)), 'itemWeaponList'); _was['list'] = f; _was['datas'] = U.C.afs_read(open(os.path.join(p, U.AFS), 'rb').read())[0]
    f = _was['list']
    for mk in [m] + [x for x in range(4) if x != m]:
        for i in range(14):
            a = f.root() + (((t - 1) * 4 + mk) * 15 + i) * 4; slot, piece = f.u16(a), f.u16(a + 2)
            if slot < len(_was['datas']):
                to = [x['name'][:-4] for x in U.nbl.part(_was['datas'][slot])['files'] if x['name'].endswith('.ynj') and x['name'].startswith('wp_')]
                if to: return piece, to
    raise SystemExit('no model of type %d in the beta' % t)


# The motion a weapon in the hand plays: the beta knows one, <model>.ynm (821CBE40 asks for no other), over and over (821CB638 sets the repeats to -1, 821FAE10). AOTI has one for the rest and others for a blow or shot
# (tools/aoti_weapon_motions.json): the one at rest gets that name, and where AOTI has none at rest the weapon stands still here too (2026-12-30; batches 12b, 13 and 15 had every _00 at rest, 14 weapons too many).
# OPEN: Demolition Comet, whose blades have size 0 until its motion for the blow lets them grow. The beta has no motion for a blow, and it would strike with a bare handle: here it stands open. That motion ends only
# after STANDS frames of 1/30 s, nine hours: the parts grow once and stay, as every key holds its last value (825C89F0, type 20000) while the part's own range lasts.
OPEN = {'IW_04_4_12.nbl': 0}
RULES = json.load(open(os.path.join(HERE, 'aoti_weapon_motions.json'), encoding='utf-8'))['rows']
def listed(body, f):
    """The motions a pack's own list names, in its order (AOTI speaks of them by their place in it)."""
    P = f['pos']; u = lambda a: struct.unpack_from('>I', body, a)[0]; a = u(P + u(P + 8) + 16)
    return [body[x:body.index(b'\0', x)].decode() for x in (u(u(a + 4) + 4 * i) for i in range(u(a)))] if a else []


def at_rest(name, motions, shapes):
    """{motion: shape} AOTI plays while the weapon is only held, by the pack's list; empty: it stands still. A pair's list has the left one's first."""
    t, m, n = (int(x) for x in name[3:-4].split('_')); k = OPEN.get(name, 0 if t == 26 else RULES.get('01%02x%02x%02x' % (t, n - 1, m - 1), [0])[0]); shapes = sorted(shapes); half = len(motions) // len(shapes)
    return {} if k < 0 or not motions else {motions[half * i + k].rsplit('.', 1)[0]: x for i, x in enumerate(shapes)}


STANDS = 1000000.
def root_at(b): return struct.unpack_from('>I', b, 8)[0]
def closed(b):
    """Whether a shape (.ynj, big-endian) has a node of size 0."""
    r = root_at(b); n, p = struct.unpack_from('>I', b, r + 0x28)[0], struct.unpack_from('>I', b, r + 0x30)[0]
    return any(min(abs(x) for x in struct.unpack_from('>3f', b, p + i * 0x90 + 0x24)) < 1e-3 for i in range(n))


def ends(b, to=None):
    """A motion's end, or the motion with another end: the whole one's and every track's that went on to it; keys and all else stay."""
    r = root_at(b); end = struct.unpack_from('>f', b, r + 8)[0]
    if to is None: return end
    out = bytearray(b); struct.pack_into('>f', out, r + 8, to); n, p = struct.unpack_from('>II', b, r + 12)
    for i in range(n):
        if struct.unpack_from('>f', b, p + i * 0x28 + 16)[0] == end: struct.pack_into('>f', out, p + i * 0x28 + 16, to)
    return bytes(out)


_aoti = []
def build(name, to):
    """AOTI's model archive with the names the program asks for. A pair: the left one's to the left. Read back: every shape turned into AOTI's again is AOTI's, byte for byte, and so is all the rest."""
    import aoti_weapons as A, unused_weapons as U
    d = A.defined(MODELS, 'def main():')
    if not _aoti: data, names = U.C.afs_read(open(AFS, 'rb').read()); _aoti.extend((data, [U.C.afs_name(n) for n in names]))
    raw = _aoti[0][_aoti[1].index(name)]; q = d['nyob'].nbl.part(raw); fs = [f for f in d['files_of'](q) if not f['name'].endswith('_filelist.rel') and f['name'] != 'ypdCompileListTmp.ynt']
    base = [f['name'][:-4] for f in fs if f['name'].endswith('.ynj') and f['name'][:3] in ('wp_', 'mp_')]; side = lambda b: b[-1] if b[-2:] in ('_l', '_r') else ''      # mp_: a slip in the name of Koltova Madog's
    if len(base) != len(to) or not base: raise SystemExit('%s: the shapes %s for %s' % (name, base, to))
    new = {base[0]: to[0]} if len(to) == 1 else {b: next(x for x in to if side(x) == side(b)) for b in base}
    if len(set(new.values())) != len(to): raise SystemExit('%s: %s for %s' % (name, base, to))
    orig = {f['name']: (bytes(f['data']), list(f['ptrs'])) for f in fs}; was = {}; out_of = set()
    for f in fs:      # a shot's or effect's own shape that the beta's layout can't say (Magana Revolta's): left out, the program never asks for it
        if f['name'].endswith('.ynj') and f['name'][:-4] not in base:
            try: x, y, _ = d['to_beta'](f['data'], f['ptrs']); d['check_shape'](x, y, f['name'])
            except AssertionError: out_of.add(f['name'][:-4])
    if out_of: print(name, 'without', sorted(out_of))
    fs = [f for f in fs if f['name'].rsplit('.', 1)[0] not in out_of]; opens = {}
    from_be = lambda x: bytes(d['to_beta'](*orig[x + '.ynj'])[0]); shut = {x: closed(from_be(x)) for x in base}
    lst = next((f for f in q['files'] if f['name'].endswith('_filelist.rel')), None); rest = at_rest(name, listed(q['body'], lst) if lst else [], base)
    for f in fs:
        n = f['name']; b, ext = n.rsplit('.', 1)
        if b in new and ext in ('yna', 'ynt', 'ynj'): n = new[b] + '.' + ext      # a .ynv keeps its name, as in every import before
        elif ext == 'ynm' and b in rest:
            n = new[rest[b]] + '.ynm'
            if name in OPEN: opens[n] = ends(f['data']); f['data'] = ends(f['data'], STANDS)
        if n in was or len(n) > 0x1F: raise SystemExit('%s: %s twice or too long' % (name, n))
        was[n] = f['name']; f['name'] = n
        if ext == 'ynj':
            f['data'], f['ptrs'], _ = d['to_beta'](f['data'], f['ptrs'])
            if d['Be'](f['data'], 0xC) != 0: raise SystemExit('%s: %s is not in the beta\'s layout' % (name, n))
    for x, y in new.items():
        if shut[x] and not any(f['name'] == y + '.ynm' for f in fs): raise SystemExit('%s: parts of %s have size 0 and no motion the beta plays lets them grow' % (name, x))
    head = [next(f for f in fs if f['name'] == x + e) for e in ('.yna', '.ynt', '.ynj') for x in sorted(to)]; fs = head + [f for f in fs if f not in head]
    for k, f in enumerate(fs): f['chunk'] = 0x60000000 if k + 1 < len(fs) else 0
    packed = bytearray(d['pack'](fs, q['ver'])); t = d['tex_part'](raw); packed[0x20:0x30] = raw[0x20:0x30]
    if t <= 0: raise SystemExit(name + ': no pictures')
    out = bytes(packed) + d['decipher_tex'](raw, t, q['key']); back = d['files_of'](d['nyob'].nbl.part(out))
    if [f['name'] for f in back] != [f['name'] for f in fs]: raise SystemExit(name + ': read back in another order')
    for f in back:
        o, p = orig[was[f['name']]]
        if f['name'].endswith('.ynj'):
            d['check_shape'](f['data'], f['ptrs'], f['name']); _, _, block = d['to_beta'](o, p); y, r = d['from_beta'](f['data'], f['ptrs'], block, len(o))
            if d['be_size'](o): y = y[:0x10] + struct.pack('>I', d['Le'](y, 0x10)) + y[0x14:]
        else: y, r = ends(f['data'], opens[f['name']]) if f['name'] in opens else f['data'], f['ptrs']
        if bytes(y) != o or list(r) != p: raise SystemExit('%s: %s read back wrong' % (name, f['name']))
    if d['decipher_tex'](out, d['tex_part'](out), 0) != d['decipher_tex'](raw, t, q['key']): raise SystemExit(name + ': other pictures')
    return out


def shown_by(t, names):
    """The number whose place in the beta's own itemWeaponList has this model."""
    import unused_weapons as U
    like(t, 0); f = _was['list']
    for m in range(4):
        for i in range(15):
            slot = f.u16(f.root() + (((t - 1) * 4 + m) * 15 + i) * 4)
            if slot < len(_was['datas']) and {x['name'][:-4] for x in U.nbl.part(_was['datas'][slot])['files'] if x['name'].endswith('.ynj') and x['name'].startswith('wp_')} == set(names): return '01%02x%02x%02x' % (t, i, m)
    raise SystemExit('no place of the beta has the model %s' % names)


def file_of(slot):
    import unused_weapons as U
    if not _aoti: data, names = U.C.afs_read(open(AFS, 'rb').read()); _aoti.extend((data, [U.C.afs_name(n) for n in names]))
    return _aoti[1][slot]


# ---------------------------------------------------------------- the numbers

COPIES, COPY = {'Muktengekic', 'Two-Headed Ragnuc', 'Dual Streac'}, dict(pp=.8, atp=.95, ata=.8, need=1.11)      # copies the online table lacks; how the other copies lie beside their line
_portable = {}
def portable(num, r, all_):
    """How far a one-off lies from its line in Portable, for each number: Portable's own norms, worked out as the beta's are (Kubara beside GRM, as everywhere here)."""
    import unused_numbers as N
    if not _portable:
        L = [dict(t=x['type_number'], m=int(x['code'][6:], 16), stars=min(x['stars'], 12), own=True, **{k: x['portable'][k] for k in F}) for x in json.load(open(os.path.dirname(CATALOGUE) + '/portable.json', encoding='utf-8')) if x['type_number'] < 26]
        L = [w for w in L if w['m'] != 3]; _portable.update({k: N.Norm(L, k, True) for k in F})
    w = dict(t=r['type_number'], m=int(r['code'][6:], 16) % 3, stars=min(r['portable_stars'], 12)); return {k: r['portable'][k] / _portable[k](w) if r['portable'][k] else 1. for k in F}


WIDEST = {'pp': (.5, 2.), 'atp': (.24, 1.27), 'ata': (.6, 1.63), 'need': (.5, 1.5)}      # how far a weapon of the batches before lies from its line at most: no one-off goes further (the online game has jokes that need 1600 ATP)
def numbers_of(num, r, all_):
    """(numbers, own, where from), a one-off's within WIDEST."""
    n, own, whose = numbers_wide(num, r, all_)
    if r['type_number'] > 25 or r['code'][6:] != '03' or r['aoti360']: return n, own, whose
    line = num.of(r['type_number'], 3, min(r['stars'], 12), None)[0]; low = n['atp_low'] / n['atp']; own = dict(own); cut = []
    for k in F:
        if not line[k]: continue
        q = n[k] / line[k]; v = min(max(q, WIDEST[k][0]), WIDEST[k][1])
        if abs(v - q) > .02: n[k], own[k] = round(line[k] * v), round(v, 2); cut.append(k.upper())
    n['atp_low'] = round(n['atp'] * low); return n, own, whose + (', %s held to the widest a weapon here lies from its line' % ' and '.join(cut) if cut else '')


def numbers_wide(num, r, all_):
    """(numbers, own, where from)."""
    import unused_numbers as N
    t, m, stars = r['type_number'], int(r['code'][6:], 16), min(r['stars'], 12); a = r['aoti360'] or r['aoti_pc']; net = num.net.get((t, N.key(r['name']))); rule, own = num.of(t, m, stars, net)
    if t > 25: return mag_numbers(num, r, all_)
    if a and not a.get('placeholder') and a['stars'] == r['stars'] and a['need']:
        n = {k: a[k] for k in F}; line = num.of(t, m, stars, None)[0]
        return {**n, 'atp_low': a['low'], 'seconds': rule['seconds']}, {k: round(n[k] / line[k], 2) if line[k] else 1. for k in F}, "AOTI's own row"
    line = num.of(t, m, stars, None)[0]
    if r['code'] in ICE or m != 3 and not r['own_things']['shot_or_effect']: return line, {k: 1. for k in F}, 'what its line gives'
    if net:
        return rule, own, 'the rule on the online numbers'
    if r['name'] in COPIES: return {**line, **{k: round(line[k] * COPY[k]) for k in F}, 'atp_low': round(line['atp_low'] * COPY['atp'])}, COPY, "its line's, less by what every Kubara copy is"
    q = portable(num, r, all_); n = {k: round(rule[k] * q[k]) for k in F}; return {**n, 'atp_low': round(rule['atp_low'] * q['atp']), 'seconds': rule['seconds']}, {k: round(v, 2) for k, v in q.items()}, "its line's numbers x how far it lies from its line in Portable"


def mag_numbers(num, r, all_):
    """AOTI's own row; else GRM's mag of the same stars x what the online table gives the two (Kubara's, where the stars are the same there), or Portable. An R-Mag has no PP of its own in AOTI: the beta's machineguns' of its rank, as the twelve have. A T-Mag's time to refill is a wand's of its stars. The lowest hit: GRM's mag of the same stars."""
    import unused_numbers as N
    t, m, stars = r['type_number'], int(r['code'][6:], 16), min(r['stars'], 12); a = r['aoti360'] or r['aoti_pc']; o = r['online']; g = all_['01%02x%02x00' % (t, stars - 1)]; ga = g['aoti360'] or g['aoti_pc']
    if a and not a.get('placeholder'): n, whose = {k: a[k] for k in F}, "AOTI's own row"
    elif o and int(r['code'][6:], 16) == 3 and o['stars'] == r['stars'] and g['online'] and r['code'] != '011b0803':      # Shag Hoc's online ATP, 20, is a slip
        go = g['online']; q = {k: min(max(o[k] / go[k], WIDEST[k][0]), WIDEST[k][1]) if go[k] else 1. for k in F}; n, whose = {k: round(ga[k] * q[k]) for k in F}, "GRM's %s x what the online table gives the two" % g['name']
    else: n, whose = {k: round(ga[k] * (min(max(r['portable'][k] / g['portable'][k], WIDEST[k][0]), WIDEST[k][1]) if m == 3 else r['portable'][k] / g['portable'][k])) if g['portable'][k] else 0 for k in F}, "GRM's %s x what Portable gives the two" % g['name']
    low = a['low'] if a and not a.get('placeholder') else round(n['atp'] * ga['low'] / ga['atp'])
    if t == 27: like = num.like(23, N.rank(stars)); pp = __import__('collections').Counter((w['pp'], w['seconds']) for w in like).most_common(1)[0][0]; n['pp'], sec = pp; n['ata'] = n['ata']
    else: sec = num.of(25, 0, stars, None)[0]['seconds']; n['ata'] = 0
    return {**n, 'atp_low': low, 'seconds': sec}, {k: round(n[k] / ga[k], 2) if ga[k] else 1. for k in F}, whose


# ---------------------------------------------------------------- the sheet's rows

def words(r):
    """Its description in three languages, and whose it is."""
    import item_explain as X, pc_items as P, unused_weapons as U
    c = r['code']; n, g, i = P.text_place(c); pc = X.Pc(); w = {l: pc.text(l, P.EXPLAIN_LISTS.index(n), g, i) for l in U.LANGS}
    if all(w.values()) and not any(X.blank(t) for t in w.values()): return w, 'AOTI (xf_ItemExplaneTex, three languages)'
    if c not in TEXTS: raise SystemExit('%s %s: no French and German words yet' % (c, r['name']))
    return {'AE': r['description'], **dict(zip('FG', TEXTS[c]))}, 'Portable 2 (English), French and German ours'


def rows(batch):
    # the colony's three weapon counters have room for 19 more (255 items a list): only the first of three new lines stand there, all else at its maker's own counters, mags at the Mags counter in the Synthesis Room too
    import unused_weapons as U, unused_numbers as N, pc_items as P
    s = U.sheet(); all_ = catalogue(); num = N.Numbers(P.DATA, {r['code'] for r in s['rows']} | set(codes(batch))); stock, g, out, B = {}, U.Game(P.DATA), [], boards()
    for r in U.load('shop_items.json'):
        if U.TAG not in r.get('source', ''): stock.setdefault(r['item'], []).append(r['counter'])
    for sega in codes(batch):
        q = all_[sega]; code = number_here(sega, q); t, m, stars, name = q['type_number'], U.maker_of(code), min(q['stars'], 12), q['name']; rank = N.rank(stars); numbers, own, whose = numbers_of(num, q, all_)
        if q.get('brand'): raise SystemExit('%s names another company: the user decides first' % name)
        if g.row(code) is not None and sega != '01190c03': raise SystemExit('%s is %r already' % (code, g.text('AE', code)))
        ours = not any(i for i in q['aoti_slots'] if ' (convert' in ''.join(q['missing'])) if batch > 14 else bool((g.text('AE', code) or '').strip()); el, pct, st, lv = temper(q, rank); r = dict(code=code, name=name, type=U.TYPES[t], maker=U.MAKERS[m], rank=U.RANKS[rank], stars=stars, install=True,
            online={k: q['online'][k] for k in ('stars', 'pp', 'atp', 'ata', 'need')} if q['online'] else None, numbers=numbers, own=own, stronger=num.stronger(t, rank, numbers), element=el, element_percent=pct, status=st, status_level=lv,
            glow=0, sound=0, price=U.PRICES[stars], shops=[k for k in stock[U.SOLD_LIKE[m, rank]] if name in FIRST or not k.startswith('fan-colony-weapons-')] + (['mags-counter'] if t > 25 else []) if rank < 3 and m < 3 else [], batch=batch)
        if t == 27: r['fire'] = FIRE[code] if code in FIRE else FIRE['line'][m, (stars - 1) // 3]
        r['from'] = 'name, stars, rank: Portable; model: %s; numbers: %s' % ('the beta' if ours else "AOTI 360's " + file_of(q['aoti_slots'][0]), whose)
        if sega == '01190c03': r['nameless'] = True      # Sega's filler row without a name, as Wandoc's was
        if batch in HELD: r['install'] = False
        if not ours or batch > 14: r['words'], w = words(q); r['from'] += '; description: ' + w
        if not ours: r['aoti_model'] = file_of(q['aoti_slots'][0])
        if ours and batch > 14: r['model_of'] = shown_by(t, q['model'])
        if code != sega: r['sega_code'] = sega
        if ours and name in U.MODEL_OF: r['model_of'] = U.MODEL_OF[name]
        if ours and name.startswith('Ice Sword'): r['glow'], r['sound'] = 29, 25      # as Ice Sword Lum
        b, by = B.get(sega), U.maker_of(sega)      # by: whose it is, also where the number is another maker's
        if b and rank > 2 and g.text('AE', b['board']) is not None and g.entry(b['board']) is not None:
            r['board'] = dict(code=b['board'], price=U.BOARD_PRICES[stars], shops=[] if rank > 3 or by == 3 and t > 13 else [k for k in stock[U.BOARD_LIKE[by]] if by == 3 or k not in COLONY], **U.recipe_of(name, {26: '0119', 27: '0117'}.get(t, sega[:4]) + sega[4:], stars, b['board'], el, PART.get(code)))      # a T-Mag's board asks for a wand's materials, an R-Mag's for a machinegun's, as AOTI's texts say
            if t > 25 and r['board']['shops']: r['board']['shops'].append('mags-counter')
            r['board']['any_element'] = t < 14 and not el
        out.append(r)
    return out


# the colony's three board counters have room for 21 more (255 items a list), Kubara has no others: they take the Kubara blades' boards; the makers' stand at their own counters, the Kubara guns' come from creatures
FIRST = ('Bradanoh', 'Arrowshooter', 'Helixen')      # what a new player needs of batch 10: the cheapest shotgun, longbow and rod
COLONY = ('extra-colony-synthesis-39', 'fan-colony-synthesis-641', 'fan-dallgun-view-plaza-644')


def temper(q, rank):
    """(element, percent, status, its level)"""
    a, p = q['aoti360'] or q['aoti_pc'], q['portable']
    if q['code'] in ICE: return ICE[q['code']], 29, '', 0
    if a and not a.get('placeholder'): return a['element'], a['percent'] if a['element'] else 0, '', 0
    if q['code'][6:] != '03' and not q['own_things']['shot_or_effect'] or a: return '', 0, '', 0      # a line's or a copy's: none, as AOTI's
    st = STATUS.get(p['status'], '') if q['type_number'] < 24 else ''; return p['element'], p['percent'] if p['element'] else 0, st, (0, 1, 1, 2, 2)[rank] if st else 0


def families(s):
    """{type: the creatures that give it}, most rows first: Sega's families as the earlier batches have them."""
    import collections, unused_weapons as U
    n = collections.defaultdict(collections.Counter); kind = {r['board']['code']: U.kind_of(r['code']) for r in s['rows'] if 'board' in r}
    for d in s['drops']:
        t = U.kind_of(d['item']) if d['item'][:2] == '01' else kind.get(d['item'])
        if t: n[t][d['from']] += 1
    return {t: [k for k, _ in c.most_common()] for t, c in n.items()}, n


def drops(new, s):
    """S: the board 1 percent and the weapon 0.3 from level 75; A without a board for sale: board 1 or weapon 0.5 from level 50; a one-off of C or B: 1 percent from level 10 or 30. Shared out over the family."""
    import collections, unused_weapons as U
    fam, _ = families(s); load = collections.Counter(d['from'] for d in s['drops']); out = []
    def give(item, name, t, percent, level, why): L = OF.get(name.replace('[B] ', '')) or fam.get(t) or MAGS; k = min(L, key=lambda e: (load[e], L.index(e))); load[k] += 1; out.append({'item': item, 'name': name, 'from': k, 'percent': percent, 'level': level, 'why': why})
    for r in new:
        t, b, k = U.kind_of(r['code']), r.get('board'), r['rank']
        if r['shops'] or b and b['shops']: continue
        level = {'S': 75, 'A': 50, 'B': 30, 'C': 10}[k]
        if b: give(b['code'], '[B] ' + r['name'], t, 1.0, level, k + ' board')
        if k == 'S' or not b: give(r['code'], r['name'], t, {'S': .3, 'A': .5}.get(k, 1.0), level, k + ' weapon')
    return s['drops'] + out


def add(batch, again=False):
    import unused_weapons as U
    s = U.sheet()
    if again: out = {c for r in s['rows'] if U.batch_of(r) == batch for c in (r['code'], r.get('board', {}).get('code'))}; s['rows'] = [r for r in s['rows'] if r['code'] not in out]; s['drops'] = [d for d in s['drops'] if d['item'] not in out]; U.write_sheet(s)
    have = {r['code'] for r in s['rows']}; new = [r for r in rows(batch) if r['code'] not in have]
    for r in new: print(r['code'], r['name'], r['rank'], r['stars'], r['numbers'], r['own'], r['stronger'], 'shops %d' % len(r['shops']), 'board %s %s' % (r['board']['code'], len(r['board']['shops'])) if 'board' in r else '', r['element'], r['status'])
    s['drops'] = drops(new, s); s['rows'] = sorted(s['rows'] + new, key=lambda r: r['code'])
    for k in ('words', 'from', 'aoti_model', 'fire', 'sega_code', 'nameless'):
        if k not in s['columns']: s['columns'].append(k)
    U.write_sheet(s); print(len(new), 'rows')


def past(on):
    """Lets the weapons past number 0D in, or keeps them out; then unused_weapons.py sheets, gen.py, a server build and the game patch."""
    import unused_weapons as U
    s = U.sheet(); n = 0
    for r in s['rows']:
        if U.batch_of(r) in HELD: r['install'] = on; n += 1
    s['again'] = AGAIN if on else []      # their files go in once more, in the same release as the server
    U.write_sheet(s); print(n, 'weapons past number 0D', 'are let in' if on else 'are kept out')


def compare(batch):
    import unused_numbers as N, pc_items as P, unused_weapons as U
    all_ = catalogue(); num = N.Numbers(P.DATA, {r['code'] for r in U.sheet()['rows']} | set(codes(batch)))
    for c in codes(batch):
        q = all_[c]; n, own, whose = numbers_of(num, q, all_); line = num.of(q['type_number'], int(c[6:], 16), min(q['stars'], 12), num.net.get((q['type_number'], N.key(q['name']))))[0]
        print('%s %-14s %2d stars  %s: %s | the rule: %s | online %s' % (c, q['name'], q['stars'], whose, [n[k] for k in (*F, 'atp_low', 'seconds')], [line[k] for k in (*F, 'atp_low', 'seconds')], q['online'] and [q['online'][k] for k in F]))


def models(codes):
    all_ = catalogue(); bad = 0; codes = [c for c, r in all_.items() if r['in_game'] == 'no' and not r.get('team') and r['type_number'] < 26] if codes == ['all'] else codes
    for c in codes:
        q = all_[c]
        try: piece, to = like(q['type_number'], int(c[6:], 16)); made = build(file_of(q['aoti_slots'][0]), to); print(c, q['name'], len(made), 'bytes, part', piece, to) if len(codes) < 30 else None
        except (SystemExit, Exception) as e: bad += 1; print('BAD', c, q['name'], repr(e))
    print(len(codes), 'models,', bad, 'bad')


def main():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'add': return add(int(a[1]))
    if len(a) == 2 and a[0] == 'again': return add(int(a[1]), True)
    if a in (['past', 'on'], ['past', 'off']): return past(a[1] == 'on')
    if len(a) == 2 and a[0] == 'numbers': return compare(int(a[1]))
    if len(a) > 1 and a[0] == 'models': return models(a[1:])
    raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
