"""Sega's own sum for a player's technic against sheets/photon_arts.json and technic_hits.json (added 2026-12-26): 823A8790 in tools/ppc_emu.py on the files of a DATA folder, with a caster of any TP and LUCK, a grind, gear in the
player's block, every technic at every level on every technic weapon, one, some and all buttons of one element; the roll at its low and high end. It gives attack, LUCK, element, its percent and the flags (no miss, no defence).
usage: python -X utf8 tools/technic_hits_test.py <DATA folder> [<program>]"""
import json, os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unused_weapons_test as T, pc_items as P      # noqa: E401, E402

E = T.E; load = lambda n: json.load(open(os.path.join(P.SHEETS, n + '.json'), encoding='utf-8'))
ACTOR, VT, SERVER, SVT, ITEM, OUT, STUB = (0x50600000 + i * 0x1000 for i in range(7)); LEVEL, GIVE, ITEMS_IS = STUB, STUB + 0x20, STUB + 0x40
asm = lambda *w: b''.join(struct.pack('>I', x) for x in w)
E.wr(LEVEL, asm(0x7CA32B78, 0x4E800020)); E.wr(GIVE, asm(0x3C600000 | SERVER >> 16, 0x60630000 | SERVER & 0xFFFF, 0x4E800020)); E.wr(ITEMS_IS, asm(0x3C600000 | T.ITEMS >> 16, 0x60630000 | T.ITEMS & 0xFFFF, 0x4E800020))
E.w(ACTOR, VT); E.w(VT + 0x1C, GIVE); E.w(VT + 0x6C, LEVEL); E.w(SERVER, SVT); E.w(SVT + 0x94, ITEMS_IS)
NONE = STUB + 0x60; E.wr(NONE, asm(0x38600000, 0x4E800020)); E.w(T.ITEMS, VT + 0x800); E.w(VT + 0x830, NONE); E.w(VT + 0x83C, NONE)      # the item tables' own questions about a level: nothing wrong with it
for i in range(1, 7): E.w(T.ITEMS + 0xD4 + i * 4, next(v for k, v in T.item.items() if k.startswith('itemTechParam_%02d' % i)))
E.wr(0x823ABC78, asm(0x38600000, 0x4E800020))      # nothing raised or lowered: that is a factor of its own
def roll(n): E.wr(0x823E12C0, asm(0x38600000 | n & 0xFFFF, 0x4E800020))


ARTS = [r for r in load('photon_arts')['rows'] if r['category'] == 'technic' and int(r['code'], 16) < 0x07000000 and r['source'].startswith('itemTechParam')]; WEAPONS = load('technic_hits')['weapons']; wrong = n = 0; dice = random.Random(8); by = {}
for a in ARTS: by.setdefault(a['family'], []).append(a)
number = lambda a: (a['family'] - 1) * 10 + a['kind'] + 1; BYTE = {1: 1, 2: 9, 3: 2, 4: 10, 5: 4, 6: 12}
def ours(a, level, tp, grind, gear, roll_, w, linked):
    t = a['tiers'][min((level - 1) // 10, 2)]; tier = min((level - 1) // 10, 2); kind = int(a['tiers'][0]['head'][2:4], 16) & 15; pc = t['attack'] + t['attack_growth'] * (level - 1 - tier * 10) if kind in (0, 1) else 0
    base = (tp + grind + gear + w['low'] + roll_) * pc; f = struct.unpack('f', struct.pack('f', float(base)))[0]; attack = min(0x7FFF, int(struct.unpack('f', struct.pack('f', f * struct.unpack('f', struct.pack('f', .01))[0]))[0]))
    same = len({x['family'] for x in linked}) == 1; return attack, BYTE[a['family']], min(100, 10 + level - 1 + (4 * (len(linked) - 1) if same else 0)), bool(int(t['pairs'][24:26], 16) & 2)


for a in ARTS:
    for level in range(1, 51 if a in by[1][:2] else 31):
        w = dice.choice(WEAPONS); both = int(w['code'][2:4], 16) == 0x18; buttons = 4 if both else 2; k = dice.randrange(buttons); linked = [None] * buttons; linked[k] = a
        for b in range(buttons):
            if b != k and dice.random() < .6: linked[b] = dice.choice(by[a['family']] if dice.random() < .7 else ARTS)
        tp, grind, gear, luck, r = dice.randrange(50, 1500), dice.randrange(0, 90), dice.randrange(-30, 300), dice.randrange(20, 200), dice.choice((0, w['high'] - w['low']))
        E.wr(ACTOR + 0x10, bytes(0x500)); E.wr(ACTOR + 0x154, bytes(0x12) + struct.pack('>HH', luck, tp) + bytes(2)); E.wr(ACTOR + 0x1B6, struct.pack('>h', gear)); roll(r)
        links = b''.join(bytes((number(x), level - 1 if i == k else dice.randrange(30))) if x else bytes(2) for i, x in enumerate(linked)).ljust(8, b'\0')
        E.wr(ITEM, struct.pack('>II', 0, 0x1001) + bytes.fromhex(w['code']) + struct.pack('>I', 1) + bytes(4) + struct.pack('>h', grind) + bytes((0, 0, 0, 3 if 0 else 0, 3, 0 if both else 1)) + links); E.wr(OUT, bytes(0x40)); n += 1
        ok = E.call(0x823A8790, ACTOR, OUT, k << 29 | 0x1001, ITEM) & 0xFF; o = E.rd(OUT, 0x14); got = (struct.unpack_from('>h', o, 0xC)[0], o[0x10], o[0x11], bool(o[1] & 1)); want = ours(a, level, tp, grind, gear, r, w, [x for x in linked if x]); flags = struct.unpack_from('>I', o, 0)[0]
        if not ok or got != want or not flags & 0x4000 or struct.unpack_from('>h', o, 0xE)[0] != luck:
            wrong += 1; print('BAD', a['name'], level, w['code'], 'button', k, [x and x['name'] for x in linked], 'Sega', got, hex(flags), 'ours', want) if wrong < 9 else None
print('%d casts: %s' % (n, 'attack, element, its percent and "never misses" as in Sega\'s code' if not wrong else '%d wrong' % wrong)); sys.exit(bool(wrong))
