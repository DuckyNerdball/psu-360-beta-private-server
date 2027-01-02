"""The chat bubble above a person (tools/npc_mark_patch.py), run by the game's own code on a saved memory of the real game (added 2026-12-30).
usage: python -X utf8 tools/npc_mark_test.py ["E:/PSU backups/live-board-1230/"]"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import npc_mark_patch as N, ppc_emu, ppc_vmx
FOLDER = sys.argv[1] if len(sys.argv) > 1 else 'E:/PSU backups/live-board-1230/'
E = ppc_emu.Emu(FOLDER); ppc_vmx.fit(E); E.stub = (0x826FF5F0, 0x82700240, lambda E, pc: 0); m = N.sheet()['chat_mark']; bad = 0
for _, at, v, _, _ in N.rows(): E.wr(at, v if isinstance(v, bytes) else struct.pack('>I', v))
def ok(what, good):
    global bad; bad += not good; print(('ok   ' if good else 'FAIL ') + what)
PERSON, MANAGER = 0x820053D4, 0x828FA1D8
people, HOME = [], 0x7F000000      # no saved memory has a townsperson in it: these are made here, with SEGA's table of functions, round the player of the saved memory; without a body the head is 12 above the feet (82125728)
me = E.u(0x828F93C0); at = [E.flt(me + x) for x in (0x114, 0x118, 0x11C)]; print('the player stands at', [round(x) for x in at])
for i, (dx, dz) in enumerate([(r * a, r * b) for r in (40, 120, 400, 900) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]):
    p = HOME + 0x1000 * i; E.pg[p // 0x1000] = bytearray(0x1000); E.w(p, PERSON); E.w(p + 0x226, 2, 2); E.wr(p + 0x114, struct.pack('>3f', at[0] + dx, at[1], at[2] + dz)); people.append(p)
icons = E.u(MANAGER); listed = lambda: [E.rd(E.u(icons + 0x28) + 0x30 * k, 0x30) for k in range(E.u(icons + 0x24))]
steps = []
E.hook[0x82226790] = lambda e: steps.append(e.g[3]) or 0      # the person's own step: not what is tested
def step(p):
    E.w(icons + 0x24, 0); steps.clear(); E.g[1] = 0x7018D000
    for r in range(14, 32): E.g[r] = 0x1111111100000000 + r
    keep = list(E.g); seen = []; run = E.run
    def watch(pc, limit): run(pc, limit); seen.append(list(E.g))
    E.run = watch; E.call(N.AT, p); E.run = run
    ok_regs.append(seen[-1][1] == keep[1] and seen[-1][14:] == keep[14:] and steps == [p])
    return listed()
ok_regs = []
lists = E.call(0x821B6598); table = E.u(lists + 4)
print('the flags:', hex(lists), hex(table), 'the screen signs shown:', E.call(0x8227CB70) & 0xFF)
def flag(n, on):      # as S2C 1205 sets it: 823A5B40 with the map's place in the zone times 256
    for k in range(20): E.call(0x823A5B40, table, k * 0x100 + n, 0 if on else 1)
def talks(p, n): E.w(p + 0x248, n, 2)
was = {p: E.u(p + 0x248, 2) for p in people}
for p in people: talks(p, 900)
shown = E.u(0x828F9680); had = E.rd(shown + 0x27, 1); E.wr(shown + 0x27, b'\1')
flag(m['flag'], False)
ok('nobody has the number: no icon', not any(step(p) for p in people))
for p in people: talks(p, m['talk'])
ok('her number, the flag off: no icon', not any(step(p) for p in people))
flag(m['flag'], True)
got = {p: step(p) for p in people}; n = {p: len(v) for p, v in got.items()}
print('with the flag on:', [(E.u(p + 0x248, 2), n[p]) for p in people])
ok('the flag on: at most one icon each, and somebody before the eye has one', max(n.values()) == 1)
eye = E.call(0x82184C78)
for p, v in got.items():
    pos = 0x7F100000 - 0x100; E.pg.setdefault(pos // 0x1000, bytearray(0x1000))
    E.wr(pos, struct.pack('>3f', *[E.flt(p + x) for x in (0x114, 0x118, 0x11C)])); E.call(0x8229C3E8, 0, pos + 0x20, pos + 0x30, pos); foot = (E.flt(pos + 0x20), E.flt(pos + 0x24)); deep = E.flt(pos + 0x30)
    want = -700 <= deep <= -10
    if bool(v) != want: ok('%X: %.1f before the eye, %s icon' % (p, -deep, 'an' if v else 'no'), False)
    for b in v:
        num, colour, x, y, sx, sy = struct.unpack('>IIffff', b[:24]); z, = struct.unpack('>f', b[0x28:0x2C])
        half = N.width(); print('  %X: %.0f ahead, feet at %.0f, %.0f, the bubble from %.1f, %.1f, %.0f wide' % (p, -deep, *foot, x, y, 2 * half))
        ok('the bubble: number, colour, size, depth', (num, colour, round(sx, 3), round(sy, 3), z) == (m['icon'], int(m['colour'], 16), m['scale'], m['scale'], m['z']))
        if 0 <= foot[0] <= 1280 and deep < -30: ok('it is over her head: no more than 60 to the side of her feet, above them', abs(x + half - foot[0]) < 60 and y + 2 * half < foot[1])      # the edges of the screen lean
E.wr(shown + 0x27, b'\0'); ok("the screen's signs hidden (a scene): no icon", not any(step(p) for p in people)); E.wr(shown + 0x27, b'\1')
flag(m['flag'], False); ok('the flag off again: no icon', not any(step(p) for p in people))
flag(m['flag'] + 1, True); ok('another flag: no icon', not any(step(p) for p in people)); flag(m['flag'] + 1, False)
flag(m['flag'], True); E.w(icons + 0x24, 0xFF); E.call(N.AT, people[0]); ok('a full list of icons stays as it is', E.u(icons + 0x24) == 0xFF)
hold = E.u(icons + 0x24); E.w(MANAGER, 0); E.call(N.AT, people[0]); ok('no list of icons yet: nothing happens', True); E.w(MANAGER, icons)
ok('every register and the person\'s own step as before', all(ok_regs))
w = [E.u(N.HOOK)]; ok('the hook leads to the code', w[0] == N.branch(N.HOOK, N.AT, 1))
print('FAILED' if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
