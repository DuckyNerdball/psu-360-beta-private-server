"""Runs the planets behind Clad 6's counter in the game's own code (added 2026-12-27): the counter's own steps (82389C20), our pieces (tools/counter_patch.py scene, begin, turn) and the planet screen's own camera and ring
(82394248, 82186088, 82393D60, 82394988, 82393DD0), on the lists a server sent and made-up windows (tools/counter_patch_test.py). usage: python -X utf8 tools/infinity_counter_test.py <psu_demo.pe> <folder of packs>
<xa_planet_clad6.nbl> <the beta's xa_planet_all.nbl>. 
The folder of packs = the counter's whole list as a server sends it (89 missions; every planet must have some, a bare practice server has none for Moatoob): E:/psu-work/travel/packs360, made with
  python -X utf8 tools/counter_packs.py 360 E:/psu-work/travel/missions360.json                                                     (only reads the player's database)
  bash tools/counter_packs.sh <PSUPrivateServer.exe> E:/psu-work/travel/missions360.json E:/psu-work/travel/packs360 <the game's DATA>
again after the counter's missions or menus change. The loading of the planets' file by the game's own code: E:/psu-work/travel/emu3.py and draw/ctor.py; a game that hangs there: tools/psuteam/testtravel/counterhang.py."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + '/counter_patch_test.py', encoding='utf-8').read(); exec(compile(src[:src.index("rows = {r['id']: r for r in sheet['rows']")], 'counter_patch_test', 'exec'))
import copy, pspi_enemies as P; from infinity_counter import Model, back_of
N = sheet['scene']; AT = counter_patch.build(sheet)[1]; X = C['scene_state']; CO, DISP, CAM, VIEW, ORBIT, PLANETS, BODY = 0x52000000, 0x53000000, 0x53100000, 0x53110000, 0x53120000, [0x53200000 + 0x1000 * i for i in range(5)], 0x53300000
Only.RUN = Only.RUN + [(0x82389C20, 0x82389F38), (0x82389A30, 0x82389A80), (0x82394248, 0x823942F8), (0x82394988, 0x82394A38), (0x82394BC8, 0x82394C40), (0x82393D60, 0x82393E08), (0x82394138, 0x82394178), (0x82184398, 0x82184600), (0x82186088, 0x82186140), (0x821859B8, 0x82185A48), (0x825F2E70, 0x825F2F70), (0x825B3340, 0x825B3400), (0x82606B48, 0x82606B90), (0x82606EF0, 0x82606F28), (0x8263A580, 0x8263A620)]
f = lambda E, a: struct.unpack('>f', E.rd(a, 4))[0]; string = lambda E, a: E.rd(a, 60).split(b'\0')[0].decode()


class Counter(Screen):
    """The counter itself in front of its list: opened, a frame at a time, closed."""
    def __init__(s, there=True, memory=True, fps=60):
        Screen.__init__(s); E = s.E; h = E.hook; s.there, s.memory, s.cursor, s.told, s.made = there, memory, 0, [], []; s.fps = fps
        E.wr(0x82714400, image[0x714400:0x714420]); E.w(0x82714404, fps); E.wr(0x8203A000, image[0x3A000:0x3B000]); E.wr(0x820AAE00, image[0xAAE00:0xABF00]); E.wr(0x82763900, image[0x763900:0x763A00]); E.wr(0x8274113C, image[0x74113C:0x741140]); E.w(0x828F9588, 0x5E000000)
        keep = lambda what, r=0: (lambda e: spoil(e, (s.told.append((what, e.g[3] & 0xFFFFFFFF, e.g[4] & 0xFFFFFFFF)), r(e) if callable(r) else r)[1]))
        h[C['file_there']] = lambda e: spoil(e, (s.told.append(('there?', string(e, e.g[3]))), 0x20 if s.there else 0xFFFFFFFFFFFFFFFF)[1])
        h[C['lights']] = keep('lights', 0x5E100000); h[C['alloc_task']] = lambda e: spoil(e, DISP if e.g[3] == 0xF0 and s.memory else 0x53400000 if e.g[3] != 0xF0 else 0)
        h[C['planets']] = lambda e: spoil(e, (s.made.append((e.g[4] & 0xFFFFFFFF, string(e, e.u(0x8274113C)))), [e.w(DISP + 0x34 + 4 * i, x) for i, x in enumerate(PLANETS)], e.g[3])[2])
        def camera(e): s.told.append(('camera', e.g[3] & 0xFFFFFFFF, e.g[4])); e.w(0x8290EA4C, CAM); e.w(CAM + 0x20, VIEW); e.w(CAM + 0x24, ORBIT); e.w(VIEW + 4, BODY); e.wr(BODY, bytes(0x130)); return spoil(e, 1)
        h[C['camera']] = camera; h[0x8226A148] = keep('goes'); s.opening = lambda e: spoil(e, (s.told.append(('sent', e.u(e.g[3] + 4, 1) << 8 | e.u(e.g[3] + 5, 1))), 0)[1]); s.sends(s.opening)
        h[0x82389658] = lambda e: spoil(e, (e.w(e.g[3] + 4, 0x17, 1), e.w(e.g[3] + 5, 0x10, 1), e.g[3])[2])
        h[C['alloc_archive']] = keep('archive for', 0x444); h[C['archive']] = lambda e: spoil(e, (s.told.append(('loads', string(e, e.g[4]))), 0x555)[1]); h[C['archive_load']] = lambda e: spoil(e, 0); h[C['archive_state']] = lambda e: spoil(e, 1); h[C['archive_file']] = lambda e: spoil(e, 0x52020000); h[C['textures_size']] = lambda e: spoil(e, 0x100); h[C['alloc']] = lambda e: spoil(e, 0x52030000); h[C['textures_list']] = lambda e: (e.w(e.g[3], e.g[5]), spoil(e, 0))[1]
        h[0x82392CA8] = keep('map', 0x52010000); h[0x82392A68] = lambda e: spoil(e, 2); h[0x8238C440] = lambda e: spoil(e, 0x54F00000); h[0x8F000500] = lambda e: spoil(e, s.cursor); h[0x8F000600] = lambda e: spoil(e, 5); E.w(0x52010000, 0x52011000); E.w(0x52011024, 0x8F000600); E.w(0x50320000 + 0xF8, 0x8F000500)
    def sends(s, f):
        for a in (0x8220C148, 0x8220C1F8): s.E.hook[a] = f
    def enter(s, background):
        E = s.E; E.wr(CO, bytes(0x100)); E.w(CO + 0xC8, -1, 8); E.w(0x8290E8DC, CO); s.frame(); assert s.told.pop() == ('sent', 0x1710) and E.u(CO + 0x20) == 1; s.frame(); E.w(0x55000000 + 0x2C, background, 1); E.call(0x82389A30, 0x55000000); assert E.u(CO + 0x20) == 2
        for _ in range(4): s.frame()
        assert E.u(CO + 0x20) == 6, E.u(CO + 0x20)
        # from here on the list's own requests, as counter_patch_test has them
        def send(e): k = {0x05: 0x0C05, 0x0F: 0x0C0F}.get(e.u(e.g[3] + 5, 1), 0); s.sent = (e.u(e.g[3] + 0x2C) if k == 0x0C05 else 0, k); return spoil(e, 0)
        s.sends(send); s.open(); s.sends(send)
    def frame(s, n=1):
        for _ in range(n): s.E.call(AT['scene'] if N['on'] else AT['frame'], CO)
    def leave(s):
        E = s.E; went = []; E.hook[C['close'] + 4] = lambda e: went.append(e.g[3] & 0xFFFFFFFF) or 0; E.hook.setdefault(C['archive_out'], lambda e: spoil(e, 0)); E.lr = 0; E.call(C['close'], CO); assert went == [CO]; s.windows.clear(); s.E.w(LIST + 0x50, -1, 8); s.sends(s.opening)
    def on(s, name): s.cursor = s.names().index(name)
    ring = property(lambda s: s.E.u(PLANETS[0] + 0xD4)); scene = property(lambda s: s.E.u(X))
    def eye(s): return [f(s.E, BODY + 0xEC + 4 * i) for i in range(3)]
    def away(s): return math.dist(s.eye(), N['look_at'])


rows = {r['id']: r for r in sheet['rows'] if r['counter'] == N['counter']}; top = [r for r in sorted(rows.values(), key=lambda r: r['order']) if not r['in']]
FRONT = lambda art: N['fronts'][art]; near = lambda a, b, d=.02: abs(a - b) <= d
for fps in (60, 30):
    s = Counter(fps=fps); s.enter(8); E = s.E
    if fps == 60:
        check('the file is looked for first, then loaded as the screen\'s own: %s' % s.made, [t for t in s.told if t[0] == 'there?'] == [('there?', 'D:\\DATA\\' + N['file'])] and s.made == [(CO, N['file'])] and string(E, E.u(0x8274113C)) == 'xa_planet_all.nbl')
        check('lights and camera (the eighth) as the spaceport\'s, no flat picture and no map', ('lights', 0x5E000000, 3) in s.told and ('camera', CO, 8) in s.told and not [t for t in s.told if t[0] in ('loads', 'map')] and E.u(CO + 0x24) == 0, s.told)
        s.frame(); p = math.radians(0x1280 * 360 / 65536); want = [0, -215 + 1060 * math.sin(p), 100000 + 1060 * math.cos(p)]
        check('Infinity\'s camera, ten times as large: the eye at %s, 60 degrees' % [round(x, 1) for x in s.eye()], all(near(a, b, .1) for a, b in zip(s.eye(), want)) and E.u(BODY + 0xDC) == 0x2AAA and [f(E, BODY + 0xF8 + 4 * i) for i in range(3)] == N['look_at'], (s.eye(), want))
        check('the sky stands at the eye, the planets at the ring\'s turn', all(near(f(E, PLANETS[4] + 0xC4 + 4 * i), s.eye()[i], .01) for i in range(3)) and {E.u(x + 0xD4) for x in PLANETS[:4]} == {s.ring} and f(E, PLANETS[0] + 0xCC) == 100000)
    bad_ = []; took = []
    for r in top + top[:1]:
        s.on(r['name']); was = s.ring; n = 0; seen_ = [was]
        while s.ring != FRONT(r['background']) and n < 200: s.frame(); n += 1; seen_.append(s.ring)
        turned = sum(((b - a + 0x8000) & 0xFFFF) - 0x8000 for a, b in zip(seen_, seen_[1:])); took.append((r['name'], round(turned * 360 / 65536), n)); s.frame(3); s.ring == FRONT(r['background']) or bad_.append(r['name'])
    check('%d frames a second: the planet under the cursor comes to the front, a quarter at a time: %s' % (fps, took), not bad_ and [abs(t[1]) for t in took] == [0, 90, 90, 90, 0, 90] and max(t[2] for t in took) <= fps / 5, (bad_, took))
s = Counter(); s.enter(8); E = s.E
def settle(): s.frame(60); return round(s.away()), s.ring
planet = next(r for r in top if r['background'] == 3); s.on(planet['name']); a = settle(); s.choose(planet['name']); b = settle(); kinds = s.names(); s.cursor = len(kinds) - 1; c = settle(); s.choose(kinds[0]); d = settle(); s.choose(s.names()[0]); e = settle(); s.b(); s.b(); g = settle(); s.b(); s.on(top[0]['name']); i_ = settle()
check('%s: 106 away before the planets and the kinds, 96 before the missions and their ranks, B back: %s' % (planet['name'], (a, b, c, d, e, g, i_)), a == b == c == g == (1060, FRONT(3)) and d == e == (960, FRONT(3)) and i_ == (1060, FRONT(1)))
s.on(planet['name']); s.choose(planet['name']); s.choose(s.names()[0]); settle(); s.E.w(BROKER + 0x38, 0); x = settle(); check('while the server is asked for a list all stays as it is', x == (960, FRONT(3)), x)
def shut(t): return ('goes', CAM, 0) in [(k[0], k[1], 0) for k in t] and E.u(0x8290EA4C) == 0 and not any(E.u(X + o) for o in (0, 4)) and not any(E.u(S + o) for o in (0, 4, 8, 12, 20, 24, 28))
s.told.clear(); s.leave(); check('the counter ends (a mission taken, the party\'s start, leaving): the camera goes, nothing stays behind', shut(s.told) and len([t for t in s.told if t[0] == 'goes']) == 1, s.told)
more = []
for k in range(3): s.bring(0); s.made.clear(); s.cursor = 0; s.enter(8); s.frame(5); more.append((s.made == [(CO, N['file'])], s.ring == FRONT(1), round(s.away()))); s.on(top[3]['name']); settle(); s.told.clear(); s.leave(); more.append(shut(s.told))
check('opened again and again: new planets each time, Parum in front, nothing left', more == [(True, True, 1060), True] * 3, more)
s = Counter(); E = s.E; E.wr(CO, bytes(0x100)); s.frame(2); s.leave(); check('left before the server said which picture: nothing was made, nothing goes', not s.made and not [t for t in s.told if t[0] == 'goes'])
for what, o in (('a game without the file', dict(there=False)), ('no memory for it', dict(memory=False))):
    s = Counter(**o); s.enter(8); E = s.E; first = [t for t in s.told if t[0] in ('loads', 'map')]; s.told.clear(); s.on(planet['name']); s.choose(planet['name']); s.frame(3); then = [t for t in s.told if t[0] == 'loads']
    check('%s: the flat pictures as before (%s, then %s)' % (what, first and first[0][1], then and then[0][1]), not s.made and not s.scene and first[0] == ('loads', 'xf_DC_map_colony.nbl') and first[1][0] == 'map' and then == [('loads', 'xf_DC_map_newdyz.nbl')] and E.u(CO + 0x40) == 3, (first, then))
# every other counter: the same steps as without the scene
def through(on):
    global C, AT, N, sheet
    keep = sheet; sheet = copy.deepcopy(sheet); sheet['scene']['on'] = on; N = sheet['scene']; AT = counter_patch.build(sheet)[1]; C = counter_patch.numbers(sheet) if on else {**counter_patch.numbers(keep), 'on': False}; out = []
    for bg in (0, 1, 2, 3): s = Counter(); s.enter(bg); s.on(planet['name']); s.choose(planet['name']); s.frame(40); s.leave(); out.append((s.told, s.made, s.E.rd(CO, 0x60)))
    sheet = keep; N = sheet['scene']; AT = counter_patch.build(sheet)[1]; C = counter_patch.numbers(sheet); return out
a, b = through(True), through(False); check('counters with a picture of their own do the same, step for step, with the scene and without it', a == b and all(not x[1] for x in a), [(x[0][:6], y[0][:6]) for x, y in zip(a, b) if x != y][:1])
# the file and the sheet agree: what is in front at each turn, by the pictures each body wears
if len(sys.argv) > 3:
    F = {n: (b, p) for _, n, b, p, _ in P.unpack(open(sys.argv[3], 'rb').read())[0]}; WEARS = {0: 'site6_01', 1: 'ad_palm_pl', 2: 'motavia_texrend_fix02_pl', 3: 'newdayz_texrend_fix_B_pl'}
    def fronts(fr):
        got = {}
        for art, turned in enumerate(fr):
            for n in ('center_g', 'center_mot', 'center_new', 'center_palm'):
                m = Model(*F[n + '.ynj']); at = [struct.unpack_from('>3f', r, 0xC) for r in m.nodes()[:3]]; x, _, z = (sum(c) for c in zip(*at[:2])) if n != 'center_mot' else at[2]; t = turned * math.pi / 32768
                if near(-x * math.sin(t) + z * math.cos(t), 600, 2): names = P.names_of(P.File(F[n + '.ynt'][0], 0, [])) if 0 else F[n + '.ynt'][0]; got[art] = next(k for k, w in WEARS.items() if w.encode() in names)
        return got
    g = fronts(N['fronts']); check('in the file, each turn brings its own body to the front: %s' % g, g == {k: k for k in range(4)}); check('   and wrong turns are noticed', fronts(N['fronts'][::-1]) != {k: k for k in range(4)})
    import model_check
    # what each model says to the checker, and once a broken one, to see that it would tell
    said = {n: [c for c in model_check.check(b) if not c.startswith('note')] for n, (b, _) in F.items() if n.endswith('.ynj')}; hurt = bytearray(F['center_g.ynj'][0]); root = struct.unpack_from('>I', hurt, 8)[0]; struct.pack_into('>I', hurt, struct.unpack_from('>I', hurt, root + 28)[0], 7)
    check('its five models are sound, a broken one is noticed', len(said) == 5 and not any(said.values()) and [c for c in model_check.check(bytes(hurt)) if not c.startswith('note')], said)
if len(sys.argv) > 4:
    # against the beta's own file: every point of its planets is the same bytes, only the nodes differ; the sky's points only wider
    G = {n: (b, p) for _, n, b, p, _ in P.unpack(open(sys.argv[4], 'rb').read())[0]}
    def pts(b, p): m = Model(b, p); r = m.root; return [bytes(m.b[m.u(i + 16):m.u(i + 16) + m.u(i + 8) * m.u(i + 12)]) for k in range(m.u(r + 24)) for i in [m.u(m.u(r + 28) + 8 * k + 4)]]
    same = {(a, b): pts(*F[a + '.ynj']) == pts(*G[b + '.ynj']) for a, b in (('center_palm', 'center_palm'), ('center_new', 'center_mot'), ('center_mot', 'center_new'))}
    check('Parum, Moatoob and Neudaiz are the beta\'s own, point for point: %s' % list(same), all(same.values()) and F['center_palm.ynj'][0] == G['center_palm.ynj'][0]); check('   and another planet is noticed', pts(*F['center_new.ynj']) != pts(*G['center_new.ynj']))
    import nbl; pic = lambda path: {f['name']: t['body'][f['pos']:f['pos'] + f['size']] for t in [nbl.textures(path)] for f in t['files']}; x, y = pic(sys.argv[3]), pic(sys.argv[4]); both = set(x) & set(y)
    check('and their %d pictures too' % len(both), len(both) == 14 and all(x[n] == y[n] for n in both), (len(both), sorted(set(x) ^ set(y))))
print('infinity counter ok' if not bad else 'FAIL %d' % len(bad)); sys.exit(bool(bad))
