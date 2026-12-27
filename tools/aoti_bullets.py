"""sheets/aoti_bullets.json: AOTI's rows for the guns' plain shots and the 70 bullets the beta has too (added 2026-12-27, 'always sega way').
usage: python -X utf8 tools/aoti_bullets.py <folder with AOTI 360's ga_ItemParam.nbl> [table]      then tools/gen.py, tools/preflight.py; table: also print what changes
A row as 823E05A0 and 823E04A8 read it: +3 flags (1 the accuracy is a percent of ..., 2 never misses, 4 its status always takes, 8 the creature's defence does not count, 40 goes on through), +4 PP, +5 how many a shot can hit,
+6 element, +7 its percent, +8 how that grows a level, +C how many fly at once, +10 thickness, +12 reach, +1A attack, +1C accuracy, +1E and +1F their growth, +20 which aiming cone. The experience is the same in both games."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); SHEETS = os.path.join(HERE, '..', 'sheets')
import pc_items as P      # noqa: E402

GUNS = {14: 'Rifle', 15: 'Shotgun', 16: 'Bow', 17: 'Grenade', 18: 'Laser Cannon', 19: 'Twin Handgun', 20: 'Handgun', 21: 'Crossbow', 22: 'Card', 23: 'Machinegun'}


def rows(path):
    """{(gun, kind, tier): (the row, its aiming cone)}, kind 0 the plain shot"""
    out = {}
    for f in P.read_nbl(path):
        if not f.name.startswith('itemBulletParam_') or int(f.name[16:18]) not in GUNS: continue
        d, gun = bytes(f.d), int(f.name[16:18]); u = lambda o: struct.unpack_from('>I', d, o)[0]; r = u(8); tiers, cones, table = u(r), u(r + 8), u(r + 0xC)
        for kind in range(struct.unpack_from('>h', d, r + 4)[0]):
            for t in range(tiers if kind else 1): x = table + ((kind - 1) * tiers + t + 1) * 0x24 if kind else table; row = d[x:x + 0x24]; out[gun, kind, t] = row, d[cones + row[0x20] * 4:][:4]
    return out


def numbers(row): attack, accuracy, up, more = struct.unpack_from('>hhbb', row, 0x1A); return dict(attack=attack, attack_growth=up, accuracy=accuracy, accuracy_growth=more)


def psp(r, a, b):
    """A bullet of the PSP games beside AOTI's plain shot (the rule in pspi_bullets.json): theirs counts 100 as ours does now, so its accuracy is their own; flags, targets and aiming cone are our plain shot's, the reach keeps its proportion"""
    gun, tiers = r['family'], []; plain, was = a[gun, 0, 0][0], b[gun, 0, 0][0]; reach = lambda x: struct.unpack_from('>h', x, 0x12)[0]
    for t, more in zip(r['tiers'], r['accuracy_there']):
        head, pairs = bytearray.fromhex(t['head']), bytearray.fromhex(t['pairs']); head[0:4], head[5] = plain[0:4], plain[5]; struct.pack_into('>h', pairs, 6, round(struct.unpack_from('>h', pairs, 6)[0] * reach(plain) / reach(was)))
        cones = {b[gun, k, j][1]: a[gun, k, j][1] for k in range(1, 7) for j in range(3)}; pairs[8:12] = cones.get(bytes(pairs[8:12]), bytes(pairs[8:12]))
        tiers.append(dict(head=head.hex(), pairs=pairs.hex(), attack=t['attack'], attack_growth=t['attack_growth'], accuracy=more[0], accuracy_growth=more[1]))
    return dict(code=r['code'], name=r['name'], gun=GUNS[gun], tiers=tiers)


def main():
    folder = sys.argv[1]; a, b = rows(os.path.join(folder, 'ga_ItemParam.nbl')), rows(P.original(P.PARAM)); arts = {(r['family'], r['kind']): r for r in json.load(open(os.path.join(SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows'] if r['category'] == 'bullet'}; out = []
    for gun in GUNS:
        row, cone = a[gun, 0, 0]; out.append(dict(code='01%02x0000' % gun, name='plain', gun=GUNS[gun], tiers=[dict(head=row[:12].hex(), pairs=(row[12:0x14] + cone).hex(), **numbers(row))]))
        for kind in range(1, 8):
            ours, tiers = arts[gun, kind], []
            for t in range(3):
                row, cone = a[gun, kind, t]; was = b[gun, kind, t][0]; assert row[0x14:0x1A] == was[0x14:0x1A] and was[:12].hex() == ours['tiers'][t]['head'], (gun, kind, t)      # the same experience, the same bullet
                tiers.append(dict(head=row[:12].hex(), pairs=(row[12:0x14] + cone).hex(), **numbers(row)))
            out.append(dict(code=ours['code'], name=ours['name'], gun=GUNS[gun], tiers=tiers))
    out += [psp(r, a, b) for r in json.load(open(os.path.join(SHEETS, 'pspi_bullets.json'), encoding='utf-8'))['rows'] if r['on']]
    sheet = {'sheet': 'aoti_bullets', 'about': __doc__.split('usage:')[0].split(': ', 1)[1].strip() + ' Written by tools/aoti_bullets.py. code: the bullet\'s (photon_arts.json), or 01, the kind of gun, 0000 for its plain shot; tiers: levels 1 to 10, 11 to 20, 21 and up; '
             'The bullets of the PSP games (pspi_bullets.json) stand at the end, beside AOTI\'s plain shot. head the row\'s first 12 bytes, pairs the next 8 and the aiming cone\'s 4. In force with damage_rules bullets_count 1.', 'columns': ['code', 'name', 'gun', 'tiers'], 'rows': out}
    with open(os.path.join(SHEETS, 'aoti_bullets.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps({k: v for k, v in sheet.items() if k != 'rows'}, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r) for r in out) + '\n ]\n}\n')
    print(len(out), 'rows')
    if 'table' not in sys.argv: return
    print('gun\tbullet\tPP\ttargets\tattack %\taccuracy %\telement %\tignores defence\treach')
    for r in out:
        if int(r['code'][4:6], 16) > 8: continue      # a PSP game's
        gun, kind = (int(r['code'][2:4], 16), 0) if r['name'] == 'plain' else next(k for k, v in arts.items() if v['code'] == r['code']); two = lambda f: ' -> '.join(dict.fromkeys('/'.join(str(f(x[gun, kind, t][0])) for t in range(len(r['tiers']))) for x in (b, a)))
        print('\t'.join((r['gun'], r['name'], two(lambda x: x[4]), two(lambda x: x[5]), two(lambda x: numbers(x)['attack']), two(lambda x: numbers(x)['accuracy']), two(lambda x: x[7] if 0 < x[6] < 7 else 0), two(lambda x: 'yes' if x[3] & 8 else 'no'), two(lambda x: struct.unpack_from('>h', x, 0x12)[0]))))


if __name__ == '__main__': main()
