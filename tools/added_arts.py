"""sheets/added_arts.json: the photon arts the beta itself didn't have (added 2026-12-27): AOTI's, the PSP games', their technics and Yak Maga. Dev tool, never shipped.
usage: python -X utf8 tools/added_arts.py
Read from Sega's own ga_ItemParam.nbl (pc_items.original): a skill without rows for its kind, a bullet without them. A game whose files are older than ours has nothing for them, so the server shows one on another player only to a game
that took the host's files (ContentShare.Has)."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_items as P      # noqa: E402


def main():
    files = {f.name[:-4]: f for f in P.read_nbl(P.original(P.PARAM))}; new = []
    for a in json.load(open(os.path.join(P.SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows']:
        if a['category'] == 'technic':      # Sega's 36 are read from its own itemTechParam (tools/technic_arts.py), the others come from pspi_technics.json
            if not a['source'].startswith('itemTechParam'): new.append({'code': a['code'], 'name': a['name']})
            continue
        f = next((v for k, v in files.items() if k.startswith('item%sParam_%02d' % ('Skill' if a['category'] == 'skill' else 'Bullet', a['family']))), None); has = False
        if f:
            r, tail = f.root(), len(f.d); at = r + 8 + 4 * a['kind'] if a['category'] == 'skill' else None
            has = at + 4 <= tail and f.u32(at) != 0 if at is not None else a['kind'] <= 7
        if not has: new.append({'code': a['code'], 'name': a['name']})
    head = {'sheet': 'added_arts', 'about': ' '.join(__doc__.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(__doc__.split('added_arts.py\n')[1].split()), 'columns': ['code', 'name']}
    with open(os.path.join(P.SHEETS, 'added_arts.json'), 'w', encoding='utf-8', newline='\n') as o: o.write(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in new) + '\n ]\n}\n')
    print(len(new), [x['name'] for x in new], 'files', sorted(k for k in files if 'Skill' in k or 'Bullet' in k)[:40])


if __name__ == '__main__': main()
