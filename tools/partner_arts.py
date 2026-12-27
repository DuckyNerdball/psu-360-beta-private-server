"""sheets/partner_arts.json: the photon art on each blade and gun of the computer partners and mags (added 2026-12-27). Dev tool, never shipped.
usage: python -X utf8 tools/partner_arts.py <folder with AOTI's ga_apc_itempack.nbl>
A row of AOTI's kits (Item_aNN, Item_pNN) has it at +18: family, kind, level - 1, as a player's weapon has at item +1C. npc: the partner's number, 42 to 71 for the mags' forms. Kind 0 of a gun is its plain shot, and the eighth bullets (kind 8) are no
arts of this game: neither has a row here. Rods and wands have their technics in story_partners.json and mag_evolution.json (links)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aoti_partners as K      # noqa: E402

load = K.load


def main(folder):
    kits, arts, rows, left = K.kits(folder), {(a['family'], a['kind']): a for a in load('photon_arts.json')['rows'] if a['category'] != 'technic'}, [], []
    who = [(p['npc'], p['name'], 'a%02d' % p['npc'], p['kit']) for p in load('story_partners.json')['people']] + [(f['npc'], 'mag, form %d' % f['form'], f['chara'][6:9], f['kit']) for f in load('mag_evolution.json')['party']['forms']]
    for npc, name, kit, items in who:
        links = {}
        for c, l in kits[kit]: links.setdefault(c, l)
        for k in items:
            c = k['item'].upper()
            if c[:2] != '01' or int(c[2:4], 16) in K.TECHNIC: continue
            if c not in links: left.append((name, k['name'], 'not in the kit')); continue
            f, kind, level = bytes.fromhex(links[c])[:3]; a = arts.get((f, kind))
            if f != int(c[2:4], 16) or not a: left.append((name, k['name'], 'plain shot' if not kind else 'art %d.%d is not in this game' % (f, kind))); continue
            rows.append({'npc': npc, 'who': name, 'weapon': c, 'weapon_name': k['name'], 'art': a['code'], 'art_name': a['name'], 'level': level + 1})
    head = {'sheet': 'partner_arts', 'about': ' '.join(__doc__.split('usage:')[0].split(': ', 1)[1].split()) + ' ' + ' '.join(__doc__.split('itempack.nbl>\n')[1].split()) + ' Played by server/Data/PartnerArts.cs and server/Servers/LobbyPartnerArts.cs; damage_rules partner_arts_count.', 'columns': list(rows[0])}
    with open(K.S('partner_arts.json'), 'w', encoding='utf-8', newline='\n') as o: o.write(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in rows) + '\n ]\n}\n')
    print(len(rows), 'weapons with an art; without:', left)


if __name__ == '__main__': main(sys.argv[1])
