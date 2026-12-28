"""The beasts' nanoblast, from Sega's own tables (added 2026-12-27; sheets/nanoblast.json, server/Data/Nanoblast.cs).
usage: python -X utf8 tools/nanoblast.py <folder with AOTI's files>
PlyLevelParamData.ynr (ga_PlyCommon.nbl): root +8 how many types (u16), +18 their rows of 0x15 bytes. What each byte does (the offline server's 823D6B18, 823D5870, 823D4D40, 823D5CE8, 823D7028):
  0, 1 how far an attack reaches forward and down; 2, 3 the two angles of the plain attack in degrees and 4 how many it can hit; 5, 6, 7 the same of the strong one; 8, 9 the least and most ATP of the plain attack and 10, 11 of the strong one, in tenths;
  12 DFP, 13 ATA, 14 EVP, 15 STA while changed, in tenths; 16 bits: 1 cannot be evaded, 2 an ailment always takes, 4 no defence, the others are for the game; 17 a tenth and 18 a hundredth for the game; 19 seconds; 20 for the game."""
import collections, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_items as P      # noqa: E402

SHEETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets'); SIZE = 0x15; BADGE = [0, 2, 1, 3, 4]      # 8203E6F0: a character's badge byte (+64) by the type's number


def rows(path):
    d = next(bytes(f.d) for f in P.read_nbl(path) if f.name == 'PlyLevelParamData.ynr'); u = lambda o: struct.unpack_from('>I', d, o)[0]; r = u(8); n = struct.unpack_from('>H', d, r + 8)[0]; at = u(r + 0x18)
    assert n == 4, n; return [list(struct.unpack_from('>21b', d, at + SIZE * i)) for i in range(n)]


def partners(folder):
    """the computer partners who are beasts, by the badge in AOTI's ga_apc_chara.nbl (their block +40 race, +64 badge)"""
    out = []
    for f in P.read_nbl(os.path.join(folder, 'ga_apc_chara.nbl')):
        b = bytes(f.d)[0x10:]; n = f.name.split('.')[0].split('_', 1)[1]
        if b[0x40] == 3 and b[0x64] and n[0] == 'a' and len(n) > 3: out.append(collections.OrderedDict([('npc', int(n[1:3])), ('name', n[4:]), ('type', BADGE.index(b[0x64]))]))
    return out


def main():
    a, b = rows(os.path.join(sys.argv[1], 'ga_PlyCommon.nbl')), rows(os.path.join(os.path.dirname(P.original(P.PARAM)), 'ga_PlyCommon.nbl'))
    doc = collections.OrderedDict([('sheet', 'nanoblast'), ('about', 'The beasts\' nanoblast (added 2026-12-27; the user: yes, 2026-12-27). Written by tools/nanoblast.py; what each of the 21 numbers does stands there. type 1 to 4; badge: what the character\'s block holds for it at +64. '
        'partners: the computer partners who are beasts and the type AOTI gives them. damage_rules nanoblast_count: 1 the beta\'s numbers, 2 AOTI\'s, 0 no nanoblast.'), ('partners', partners(sys.argv[1])), ('columns', ['type', 'badge', 'aoti', 'beta'])])
    L = [collections.OrderedDict([('type', i + 1), ('badge', BADGE[i + 1]), ('aoti', a[i]), ('beta', b[i])]) for i in range(4)]
    with open(os.path.join(SHEETS, 'nanoblast.json'), 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(doc, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r) for r in L) + '\n ]\n}\n')
    for r in L: print(json.dumps(r))


if __name__ == '__main__': main()
