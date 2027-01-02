"""Getting on the airboard and shooting, run in the game's own code on the memory of a real ride (added 2026-12-30, the user: "does not work for shooting"; dev tool, reads only): the player, their weapons and the vehicle are the game's own objects, not made up.
Asked is what no made-up bench could show: who puts the weapon away. The memory: a folder with idx.json ([[address, bytes, place in mem.bin]]) and mem.bin, saved while the player sat on EF3 with the gun put away.
usage: python -X utf8 tools/rider_gun_live_test.py <folder> [old]      old: with the patch that was in the game then, to see the fault"""
import bisect, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, rider_gun_patch as R      # noqa: E402
V = {k: x['value'] for k, x in R.sheet()['values'].items()}
DIR, OLD = sys.argv[1], 'old' in sys.argv[2:]; IDX = sorted(json.load(open(os.path.join(DIR, 'idx.json')))); MEM = open(os.path.join(DIR, 'mem.bin'), 'rb'); FROM = [i[0] for i in IDX]; bad = []
def ok(what, good, more=''): print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:400])); bad.extend([] if good else [what])
class Live(ppc_emu.Emu):
    def page(s, p):
        if p not in s.pg:
            a = p * 0x1000; k = bisect.bisect_right(FROM, a) - 1
            if k >= 0 and a < IDX[k][0] + IDX[k][1]: MEM.seek(IDX[k][2] + a - IDX[k][0]); s.pg[p] = bytearray(MEM.read(0x1000).ljust(0x1000, b'\0'))
        return ppc_emu.Emu.page(s, p)
class Hooks(dict):
    """the console's own functions do nothing and say 0"""
    def __init__(s, e, d): super().__init__(d); s.e = e
    def __contains__(s, pc): return dict.__contains__(s, pc) or 0x826FE000 <= pc < 0x82700400 and s.e.u(pc) == 0x44000042
    def __getitem__(s, pc): return dict.__getitem__(s, pc) if dict.__contains__(s, pc) else lambda E: 0
B = Live(None); PL = B.u(0x828F93C0); EF3 = 0xEF3; VEH = B.call(0x82224B50, EF3) & 0xFFFFFFFF; NEW = [(a, v if isinstance(v, bytes) else struct.pack('>I', v)) for n, a, v, w, y in R.rows()]
BAG = B.call(0x8222D1F0, PL); GUNS, SWORD = {}, 0
for i in range(B.call(0x8224C098, B.u(BAG + 8))):
    it = B.call(0x8224B358, BAG, i) & 0xFFFFFFFF; code = B.rd(B.call(0x821C7BD0, it), 4) if it else b'\0'
    if code[0] == 1:
        if B.u(it) == R.GUNS and code[1] in (0x13, 0x14, 0x17): GUNS[{0x13: 'twin handguns', 0x14: 'handgun', 0x17: 'machinegun'}[code[1]]] = (it, i)
        elif B.call(B.u(B.u(it) + 0x4C), it) == 0: SWORD = (it, i)
print('player %X, vehicle %X of kind %d, their weapons:' % (PL, VEH, B.u(VEH + 0x1F0)), {n: B.rd(B.call(0x821C7BD0, it), 4).hex() for n, (it, i) in GUNS.items()}, 'and in the right hand', B.rd(B.call(0x821C7BD0, SWORD[0]), 4).hex())
def world(state, marks, gun='machinegun', sword=False, on=False):
    """the gun in the hand again, as it was before getting on; what leaves for the server is caught, the rest the game answers itself"""
    e = Live(None); e.gun = GUNS[gun][0]; e.names = {GUNS[gun][1]: 'gun', SWORD[1]: 'sword'}
    for it, h in ((e.gun, 1), (SWORD[0], 0)) if sword else ((e.gun, 1),): e.w(PL + 0x2DC + 4 * h, it); e.w(it + 0x21, 3, 1); e.w(it + 8, e.u(it + 8, 2) | 8, 2)
    e.w(e.gun + 0x6F, 0, 1); e.wr(0x61000000, b'\2' + bytes(255)); e.w(e.gun + 0x7C, 0x61000000)      # as 821DD830 leaves it when it is taken out: may be used, its bullet's file loaded
    for o in (0x234, 0x634): e.w(PL + o, marks)
    e.w(PL + 0x214, state, 1); e.w(PL + 0x394, EF3 if on else 0xFFFFFFFF); e.w(PL + 0x630, 0xFFFFFFFF); e.w(PL + 0x6A8, 0 if on else VEH); e.away, e.net = [], []; send = lambda E: e.net.append(bytes(E.rd(E.g[3] & 0xFFFFFFFF, 0x40))) or 0
    e.hook = Hooks(e, {0x822463F0: lambda E: e.away.append(e.names.get(E.g[4] & 0xFF, E.g[4])) or 1, 0x82205218: send, 0x8220ABB8: send})
    if not OLD:
        for a, room in R.PLACES: e.wr(a, bytes(room))
        for a, d in NEW: e.wr(a, d)
    return e
