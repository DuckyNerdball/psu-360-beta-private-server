"""Runs the boss gates' choice of a body (sheets/boss_looks.json, tools/boss_looks_patch.py) in the game's own code (added 2026-12-27): the gate's start 82175B50 with the hook, and the health bar's name 82172C60.
usage: python -X utf8 tools/boss_looks_test.py <psu_demo.pe> [folder of her three files] [Dulk Fakis's arm archive]: with the files also whether every name the loader looks up is in them"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import boss_looks_patch as B, ppc_emu, pspi_enemies as P               # noqa: E402
image = open(sys.argv[1], 'rb').read(); sheet = json.load(open(os.path.join(HERE, '..', 'sheets', 'boss_looks.json'), encoding='utf-8')); n = B.numbers(sheet); look = sheet['looks'][0]; bad = []
data, words, bar = B.data(sheet); LOADED = n['loaded']


def check(what, ok, more=''):
    print('ok  ' if ok else 'FAIL', what, '' if ok else more); ok or bad.append(what)


class Game:
    """The program with the patch; the files that are there; what the gate function goes on with."""
    def __init__(s, there=None):
        E = s.E = ppc_emu.Emu(None); E.wr(0x82000000, image[0:0x20000]); E.wr(0x82110000, image[0x110000:0x700400]); E.wr(0x82711000, image[0x711000:0x715000]); E.wr(0x82748000, image[0x748000:0x749000]); E.g[1] = 0x70010000
        for r in B.rows(sheet): E.wr(int(r['address'], 16), bytes.fromhex(r['value']) if r['type'] == 'bytes' else int(r['value'], 16).to_bytes(4, 'big'))
        s.there = list(look['files']) if there is None else there; s.asked = []; s.went = []
        E.hook[n['file_there']] = lambda e: s.spoil(s.file(e)); E.hook[n['gate'] + 4] = lambda e: s.went.append((e.g[3], e.g[4], e.g[12] & 0xFFFFFFFF, e.g[1], [e.g[i] for i in range(13, 32)])) or 0
    def file(s, e):
        t = e.rd(e.g[3] & 0xFFFFFFFF, 60).split(b'\0')[0].decode(); s.asked.append(t); return 0x20 if t.startswith(n['folder']) and t[len(n['folder']):] in s.there else 0xFFFFFFFFFFFFFFFF
    def spoil(s, r):
        for i in [0] + list(range(4, 13)): s.E.g[i] = 0xDEAD0000DEAD0000 + i
        return r
    def gate(s, row, last):
        E = s.E; s.asked.clear(); s.went.clear(); a, b = 0x1122334455660000 | (row & 0xFF) << 8 | last & 0xFF, 0x99AABBCC00010000
        for i in range(13, 32): E.g[i] = 0x5000 + i
        E.call(n['gate'], a, b); ok = len(s.went) == 1 and s.went[0][:2] == (a, b) and s.went[0][2] == 0xDEAD0000 and s.went[0][3] == 0x70010000 and s.went[0][4] == [0x5000 + i for i in range(13, 32)]
        return s.which(), ok
    def which(s):
        now = [s.E.u(a) for a, _, _ in words]; return 'his' if now == [w[1] for w in words] else 'hers' if now == [w[2] for w in words] else 'mixed'


check('the words the patch changes stand in the program as the sheet says', all(struct.unpack_from('>I', image, a - 0x82000000)[0] == b for a, b, _ in words))
g = Game(); r = [(row, last, *g.gate(row, last)) for row in range(-1, 12) for last in (0xFF, 0, 1, 12, 14)]
check('no boss row (-1 to 11) with any other look byte changes anything, and the gate goes on with everything as it was', all(x[2:] == ('his', True) for x in r) and not g.asked, [x for x in r if x[2:] != ('his', True)][:4])
r = [(row, *g.gate(row, 13)) for row in range(-1, 12)]; check('her look byte: only row 7 gets her body; the row after it has his names again', [x[0] for x in r if x[1] == 'hers'] == [7] and all(x[2] for x in r), r)
steps = [g.gate(7, 13)[0], g.gate(7, 13)[0], g.gate(7, 0xFF)[0], g.gate(7, 13)[0], g.gate(6, 0xFF)[0], g.gate(7, 13)[0], g.gate(1, 0xFF)[0]]; check('Mother Brain twice, Dulk Fakis, Mother Brain, his other form, Mother Brain, De Ragan: %s' % steps, steps == ['hers', 'hers', 'his', 'hers', 'his', 'hers', 'his'])
for f in look['files']:
    g = Game([x for x in look['files'] if x != f]); w = g.gate(7, 13); check('without %s: Dulk Fakis stands there, the gate goes on' % f, w == ('his', True))
g = Game([]); check('without all three: the same', g.gate(7, 13) == ('his', True) and g.asked == [n['folder'] + look['files'][0]])
for p in look['packages']:
    g = Game(); g.gate(7, 13); g.E.w(LOADED + 4 * p, 1); a = g.gate(7, 0xFF); g.E.w(LOADED + 4 * p, 0); b = g.gate(7, 0xFF); h = Game(); h.E.w(LOADED + 4 * p, 2); c = h.gate(7, 13)
    check('package %d still loaded: the names stay whole as they are, then change once it is gone' % p, a == ('hers', True) and b == ('his', True) and c == ('his', True), (a, b, c))
# the health bar's name
for now, row, want in ((7, 13, bar), (7, 0xFF, None), (1, 0xFF, None)):
    g = Game(); g.gate(now, row); got = []; g.E.hook[0x8226B000] = lambda e: got.append((e.g[3] & 0xFFFFFFFF, e.g[4] & 0xFFFFFFFF)) or 0; g.E.hook[n['text']] = lambda e: got.append(('text', e.g[3], e.g[4], e.g[5])) or 0x12345678; E = g.E
    E.wr(0x8263A000, image[0x63A000:0x63B000]); E.call(0x82172C60, 0x50000000, now); t = E.rd(bar, 26).decode('utf-16-be').split('\0')[0]
    check('the health bar of row %d, look %d: %s' % (now, (row + 1) & 0xFF, t if want else 'the text table\'s own line'), got == [(0x50000000, bar)] and t == look['name'] if want else got == [('text', 0, 0, now), (0x50000000, 0x12345678)], got)

if len(sys.argv) > 3:
    ARCH = [{x[1]: x for x in P.unpack(open(os.path.join(sys.argv[2], f), 'rb').read())[0]} for f in look['files']]; HIS = {x[1]: x for x in P.unpack(open(sys.argv[3], 'rb').read())[0]}; E = Game().E; E.wr(n['data_address'], data)
    U = lambda a: struct.unpack_from('>I', data, a - n['data_address'])[0] if a >= n['data_address'] else struct.unpack_from('>I', image, a - 0x82000000)[0]; S = lambda a: (data[a - n['data_address']:] if a >= n['data_address'] else image[a - 0x82000000:a - 0x82000000 + 80]).split(b'\0')[0].decode('latin1')
    new = {a: c for a, _, c in words}; W = lambda a: new.get(a, U(a)); u = lambda b, o: struct.unpack_from('>I', b, o)[0]; pk = dict(zip(look['packages'], ARCH)); row = lambda r, o: W(n['packages'] + 0x34 * r + o); miss = []; seen = []

    def asked(r, what, i, end):
        if i == 0xFFFFFFFF: return
        name = S(U(row(r, what) + 4 * i)); seen.append(name); f = pk[r].get(name); f and name.endswith(end) or miss.append((r, name)); return f
    parts, count = W(n['class_parts'] + 8), W(n['class_parts'] + 0xC); bones = []
    for k in range(count):
        q = [U(parts + 0x38 * k + 4 * i) for i in range(14)]; asked(q[2], 4, q[0], '.ynj'); b = asked(q[2], 0x14, q[1], '.yna'); asked(q[4], 0xC, q[3], '.ynt'); asked(q[6], 0x1C, q[5], '.ynv'); q[7] != 0xFFFFFFFF and asked(q[8], 0x2C, q[7], '.ynr'); r = u(b[2], 8); bones.append([P.File(b[2], 0, []).s(u(b[2], u(b[2], r + 8) + 8 * i + 4)) for i in range(u(b[2], r + 4))])
        if q[11] != 0xFFFFFFFF and (not q[12] or S(q[12]) not in bones[q[11]]): miss.append(('part %d hangs on' % k, S(q[12])))
    for o in (0x10, 0x18, 0x20): asked(U(n['class_parts'] + o + 4), 0x2C, U(n['class_parts'] + o), '.ynr')
    for r in look['packages']:
        for i in range(row(r, 0x28)): asked(r, 0x24, i, '.ynm')
    check('all %d names the loader asks for are in her files, and every part hangs on a bone that is there' % len(set(seen)), not miss, miss)
    OWN = {('MotTblDulkFakis1ArmL', 18), ('MotTblDulkFakis1ArmL', 19)}      # Sega's own: her left arm's last two flinches are the right one's motions
    H = {P.mhash(x): x for a in ARCH for x in a if x.endswith('.ynm')}; lost = []; rows_ = 0
    for t in ('MotTblDulkFakis1', 'MotTblDulkFakis1ArmL', 'MotTblDulkFakis1ArmR', 'MotTblDulkFakis1Tentacle'):
        b, h = ARCH[1][t + '.ynr'][2], HIS[t + '.ynr'][2]; r, q = u(b, 8), u(h, 8); rows_ += b[r + 4]
        if b[r + 4] != h[q + 4]: lost.append(t)
        for i in range(b[r + 4]):
            if u(b, u(b, r) + 24 * i) not in H: lost.append((t, i))
            if b[u(b, r) + 24 * i:][:24] != h[u(h, q) + 24 * i:][:24] and (t, i) not in OWN: lost.append((t, i, 'not as his'))
    check('her %d motion rows stand as his do, each with its motion in the files' % rows_, not lost, lost)
    ask = {0: ['Chest_02', 'Chest_02_Point', 'L_Finger_05', 'L_Finger_06', 'R_Finger_05', 'L_long_arm_a_02_point', 'R_long_arm_a_02_point'], 1: ['L_long_arm_b_04', 'L_long_arm_b_05'], 2: ['R_long_arm_b_04', 'R_long_arm_b_05'], 3: ['shokushu07'], 4: ['shokushu07']}
    check('the twelve bones his program asks for by name are on the parts it asks', all(b in bones[p] for p, l in ask.items() for b in l), [(p, b) for p, l in ask.items() for b in l if b not in bones[p]])
    b = ARCH[1]['ParamLocalDulkFakis_1.ynr'][2]; T = P.File(b, 0, []); r = u(b, 8); wrong = []; many = 0
    for base, size, c in ((u(b, r + 4), 0x40, u(b, r + 8)), (u(b, r + 12), 0x58, u(b, r + 16))):
        for k in range(c):
            for a, o in ((0xC, 0x10), (0x24, 0x28)):
                part, at = u(b, base + size * k + a), u(b, base + size * k + o); many += at != 0
                if part >= count or at and T.s(at) not in bones[part]: wrong.append((k, part, at and T.s(at)))
    check('her %d named hit points and attack shapes are on bones of their parts' % many, not wrong and u(b, r + 8) == 17, wrong)
    fx = [S(struct.unpack_from('>I', image, 0x748588 + 4 * i)[0]) for i in range(17)]; check('the 17 effects of the class are in her files: %s ...' % fx[:2], all(any(x.startswith(f.rsplit('.', 1)[0] + '.dat') for x in ARCH[1]) for f in fx), [f for f in fx if f.rsplit('.', 1)[0] + '.dat' not in ARCH[1]])
print('boss looks ok' if not bad else 'FAIL %d' % len(bad)); sys.exit(bool(bad))
