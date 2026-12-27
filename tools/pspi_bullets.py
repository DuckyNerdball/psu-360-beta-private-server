"""Fourteen bullets of the PSP games (Phantasy Star Portable 2 and Infinity) in our game (added 2026-12-27): sheets/pspi_bullets.json.

usage: python -X utf8 tools/pspi_bullets.py release <version>                      sheet -> E:/PSU backups/pspibullets-release/<version>
       python -X utf8 tools/pspi_bullets.py check | go | undo <folder> [--data <DATA folder>] [--all] [--held-checked]      as tools/pspi_technics.py, whose shared half this uses
       python -X utf8 tools/pspi_bullets.py sheets                                  the other sheets' rows; then tools/gen.py, tools/preflight.py

Online the game takes a bullet's row from the bag the server sends (821E32B0, 821E3428: any kind below 16), so the program stays as it is and the game's files get only what a disk needs: stars, price, a name (ItemAbilityText
groups 13 to 22, which had eight lines: grown to eleven, the free ones empty) and an explanation. Kind 9 long range, 11 the special ones; 8 is AOTI's (Yak Maga), 10 is free."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pspi_technics as Z      # noqa: E402
G, P, U, C = Z.G, Z.P, Z.U, Z.C; TAG, KEPT, RELEASES, SHEET = 'tools/pspi_bullets.py', 'PSPI bullets backup', 'E:/PSU backups/pspibullets-release', os.path.join(P.SHEETS, 'pspi_bullets.json')


def sheet(): return json.load(open(SHEET, encoding='utf-8'))
def wanted_rows(): return [r for r in sheet()['rows'] if r['on']]
def made(): s = sheet(); return [{'code': r['disk'], 'art': r['code'], 'name': r['name'], 'price': s['price'], 'rarity': s['rarity'], 'texts': {l: [r['name'], r['texts'][l]] for l in U.LANGS}, 'effects': [], 'sheet': r} for r in wanted_rows()]
def wanted(folder): return json.load(open(os.path.join(folder, 'bullets.json'), encoding='utf-8'))
def problems(g, want): return ['%s %s: %s' % (o['code'], o['name'], x) for o in want for x in (Z.item_wrong(g, o) if known(g, o) else ['not there'])]
def known(g, o):
    f, gs, a, i = g.lines('AE', o['code']); n, k, j = P.text_place(o['code']); return i < len(gs[a]) and j < g.index.size(P.EXPLAIN_LISTS.index(n), k, len(P.read_afs(g.raw[U.EXPL['AE']])[0]))
def others(g, want): return Z.everything(g, want)


def entries(g): return {l: Z.X.afs_parts(g.raw[U.EXPL[l]]) for l in U.LANGS}
def rebuilt(g, parts):
    for l in U.LANGS: g.raw[U.EXPL[l]] = Z.X.afs_build(parts[l][0], parts[l][1], l)
    g.grown = True; g.index = Z.X.Index(P.by_name(g.param, 'itemExplaneIndex'), g.orig(g.data))


def grow(g, codes, own, rep):
    """An explanation entry for every one of these disks. The archives hold 4,608 entries (item_explain.CAP, the game patch), and 98 more for the ten guns' lists would not go in. The ten lists stand side by side, eight entries
    each, and only they use that block: the lists are laid anew in it, as many as fit, and only the rest goes behind the last entry. No list may begin where one began in the beta: Index.size would hold it for the old, short one."""
    count = len(P.read_afs(g.raw[U.EXPL['AE']])[0]); need = {}
    for c in codes: n, a, i = P.text_place(c); k = P.EXPLAIN_LISTS.index(n); need[a] = max(need.get(a, 0), i + 1)
    if all(g.index.size(k, a, count) >= n for a, n in need.items()): return
    if 'block' in own: raise SystemExit('the lists of the bullets are not where this tool put them; nothing changed')
    was = sorted((g.index.first(k, a), g.index.size(k, a, count), a) for a in need); lo, hi = was[0][0], was[-1][0] + was[-1][1]
    if any(x[0] + x[1] != y[0] for x, y in zip(was, was[1:])) or any(lo <= g.index.first(q, a) < hi and (q, a) not in {(k, b) for b in need} for q in range(8) for a in range(g.index.n[q])): raise SystemExit('the lists of the bullets do not stand side by side any more; nothing changed')
    first, orig = g.orig(g.data)[0], set(g.orig(g.data)[0].firsts()); best = None
    def lay(at, left, put):      # the way that fills the block best
        nonlocal best
        if best is None or at - lo > best[0]: best = (at - lo, dict(put))
        for n in sorted(set(need[a] for a in left)):
            if at in orig or at + n > hi: continue
            a = next(a for a in left if need[a] == n); lay(at + n, [b for b in left if b != a], {**put, a: at})
    for at in range(lo, lo + 4): lay(at, sorted(need), {})
    put, at = best[1], count
    for a in sorted(need):
        if a not in put: put[a] = at; at += need[a]
    if at > Z.X.CAP: raise SystemExit('the explanation archives have no room; nothing changed')
    parts = entries(g); empty = Z.X.entry_bytes('')
    for l in U.LANGS:
        p = parts[l][0]; old = {a: [p[f + i] for i in range(n)] for f, n, a in was}; p.extend([empty] * (at - count)); p[lo:hi] = [empty] * (hi - lo)
        for a, f in put.items(): p[f:f + len(old[a])] = old[a]
    for a, f in put.items(): g.index.set_first(k, a, f)
    own['block'] = {'list': k, 'was': [list(x) for x in was], 'put': {str(a): f for a, f in put.items()}, 'tail': [count, at - count]}; rep.append('explanations: the lists of %d guns laid anew at %d to %d, %d of them behind the last entry (%d now)' % (len(need), lo, hi - 1, sum(f >= count for f in put.values()), at)); rebuilt(g, parts)


def shrink(g, own, rep):
    """grow backwards: every list to where it was, with the texts it has now"""
    b = own.get('block')
    if not b: return
    k, put, (tail, more) = b['list'], {int(a): f for a, f in b['put'].items()}, b['tail']; parts = entries(g); empty = Z.X.entry_bytes('')
    if any(g.index.first(k, a) != f for a, f in put.items()): rep.append('the lists of the bullets were moved by another tool: they stay'); return
    now = {l: {a: [g.entries[l].get(put[a] + i) or parts[l][0][put[a] + i] for i in range(n)] for f, n, a in b['was']} for l in U.LANGS}; last = all(len(p[0]) == tail + more for p in parts.values())
    for l in U.LANGS:
        p = parts[l][0]
        for f, n, a in b['was']: p[f:f + n] = now[l][a]
        p[tail:tail + more] = [] if last else [empty] * more
        lo, hi = b['was'][0][0], b['was'][-1][0] + b['was'][-1][1]; g.entries[l] = {e: x for e, x in g.entries[l].items() if not lo <= e < hi and not tail <= e < tail + more}
    for f, n, a in b['was']: g.index.set_first(k, a, f)
    if not last: rep.append('%d explanations from %d on are empty now and stay, since another tool put some behind them' % (more, tail))
    rebuilt(g, parts)


def put(g, want, st):
    rep, own = [], st.setdefault('own', {}); codes = [o['code'] for o in want]; Z.grow_names(g, codes, own); grow(g, codes, own, rep)
    for o in want: Z.item(g, o, own, rep)
    Z.finish(g); return rep


def take_out(g, st, want):
    own, rep = st.get('own', {}), []
    for o in want: Z.item_out(g, o['code'], own); rep.append('%s %s: out' % (o['code'], o['name']))
    shrink(g, own, rep); Z.shrink_names(g, own); Z.finish(g); return rep


def release(version):
    to = os.path.join(RELEASES, version)
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    os.makedirs(to); w = made(); json.dump(w, open(os.path.join(to, 'bullets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); json.dump({'version': version, 'bullets': [o['name'] for o in w]}, open(os.path.join(to, 'release.json'), 'w'), indent=1); print(len(w), 'bullets in', to)


def sheets():
    s = sheet(); arts, det, val, cat, shop, react = [], [], [], [], [], []; src = 'pspi_bullets.json; ' + TAG; first = max([r['order'] for r in U.load('shop_items.json') if r['counter'] == G.COUNTER and TAG not in r['source']] + [-1]) + 1; folder = next(x['folder'] for x in U.load('item_catalog.json') if x['item'] == '05010000')
    for i, r in enumerate(wanted_rows()):
        c, t0 = r['disk'], r['tiers'][0]; arts.append({'id': 'bullet-%02x%02x' % (r['family'], r['kind']), 'code': r['code'], 'category': 'bullet', 'disk': c, 'name': r['name'], 'family': r['family'], 'kind': r['kind'], 'starter': False, 'max_level': 30, 'attack_percent': t0['attack'], 'accuracy_percent': t0['accuracy'], 'pp_cost': t0['pp'], 'exp': t0['exp'],
                     'tiers': [{k: t[k] for k in ('head', 'pairs', 'exp', 'exp_step', 'attack', 'attack_growth', 'accuracy', 'accuracy_growth')} for t in r['tiers']], 'wiki': 'none: first in Phantasy Star Portable 2, also in Infinity, numbers brought to our scale', 'source': src})
        d = next(x for x in U.load('item_details.json') if x['item'] == '05010000'); sell = P.sell_of(1000, s['price']); det.append({**{k: v for k, v in d.items() if k not in ('id', 'item', 'source')}, 'id': 'item-' + c, 'item': c, 'source': src}); val.append({'id': 'value-' + c, 'item': c, 'price': s['price'], 'sell': sell, 'source': src})
        cat.append({'id': 'item-' + c, 'item': c, 'name': r['name'], 'folder': folder, 'price': s['price'], 'sell': sell, 'source': src}); shop.append({'id': '%s-%s' % (G.COUNTER, c), 'counter': G.COUNTER, 'order': first + i, 'item': c, 'name': r['name'], 'price': s['price'], 'source': src})
        react.append({'kind': 'bullet', 'code': r['code'], 'name': r['name'], 'does': [t['reaction'] for t in r['tiers']], 'beta_does': [t['reaction'] for t in r['tiers']]})
    tag, G.TAG = G.TAG, TAG
    for name, new, key in (('photon_arts.json', arts, 'code'), ('item_details.json', det, 'item'), ('item_values.json', val, 'item'), ('item_catalog.json', cat, 'item'), ('shop_items.json', shop, 'id')): G.rows_into(name, new, key)
    G.TAG = tag; every = {r['code'] for r in s['rows']}
    path = os.path.join(P.SHEETS, 'player_reactions.json'); text = open(path, encoding='utf-8', newline='').read(); d = json.loads(text); rows = [r for r in d['rows'] if r['code'] not in every]; at = max(i for i, r in enumerate(rows) if r['kind'] == 'bullet') + 1; d['rows'] = rows[:at] + react + rows[at:]
    out = json.dumps({k: v for k, v in d.items() if k != 'rows'}, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in d['rows']) + '\n ]\n}\n'
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(out.replace('\n', '\r\n' if '\r\n' in text else '\n'))
    print('player_reactions.json: %d row(s)' % len(react))


def main():
    a = sys.argv[1:]; what = a[0] if a else ''
    if what == 'release' and len(a) == 2: return release(a[1])
    if what == 'sheets': return sheets()
    if what == 'make' and len(a) == 2: shutil.rmtree(a[1], ignore_errors=True); os.makedirs(a[1]); json.dump(made(), open(os.path.join(a[1], 'bullets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); return
    if what not in ('check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    Z.run(sys.modules[__name__], a, what, os.path.abspath(a[1]), 'bullets', [])


if __name__ == '__main__': main()