target = lambda e, at: (at + (e.u(at) & 0x3FFFFFC) - (0x4000000 if e.u(at) & 0x2000000 else 0))
for gun in ('machinegun', 'handgun'):
    for sword in (False, True):
        for marks in (2, 0):
            e = world(1, marks, gun, sword); e.call(target(e, 0x8223FF38), PL); first = list(e.away); e = world(0xC, marks, gun, sword); e.call(0x82245588, PL, EF3, 0, 0, 0, 0, 0); want = ['sword'] if sword else []
            ok('%s%s, %s: the button puts away %s' % (gun, ' beside a sword' if sword else '', 'ready to shoot' if marks else 'not ready', want or 'nothing'), first == want, first); ok('   the server says yes: %s, riding, the gun in the hand and its moves loaded' % (want or 'nothing'), e.away == want and e.u(PL + 0x214, 1) == 0xD and e.u(PL + 0x394) == EF3 and e.u(PL + 0x2E0) == e.gun, (e.away, hex(e.u(PL + 0x214, 1))))
e = world(0xC, 2, 'twin handguns'); e.call(0x82245588, PL, EF3, 0, 0, 0, 0, 0); ok('twin handguns: put away as ever', e.away == ['gun'], e.away)
e = world(0xC, 2); e.w(VEH + 0x1F0, 0); e.call(0x82245588, PL, EF3, 0, 0, 0, 0, 0); ok('on a bike: put away as ever', e.away == ['gun'], e.away)
def quiet(state, what, f, *r): e = world(state, 2, on=True); e.call(f, *r); return [] if not e.away else [(what, hex(state), e.away)]
late = [x for st in (0xD, 0xF) for n, f in (('own frame', 0x82242168), ('palette', 0x8223F570), ('moves', B.u(B.u(PL) + 0x28C)), ('riding', 0x822319A0), ('riding 2', 0x82231A20)) for x in quiet(st, n, f, PL)]; ok('nothing else puts it away on the ride', not late, late)
for gun in ('machinegun', 'handgun'):
    e = world(0xF, 0, gun, on=True); pad = e.u(PL + 0x6D4); e.w(pad + 8, 1); shots = []
    for n in range(4):
        e.w(pad + 0xC, int(n > 1)); e.w(pad + 0x1C, int(n > 1), 1); e.w(PL + 0x234, e.u(PL + 0x634)); e.call(0x82240238, PL); shots += [x for x in e.net if x[4:6].hex() == '010f' and x[0x34] == 1]; e.net.clear()      # +234: the game hears its own mark (0104)
    ok('%s, X on the ride, two frames after getting on: one shot leaves (010F kind 1)%s' % (gun, ', the stream\'s mark is set' if gun == 'machinegun' else ''), len(shots) == 1 and (gun != 'machinegun' or e.u(PL + 0x634) & 0x20), (len(shots), hex(e.u(PL + 0x634))))
if not OLD:
    # and every game that hears it: the shot is made on the player's own gun object, with the heading of the aim, the player's given back
    e = world(0xF, 2, 'handgun', on=True); pad = e.u(PL + 0x6D4); e.w(pad + 8, 1); e.w(pad + 0xC, 1); e.call(0x82240238, PL); m = next((x for x in e.net if x[4:6].hex() == '010f'), None); shot = []; at = e.u(e.u(e.gun) + 0x130); was = e.u(PL + 0x124)
    e.hook.__dict__['e'] = e; dict.__setitem__(e.hook, at, lambda E: shot.append((E.g[3] & 0xFFFFFFFF, E.u(PL + 0x124))) or 1); dict.__setitem__(e.hook, 0x821F9F80, lambda E: shot.append('aiming move') or 0)
    e.wr(0x61002000, m); e.call(0x82236C10, 0x61002000); ok('every game makes the shot on the gun in the hand and lays the aiming move', shot[:1] == [(e.gun, struct.unpack('>I', m[0x38:0x3C])[0])] and 'aiming move' in shot and e.u(PL + 0x124) == was, shot)
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
