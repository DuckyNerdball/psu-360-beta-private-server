"""sheets/unit_sources.json: where the units come from that nobody could get (added 2026-12-26). Dev tool, never shipped.
usage: python -X utf8 tools/unit_sources.py sheets   its shops into shop_items.json, in rows of their own (price: item_values.json, AOTI's); then tools/gen.py
       python -X utf8 tools/unit_sources.py check    every row stands on something that is there (tools/preflight.py asks the same)"""
import json, os, sys

SHEETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sheets')
MARK = 'tools/unit_sources.py'
load = lambda n: json.load(open(os.path.join(SHEETS, n + '.json'), encoding='utf-8'))


def problems():
    d, bad = load('unit_sources'), []
    units = {r['code']: r['name'] for r in load('line_units')['rows']}; foes = {r['id'] for r in load('enemies')['rows']}; bosses = {r['moves'] for r in load('bosses')['rows'] if r.get('moves')}; counters = {r['id'] for r in load('shops')['rows']}
    sold = {(r['counter'], r['item']) for r in load('shop_items')['rows']}; out = {r['item'] for r in d['out']}
    for r in d['drops']:
        kind, _, name = r['from'].rpartition(':')
        ok = name in bosses if kind == 'boss' else name.rpartition('/')[2].replace('.', '').isdigit() if kind == 'box' else r['from'] in foes
        if not ok: bad.append('unit_sources / %s: nothing is called %s' % (r['name'], r['from']))
        if not 0 < r['percent'] <= 10 or not 1 <= r['level'] <= r.get('to', 200): bad.append('unit_sources / %s from %s: percent or level' % (r['name'], r['from']))
    for r in d['drops'] + d['shops']:
        if units.get(r['item']) != r['name']: bad.append('unit_sources / %s: not the unit %s' % (r['name'], r['item']))
        if r['item'] in out: bad.append('unit_sources / %s: it stays out' % r['name'])
        if r['whose'] not in ('Sega', 'online', 'fan', 'ours'): bad.append('unit_sources / %s: whose' % r['name'])
    for r in d['shops']:
        if r['counter'] not in counters or (r['counter'], r['item']) not in sold: bad.append('unit_sources / %s: not on the counter %s (tools/unit_sources.py sheets)' % (r['name'], r['counter']))
    return bad


def sheets():
    path = os.path.join(SHEETS, 'shop_items.json'); raw = open(path, 'rb').read(); crlf = b'\r\n' in raw; d = json.loads(raw.decode('utf-8'))
    price = {r['item']: r['price'] for r in load('item_values')['rows']}; d['rows'] = [r for r in d['rows'] if MARK not in r['source']]
    for r in load('unit_sources')['shops']:
        mine = [x for x in d['rows'] if x['counter'] == r['counter']]
        if any(x['item'] == r['item'] for x in mine): continue
        d['rows'].append({'id': r['counter'] + '-' + r['item'], 'counter': r['counter'], 'order': max([x['order'] for x in mine], default=-1) + 1, 'item': r['item'], 'name': r['name'], 'price': price[r['item']], 'source': 'unit_sources.json; ' + MARK})
    s = json.dumps(d, indent=1, ensure_ascii=False) + '\n'
    open(path, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))


if __name__ == '__main__':
    if sys.argv[1:] == ['sheets']: sheets()
    p = problems(); print('\n'.join(p) or 'unit_sources: all there'); sys.exit(bool(p))
