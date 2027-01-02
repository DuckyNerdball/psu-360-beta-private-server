"""Checks sheets/arms_shop.json, Gawik's Desert Arms Shop (added 2026-12-30). Dev tool, never shipped.
usage: python -X utf8 tools/arms_shop.py check               every trade, source and line stands on something that is there and fits the game's window (tools/preflight.py asks the same)
       python -X utf8 tools/arms_shop.py sources <missions>  every part of every trade can be had: <missions>, the saved missions as a json list (their drops say which creature is in which)"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHEETS = os.path.join(ROOT, 'sheets')
load = lambda n: json.load(open(os.path.join(SHEETS, n + '.json'), encoding='utf-8'))
# how wide the game's font draws ' ' to '~' and its system window: 324, three lines (tools/casinobot.py: 828F7F04, 822F1BB0)
WIDE = bytes.fromhex('0607080b0b090c060707080b0608060' '70b0b0b0b0b0b0b0b0b0b07070b0b0b0b0e0b0b0c0d0b0a0d0d05070b0a0f0c0d0b0d0c0b0a0c0b0f0b0a0b0707070b0807' '0a0a090a0a050a0a05050905' '0e0a0a0a0a0609060a090d08090907060708')
wide = lambda line: sum((WIDE[ord(c) - 32] if 32 <= ord(c) < 127 else 16) + 2 for c in line)
label = lambda r: r['name'] + (' x%d' % r['count'] if r['count'] > 1 else '')


def fits(where, text, bad):
    lines = text.split('\n')
    if len(lines) > 3 or any(wide(x) > 324 for x in lines): bad.append('arms_shop / %s: does not fit a window (%s): %r' % (where, [wide(x) for x in lines], text))


def problems():
    d, bad = load('arms_shop'), []; names = {r['item']: r['name'] for r in load('item_catalog')['rows']}; details = {r['item'] for r in load('item_details')['rows']}
    path = 'E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json'
    if os.path.exists(path): imp = json.load(open(path, encoding='utf-8')); names.update({r['item'].lower(): r['name'] for r in imp}); details |= {r['item'].lower() for r in imp}
    foes = {r['id'] for r in load('enemies')['rows']}; bosses = {r['moves'] for r in load('bosses')['rows'] if r.get('moves')}; people = {r['id']: r for r in load('lobby_objects')['rows']}; groups = [g for g, _ in d['groups']]
    for p in d['persons']:
        if p not in people or not people[p].get('lines'): bad.append('arms_shop: no talking person ' + p)
    if [r['number'] for r in d['rows']] != list(range(1, len(d['rows']) + 1)) or len({r['id'] for r in d['rows']}) != len(d['rows']) or len(d['rows']) > 63: bad.append('arms_shop: the trades are not numbered from 1 on')
    if sum(n for _, n in d['percents']) != 100: bad.append('arms_shop: percents do not make 100')
    def known(where, code, name):
        if names.get(code) != name or code not in details: bad.append('arms_shop / %s: %s is %r, not %r' % (where, code, names.get(code), name))
    for r in d['rows']:
        known(r['id'], r['item'], r['name']); fits(r['id'], r['gives'], bad); weapons = 0
        for c, n, k in r['needs']:
            known(r['id'], c, n); weapons += c[:2] == '01'; fits(r['id'], '%d of %d %s' % (k, k, n), bad)
            if n not in d['find']: bad.append('arms_shop / %s: nobody says where %s is found' % (r['id'], n))
            if not 1 <= k <= 99 or c[:2] == '01' and k != 1: bad.append('arms_shop / %s: %d %s' % (r['id'], k, n))
        if len({c for c, _, _ in r['needs']}) != len(r['needs']): bad.append('arms_shop / %s: the same thing twice' % r['id'])
        if r['group'] not in groups or r['element'] not in ('', 'any', 'fire', 'ice', 'lightning', 'ground', 'light', 'dark') or r['percent'] not in ('', 'luck', 'better') or bool(r['element']) != bool(r['percent']): bad.append('arms_shop / %s: group, element or percent' % r['id'])
        if weapons > 1 or r['percent'] == 'better' and not weapons or r['item'][:2] == '01' and r['count'] != 1: bad.append('arms_shop / %s: weapons' % r['id'])
    for g in groups:
        if sum(r['group'] == g for r in d['rows']) > 7: bad.append('arms_shop: more than 7 trades of ' + g)
    for n, t in d['find'].items(): fits('find ' + n, t, bad)
    for r in d['drops']:
        w = r['name'] + ' from ' + r['from']; known(w, r['item'], r['name']); frm, _, _ = r['from'].partition('@')
        good = re.fullmatch(r'box:.+/\d+\.\d+', frm) if frm.startswith('box:') else frm[5:] in bosses | {'*'} if frm.startswith('boss:') else frm in foes | {'*'}
        if not good: bad.append('arms_shop / %s: nothing is called so' % w)
        if not 0 < r['percent'] <= 100 or not 1 <= r['level'] <= r['to'] or not 1 <= r['count'] <= r['count_max'] or r['whose'] not in ('online', 'ours'): bad.append('arms_shop / %s: percent, level, count or whose' % w)
    for r in d['clears']: known('clear ' + r['mission'], r['item'], r['name'])
    for c in d['bound']:
        if c not in details: bad.append('arms_shop: bound ' + c)
    src = open(os.path.join(ROOT, 'server', 'Data', 'ArmsShopScript.cs'), encoding='utf-8-sig').read(); long = max((label(r) for r in d['rows']), key=wide)
    for m in re.finditer(r'(?:c\.Window\(|c\.Show\(|ArmsShop\.\w+, )((?:"(?:[^"\\]|\\.)*"|InsertedAt\(\d\)|NumberAt\(\d\)|[ +])+)', src):      # the script's own windows, with the longest names in them
        parts = re.findall(r'"((?:[^"\\]|\\.)*)"|(InsertedAt\(0\))|(InsertedAt\(1\))|(NumberAt)', m.group(1)); fits('script', ''.join(a.replace('\\n', '\n') if a else long if b else 'Lightning' if c else '99' if n else '' for a, b, c, n in parts), bad)
    return bad


def sources(path):
    """Prints who gives each part in which of the saved missions, at which ranks."""
    d = load('arms_shop'); M = [m for m in json.load(open(path, encoding='utf-8')) if m.get('enabled')]; bosses = {}; none = 0
    for r in load('bosses')['rows']: bosses.setdefault(re.sub(r'-\d+$', '', r['place']), set()).add(r['moves'])
    slug = lambda n: re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-'); level = lambda m: [(r['rank'], r['enemyLevel']) for r in m['ranks']]
    own = {m['_id']: {x['from'] for x in m.get('drops') or [] if x['kind'] == 'enemy'} for m in M}
    for r in d['drops'] + [dict(c, **{'from': 'S in@' + c['mission'], 'percent': 100, 'to': 999}) for c in d['clears']]:
        frm, _, where = r['from'].partition('@'); hits = []
        if frm.startswith('box:'): where = frm[4:].rpartition('/')[0]
        for m in M:
            ranks = [k for k, l in level(m) if r['level'] <= l <= r['to']]
            if not ranks or where and not m['_id'].startswith(where): continue
            if frm.startswith('boss:') and not (bosses.get(slug(m['_id']), set()) if frm == 'boss:*' else frm[5:] in bosses.get(slug(m['_id']), set())): continue
            if not frm.startswith(('boss:', 'box:', 'S in', '*')) and frm not in own[m['_id']]: continue
            hits.append('%s %s' % (m['_id'], '/'.join(ranks)))
        none += not hits; print('%-20s %-34s %5s %%  %d missions: %s' % (r['name'], r['from'], r['percent'], len(hits), '; '.join(hits[:3])) if hits else 'NOWHERE: %s from %s' % (r['name'], r['from']))
    return none


if __name__ == '__main__':
    if sys.argv[1:2] == ['sources']: sys.exit(bool(sources(sys.argv[2])))
    p = problems(); print('\n'.join(p) or 'arms_shop: all there'); sys.exit(bool(p))
