"""No weapon number past what the game's tables hold (added 2026-12-30). preflight reads every sheet with it; the server's side is server/Data/WeaponNumbers.cs.
A weapon's code is 01, type, number, maker; the game keeps the numbers 00-0D and takes another weapon's row for a higher one. sheets/unused_weapons.json last_number says how high it goes: 13, and
no other number passes here as long as the game's tables are Sega's. A weapon of that
sheet with a higher number is known by itself (tools/weapon_more.py), and only when it is let in (install true).
usage: python -X utf8 tools/weapon_numbers.py [test]      test: sheets made wrong on purpose must be noticed"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SHEETS = os.path.join(HERE, '..', 'sheets')
CODE = re.compile(r'(?:0x)?(01(?:0[1-9a-f]|1[0-9ab])[0-9a-f]{2}[04][0-3])', re.I)      # a whole word; the last byte's 40 is the game's own mark on a code
# not a code although it looks like one: field names whose hex words are bytes, addresses or packets
OTHER = {'address', 'value', 'original', 'row', 'rows_hex', 'hex', 'bytes', 'entry', 'swap'}


def codes(x, at='', key=''):
    """(where, code) of every weapon code in a sheet."""
    if isinstance(x, dict):
        for k, v in x.items():
            if CODE.fullmatch(k): yield at + '/' + k, k.lower()[-8:]
            if k not in OTHER: yield from codes(v, '%s/%s' % (at, x.get('id', x.get('code', k)) if not at else k), k)
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from codes(v, '%s[%s]' % (at, (v.get('id') or v.get('code') or i) if isinstance(v, dict) else i), key)
    elif isinstance(x, str) and key not in OTHER and CODE.fullmatch(x): yield at, x.lower()[-8:]
    elif isinstance(x, int) and not isinstance(x, bool) and x >> 24 == 1 and CODE.fullmatch('%08x' % x): yield at, '%08x' % x


LAST = 13      # the tables' 14 numbers a maker


def problems(sheets=None):
    if sheets is None:
        sheets = {}
        for p in sorted(glob.glob(os.path.join(SHEETS, '*.json'))):
            if os.path.basename(p) != 'game_patch.json': sheets[os.path.basename(p)] = json.load(open(p, encoding='utf-8'))
    last = sheets['unused_weapons.json'].get('last_number')
    out = [] if last == LAST else ['unused_weapons / last_number is %r: the game\'s tables hold the numbers up to %d' % (last, LAST)]; last = LAST
    past = {r['code'] for r in (sheets['unused_weapons.json'].get('rows') or []) if r.get('install') and int(r['code'][4:6], 16) > 13}      # tools/weapon_more.py: the sheet's own, for which gen.py puts its rows into the patch (added 2026-12-30)
    for name, d in sheets.items():
        if name == 'unused_weapons.json' and 'rows' in d:      # what is kept out (install false) stands in this sheet only
            out_ = {r['code'] for r in d['rows'] if not r.get('install')}; d = {**d, 'rows': [r for r in d['rows'] if r['code'] not in out_], 'drops': [r for r in d.get('drops', []) if r['item'] not in out_]}
        bad = [(w, c) for w, c in codes(d) if int(c[4:6], 16) > last and c[:6] + '%02x' % (int(c[6:], 16) & 0x3F) not in past]
        out += ['%s: %s is weapon number %s, the game knows them up to %02X (%s)' % (name, c, c[4:6].upper(), last, w) for w, c in bad[:5]] + (['%s: %d more of them' % (name, len(bad) - 5)] if len(bad) > 5 else [])
    return out


def test():
    ok = lambda what, x: print('ok  ' if x else 'BAD ', what) or not x; bad = 0; here = {'unused_weapons.json': {'last_number': 13}}
    n = sum(1 for p in glob.glob(os.path.join(SHEETS, '*.json')) if not p.endswith('game_patch.json') for _ in codes(json.load(open(p, encoding='utf-8'))))
    bad += ok('the sheets as they are: %d weapon codes read, none too high' % n, n > 5000 and not problems())
    for what, sheet in (('a shop row', {'rows': [{'id': 'a', 'item': '01010e03'}]}), ('a drop', {'drops': [{'item': '01090F03', 'from': 'x'}]}), ("a recipe's product", {'rows': [{'board': '0d0a5a00', 'outputs': [{'product': '01061a03'}]}]}),
                        ('a number in a list', {'items': [0x01190E03]}), ('a key', {'by_code': {'01011003': 5}}), ('with 0x', {'rows': [{'code': '0x01141003'}]})):
        bad += ok('noticed: ' + what, len(problems({**here, 'x.json': sheet})) == 1)
    bad += ok('left alone: 0D, a board, bytes', not problems({**here, 'x.json': {'rows': [{'item': '01010d03'}, {'item': '0d0a5000'}, {'row': '01010e03'}]}}))
    bad += ok('another last_number is noticed, and lets nothing through', all(len(problems({'unused_weapons.json': {'last_number': n}, 'x.json': {'items': ['01010e03']}})) == 2 for n in (12, 14, 31, None)))
    print('all as they should be' if not bad else '%d wrong' % bad); return bad


if __name__ == '__main__':
    if sys.argv[1:] == ['test']: sys.exit(bool(test()))
    p = problems(); print('\n'.join(p) or 'no weapon number past the last'); sys.exit(bool(p))
