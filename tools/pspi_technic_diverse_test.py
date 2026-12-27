"""diverse.py in the game's own code (added 2026-12-26): 821D7150 for every technic beside the unchanged program, Diverse beside Infinity's rule, and 8224C478 taking the server's PP. usage: python -X utf8 pspi_technic_diverse_test.py"""
import random, struct, sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ppc_emu, pspi_technic_diverse as D      # noqa: E702, E401, E402
PE = open(os.path.expanduser('~/psu-work/xex/psu_demo.pe'), 'rb').read(); O, WPN, ITEM, CNT, OWN, MSG, BAG = [0x50000000 + 0x1000 * i for i in range(7)]; bad = 0; random.seed(3); F = lambda v: struct.pack('>f', v)


def emu(patched):
    E = ppc_emu.Emu(None); E.wr(0x82000000, PE)
    for _, a, v, was, _ in D.rows() if patched else []:
        b = v if isinstance(v, bytes) else struct.pack('>I', v); w = was if isinstance(was, bytes) else struct.pack('>I', was); assert PE[a - 0x82000000:a - 0x82000000 + len(w)] == w; E.wr(a, b)
    E.hook[0x822334A8] = lambda e: e.u(OWN + 4); E.hook[0x8239E120] = lambda e: ITEM; E.hook[0x821C7B58] = lambda e: WPN; return E


def step(E, number, held, mine, remote, now, full, cost, count, drain):
    """one tick: (what 821D7150 says, the weapon's PP, the technic's own number)"""
    E.wr(O, bytes(0x100)); E.w(O + 4, 0x40 if held else 0, 1); E.w(O + 0x72, remote, 1); E.w(O + 0x73, number, 1); E.w(O + 0x2C, WPN); E.w(O + 0x30, OWN); E.w(OWN + 4, mine); E.w(O + 0x2A, cost, 2); E.w(ITEM + 0xC, now, 2); E.w(ITEM + 0xE, full, 2); E.wr(CNT, F(count))
    keep = list(range(0x60000000, 0x60000012)); E.g[14:32] = keep; E.fr[31] = 1.25; r = E.call(0x821D7150, O, CNT, fargs=(drain,)) & 0xFF; assert E.g[14:32] == keep and E.fr[31] == 1.25; return r, E.u(ITEM + 0xC, 2), E.rd(CNT, 4)


old, new = emu(False), emu(True); n = same = 0
for number in range(256):
    for _ in range(40 if number != D.NUMBER else 0):
        c = random.uniform(-3, 400); a = (number, random.random() < .8, random.random() < .8, random.choice((0, 0, 0, 1, 0x10)), max(0, int(c) + random.choice((0, 0, 1, 4, 5, 11, 20, -7, 90))), random.choice((60, 200, 400)), random.choice((5, 9, 30)), c, random.uniform(0, 1)); n += 1; same += step(old, *a) == step(new, *a)
print('821D7150 for the 255 other numbers, as before:', same, 'of', n); bad += same != n
good = 0
for _ in range(3000):      # Infinity: a rise of 5 and more is taken, a smaller one is not
    c = struct.unpack('>f', F(random.uniform(0, 380)))[0]; up = random.choice((0, 0, 1, 4, 5, 11, 20, 40, -3)); now = max(0, int(c) + up); full = 400; cost = 5; d = struct.unpack('>f', F(random.uniform(0, 1)))[0]; r, pp, cnt = step(new, D.NUMBER, 1, 1, 0, now, full, cost, c, d)
    if now < cost: want = (0, now, c)
    else: c2 = float(now) if now - int(c) >= 5 else c; c2 = struct.unpack('>f', F(c2 - d))[0]; want = (1, min(max(int(c2), 0), full), c2)
    good += (r, pp, struct.unpack('>f', cnt)[0]) == want
print('Diverse, one tick, as reckoned:', good, 'of 3000'); bad += good != 3000
# a whole cast: 5 PP a hit time of 91 ticks, one creature each time gives 11, by the packet the server sends
def cast(E, creatures, power, start, full, ticks=480, gap=91, cost=5):
    E.wr(ITEM, bytes(0x40)); E.w(ITEM + 4, 1, 1); pp, c, given = start, float(start), 0; line = []
    for t in range(1, ticks + 1):
        r, pp, cnt = step(E, D.NUMBER, 1, 1, 0, pp, full, cost, c, cost / gap); E.w(ITEM + 4, 1, 1); c = struct.unpack('>f', cnt)[0]
        if not r: break
        if t % gap == 0:
            for _ in range(creatures): E.wr(MSG, bytes(0x50)); E.w(MSG + 0x35, 0xA, 1); E.w(MSG + 0x38, 0x1001); E.w(MSG + 0x3C, power); E.wr(BAG, bytes(0x200)); assert E.call(0x8224C478, BAG, MSG, OWN) & 0xFF == 1; pp = E.u(ITEM + 0xC, 2); given += power
        line.append(pp)
    return pp, given, t
for creatures, power, start in ((0, 11, 100), (1, 11, 100), (2, 20, 100), (1, 11, 195)):
    a, b = cast(old, creatures, power, start, 200), cast(new, creatures, power, start, 200); used = 5 * 480 / 91; print('8 s,', creatures, 'creatures giving', power, 'from', start, 'of 200: now', b[0], ', without the piece', a[0], ', reckoned about', round(min(start - used + b[1], 200)))
    bad += not -1 - b[1] / power <= b[0] - min(start - used + b[1], 200) <= 1      # as in Infinity the part of a point below 1 is lost with every gain
    bad += creatures == 0 and a != b
print('ALL PASS' if not bad else '%d BAD' % bad)
