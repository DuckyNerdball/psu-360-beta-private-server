"""The game's own code reads the PSP games' photon arts (added 2026-12-26): its functions run in tools/ppc_emu.py on the files of a DATA folder that has them, and on arts the game always had as a control.
usage: python -X utf8 tools/pspi_arts_game.py <the arts' folder> <DATA folder> [<program>]"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, pc_items as P, pspi_arts as G, pspi_enemies as N, pspi_clothes as C, aoti_arts as A, unused_weapons as U      # noqa: E401, E402

want, DATA = G.wanted(sys.argv[1]), sys.argv[2]; image = open(os.path.expanduser(sys.argv[3] if len(sys.argv) > 3 else U.PROGRAM), 'rb').read(); E = ppc_emu.Emu(None); E.wr(0x82000000, image)
ITEMS, CODE, OUT, SINGLE, TECHS = 0x50000000, 0x50200000, 0x50210000, 0x50300000, 0x50400000
g = G.Game(DATA); flag = lambda v: v & 0xFF


def lay(files, at):
    roots = {}
    for f in files:
        d = bytearray(f.d)
        for p in f.ptrs: struct.pack_into('>I', d, p, struct.unpack_from('>I', d, p)[0] + at)
        E.wr(at, bytes(d)); roots[f.name.rsplit('.', 1)[0]] = at + f.root(); at = P.up(at + len(d), 0x100)
    return roots


item, value = lay(g.param, 0x60000000), lay([g.values], 0x62000000)
E.w(ITEMS + 0x10, item['itemCommonInfo']); E.w(ITEMS + 0x134, next(iter(value.values())))
for k, n in A.FAMILIES.items(): E.w(ITEMS + (k + 0x1E) * 4, item['itemSkillParam_' + n])
for r in json.load(open(os.path.join(P.SHEETS, 'game_patch.json'), encoding='utf-8'))['rows']:
    if r['id'].startswith('arts-') and r.get('type') != 'bytes': E.w(int(r['address'], 16), int(r['value'], 16))
    elif r['id'].startswith('arts-'): E.wr(int(r['address'], 16), bytes.fromhex(r['value'].replace('0x', '')))
STUB = 0x50500000; E.wr(STUB, bytes.fromhex('386000004E800020')); E.w(ITEMS, STUB + 0x100); [E.w(STUB + 0x100 + 4 * i, STUB) for i in range(32)]      # the object's own check of a level's range: here always 'fine'
ascii = lambda a: bytes(E.rd(a, 48)).split(b'\0')[0].decode('latin1')
E.w(0x828F878C, TECHS); E.w(TECHS + 8, item['itemTechList'])
mine = {r['code']: r for r in json.load(open(os.path.join(P.SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows'] if r['category'] == 'skill'}
values = {r['item']: r['price'] for r in json.load(open(os.path.join(P.SHEETS, 'item_values.json'), encoding='utf-8'))['rows']}


def art(c):
    bad, r = [], mine[c]; b = bytes.fromhex(c); E.wr(CODE, b)
    if not flag(E.call(0x823DEE10, CODE)): return ['not an item']
    if not flag(E.call(0x823E0CC8, ITEMS, OUT + 0x80, CODE)): bad.append('no stars')
    slot = E.call(0x823E1218, ITEMS, CODE, 0) & 0xFFFFFFFF; price = E.call(0x823E1148, ITEMS, CODE, slot) & 0xFFFFFFFF
    if c in values and price != values[c]: bad.append('price %d' % price)
    for level in (0, 9, 10, 25, 29):                                      # its numbers at a level: 823DFF68 finds the row, 823E0070 copies head and angles
        t = r['tiers'][level // 10]; E.wr(CODE, b[:3] + bytes([level])); E.wr(OUT, bytes(0x40)); at = E.call(0x823DFF68, ITEMS, CODE - 4) & 0xFFFFFFFF
        if not at: bad.append('level %d: no row' % (level + 1)); continue
        if (E.u(at + 0x12, 2), E.u(at + 0x14, 2), E.u(at + 0xC)) != (t['attack'], t['accuracy'], t['exp']): bad.append('level %d: numbers' % (level + 1))
        if not flag(E.call(0x823E0070, ITEMS, OUT, b[1], b[2], level)): bad.append('level %d: the bag cannot have it' % (level + 1))
        have = E.rd(OUT, 0x18); turn = lambda x: b''.join(x[i:i + 2][::-1] for i in range(0, len(x), 2))
        if have[:12].hex() != t['head'] or t['pairs'] not in (have[12:].hex(), turn(have[12:]).hex()): bad.append('level %d: head %s, angles %s' % (level + 1, have[:12].hex(), have[12:].hex()))
    f = item['itemSkillEffect_' + A.FAMILIES[b[1]]]; events, n = E.u(f + 0x1C + 4 * b[2]), E.u(f + 0x38 + b[2], 1)
    if not events or not n: bad.append('no events')
    a = E.u(E.u(item['itemTechList'] + 4) + ((b[1] + 2) * 10 + b[2]) * 4); entry, first = a >> 16, a & 0xFFFF
    if entry >= len(g.tech): return bad + ['effect entry %d' % entry]
    names = {x[1] for x in N.unpack(g.tech[entry])[0]}; table = (E.u(0x821D8914) << 16) + ((E.u(0x821D891C) & 0xFFFF) ^ 0x8000) - 0x8000 & 0xFFFFFFFF; most = E.u(0x821D8904) & 0xFFFF; asked = set()
    for i in range(n):                                                    # as 821D38B8 does: the part is the first byte's upper three bits, its name from the program's table
        p = E.u(events + 0x1E * i, 1) >> 5
        if p < (6 if (E.u(0x82709C00 + (b[1] + 2) * 10 + b[2], 1)) == 6 else 4): asked.add(ascii(E.u(table + 4 * (first + p))) if first + p <= most else '?')
    if any(x + e not in names for x in asked for e in ('.dat', '.ynt')): bad.append('parts %s, the archive has %s' % (sorted(asked), sorted(x for x in names if x.endswith('.dat'))))
    return bad


worst = 0
for c in [o['code'] for o in want] + ['04010100', '04020100', '04040000', '040c0000', '040d0100']:
    bad = art(c); worst += bool(bad); print('ok ' if not bad else 'BAD', c, mine[c]['name'], '' if any(o['code'] == c for o in want) else '(always there)', '; '.join(bad))
print('ALL PASS' if not worst else '%d BAD' % worst)
