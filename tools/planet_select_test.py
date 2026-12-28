"""What the game makes of the spaceport's files (added 2026-12-27). usage: python planet_select_test.py <folder with the bytes a practice server sent (tools/psuteam/testtravel/run.sh, OUT)> <psu_demo.pe> [the full game's DATA folder]
The finished script of each gate's spaceport is run by the game's own interpreter (825A5C58) with its own calls lobby.start, mes.select_win_custom_b and seq.change_quest (822F5678, 822F23F8, 822F75C0 -> 823063C8,
the 0807 made by 82306110): which planets are listed and shown first, every line of the second window, every way out, and the 0807 it ends in. The gates' settings and the quest file's flags and warps are compared with Sega's
own bytes in Extra Mode (xf_qe_off_extra_lobby01.afs). MOVIES='20107 70108': the shuttle's flights whose clips the server found (none on a practice server without a DATA folder). Last, scripts made wrong on purpose must fail."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import nbl; from ppc_emu import Emu
OUT, PE = sys.argv[1], open(sys.argv[2], 'rb').read(); T = json.load(open(HERE + '/../sheets/planet_select.json', encoding='utf-8')); Z = {r['id']: r for r in json.load(open(HERE + '/../sheets/zones.json', encoding='utf-8'))['rows']}
checks = []; ok = lambda what, good, more='': (checks.append(bool(good)), print(('ok   ' if good else 'FAIL ') + what + ('' if good else ': %r' % (more,))))[0]
MOVIES = [int(x) for x in os.environ.get('MOVIES', '').split()]; PLANETS = [p['id'] for p in T['planets']]; ROWS = T['rows']; OBJ, STACK, CODE, HEAP, SEQ = 0x40000000, 0x40010000, 0x40020000, 0x40100000, 0x40200000
def body(path): a = nbl.part(open(path, 'rb').read()); return {f['name']: a['body'][f['pos']:f['pos'] + f['size']] for f in a['files']}, a
def routines(b):      # script.bin: unpacked, then the routines' words and names, as 825A4128 walks them
    size, packed = struct.unpack('>II', b[:8]); t = nbl.prs(b[28:28 + packed], size); assert t[:4] == b'TSB2' and len(t) == size; n, m = struct.unpack('>II', t[4:12]); names = [t[12 + n + i:44 + n + i].split(b'\0')[0].decode() for i in range(0, m, 32)]; at = 12; R = {}
    while True:
        nxt = struct.unpack('>I', t[at:at + 4])[0]; clen, links = struct.unpack('>I', t[at + 36:at + 40])[0], struct.unpack('>I', t[at + 44:at + 48])[0]; w = list(struct.unpack('>%dI' % (clen // 4), t[at + 48:at + 48 + clen]))
        R[t[at + 4:at + 36].split(b'\0')[0].decode()] = w, {struct.unpack('>I', t[at + 52 + clen + 8 * i:at + 56 + clen + 8 * i])[0]: names[struct.unpack('>I', t[at + 48 + clen + 8 * i:at + 52 + clen + 8 * i])[0]] for i in range(links)}
        if not nxt: return R
        at = 12 + nxt
class Memory(Emu):      # the program's pages as they are asked for
    def page(s, p):
        o = p * 0x1000 - 0x82000000
        if p not in s.pg and 0 <= o < len(PE): s.pg[p] = bytearray(PE[o:o + 0x1000].ljust(0x1000, b'\0'))
        return Emu.page(s, p)
class Game:
    def __init__(s, words, links):
        s.e = e = Memory(None); s.log = []; s.waits = []; code = list(words)
        for at in links: assert code[at - 1] == 0x4C and links[at] == 'wait.frame_sync'; code[at] = HEAP
        e.wr(CODE, struct.pack('>%dI' % len(code), *code)); e.w(OBJ, OBJ + 0x800); e.w(OBJ + 0x80C, 0x7F000000); e.w(OBJ + 4, STACK); e.w(OBJ + 8, 0); e.w(OBJ + 12, 64); e.w(OBJ + 0x94, HEAP); e.w(0x82716BA0, 1); e.w(0x828FA458, SEQ); e.w(SEQ, 0x8202F17C); e.g[13] = 0x7E000000; e.g[1] = 0x7D0F0000
        for a in range(0x188, 0x1B0, 4): e.w(SEQ + a, 0xFFFFFFFF)
        H = e.hook
        def call(E): s.waits.append(s.pop()); return 0      # wait.frame_sync(frames)
        def keep(E): s.at = E.g[4]
        def pause(E): s.paused = E.g[4]; E.w(OBJ + 0x284, E.u(OBJ + 0x284)); E.w(OBJ + 0x287, 1, 1)
        H.update({0x7F000000: call, 0x825AB2D0: lambda E: 1, 0x825AB310: lambda E: HEAP, 0x825A87E0: keep, 0x825A8820: lambda E: 0, 0x825A3A50: pause, 0x825A4440: lambda E: 0x82741710 + 12 * (E.g[4] - 100) if E.g[4] - 100 < 400 else 0,
            0x825A73F0: lambda E: s.log.append('ERROR ' + E.text(E.g[4])) or 0, 0x822ED118: lambda E: HEAP, 0x822FC1B0: lambda E: s.log.append(('start', tuple(E.g[4:8]))) or 0, 0x822FC228: lambda E: s.log.append('again') or 0, 0x822FC280: lambda E: s.log.append('end') or 0,
            0x822ECDD8: lambda E: HEAP, 0x822ECD70: lambda E: 0, 0x822ED7B0: lambda E: E.g[3], 0x825E99B0: lambda E: (E.w(E.g[3], 1280), E.w(E.g[4], 720), 0)[2], 0x8263A600: lambda E: (E.wr(E.g[3], bytes([E.g[4] & 255]) * E.g[5]), E.g[3])[1],
            0x822FA030: lambda E: s.log.append(('window', E.g[4], [E.u(E.g[7] + 4 * i) for i in range(E.g[8])], E.g[10])) or 1, 0x8263AB50: lambda E: None, 0x8263AB9C: lambda E: None, 0x822ECF78: lambda E: HEAP, 0x822FAFB8: lambda E: s.log.append(('movie', E.g[4], E.g[5])) or 0,
            0x822F46E0: lambda E: 0, 0x82309678: lambda E: s.log.append(('dark', E.g[3])) or 0, 0x822ECF10: lambda E: HEAP, 0x822FD550: lambda E: s.log.append(('flag', E.g[4], E.g[5])) or 0, 0x8223F3B8: lambda E: s.log.append('pad off') or 0, 0x8223F430: lambda E: s.log.append('pad on') or 0,
            0x82319528: lambda E: 0, 0x8220C148: lambda E: s.log.append(('sent', E.rd(E.g[3], E.u(E.g[3])))) or 0, 0x8220C2F0: lambda E: 0})
        s.at = CODE; s.paused = None
    def pop(s): n = s.e.u(OBJ + 8) - 1; s.e.w(OBJ + 8, n); return s.e.u(STACK + 8 * n)
    def push(s, v): n = s.e.u(OBJ + 8); s.e.w(STACK + 8 * n, v); s.e.w(STACK + 8 * n + 4, 0); s.e.w(OBJ + 8, n + 1)
    def run(s, answer=None):
        if answer is not None: s.push(answer)
        s.e.w(OBJ + 0x287, 0, 1); s.paused = None; r = s.e.call(0x825A5C58, OBJ, s.at, 0, limit=400000); assert r == 0, ('the interpreter gave up', hex(r), s.log[-3:]); return s.paused is not None
    def trip(s): s.e.call(0x82306110, SEQ); p = s.log.pop()[1]; return struct.unpack('>I3H', p[0x2C:0x36])
def text(b):      # text.bin as CounterFiles.Text writes it (little-endian: the game turns it round as it loads)
    n = struct.unpack('<I', b[8:12])[0]; first = struct.unpack('<I', b[n:n + 4])[0] if n < len(b) else 0; at = [struct.unpack('<I', b[n + 4 * i:n + 4 + 4 * i])[0] for i in range((first - n) // 4)]; return [b[a:].decode('utf-16-le', 'ignore').split('\0')[0] for a in at]
def play(words, links, picks):
    """the script with these answers; what it did, and where it asked to go"""
    g = Game(words, links); picks = list(picks); more = g.run()
    while more: more = g.run(picks.pop(0) if g.log[-1] == 'again' or g.log[-1][0] in ('start', 'window') else None)
    return g, g.trip()
if __name__ == '__main__':
    for gate in T['gates']:
        F, _ = body('%s/port-%s.zone' % (OUT, gate['id'])); W, L = (R := routines(F['script.bin']))['EVENT.entr_unit0900']; say = text(F['text.bin']); stops = {p: [r for r in ROWS if r['planet'] == p] for p in PLANETS}; bad = []; ways = 0
        want = tuple((2 if p == gate['first'] else 1) if p in gate['planets'] else 0 for p in PLANETS); home = Z[gate['place']]
        g, to = play(W, L, [0xFFFFFFFF]); (g.log[3] == ('start', want) and to == (home['quest'], home['zone'], home['map'], 100) and g.waits == [15]) or bad.append(('Go back', g.log, to))
        for n, p in enumerate(PLANETS):
            for back in (len(stops[p]), 0xFFFFFFFF): g, to = play(W, L, [n, back, 0xFFFFFFFF]); [x if isinstance(x, str) else x[0] for x in g.log if x == 'again' or x[0] in ('start', 'window')] == ['start', 'window', 'again'] and to[3] == 100 or bad.append((p, 'Return', g.log, to))
            for i, r in enumerate(stops[p]):
                g, to = play(W, L, [n, i]); w = next(x for x in g.log if x[0] == 'window'); m = Z[r['to']]; ways += 1
                (say[w[1]], [say[k] for k in w[2]]) == (T['planets'][n]['title'], [x['name'] for x in stops[p]] + [T['cancel']]) and to == (m['quest'], m['zone'], m['map'], 101 + ROWS.index(r)) and g.log[-4:] == [('dark', 1), ('flag', 8, 0), ('flag', 0x800, 0), 'pad on'] and g.log[:3] == ['pad off', ('flag', 0x800, 1), ('flag', 8, 1)] and 'end' in g.log and g.e.u(OBJ + 8) == 0 and [x[1:] for x in g.log if x[0] == 'movie'] == ([(T['planets'][n]['movie'], 1)] if gate['place'] == 'colony-4' and T['planets'][n]['movie'] in MOVIES else []) and all(g.log[k - 1] == ('dark', 1) and g.log[k - 2] == 'end' for k, x in enumerate(g.log) if x[0] == 'movie') or bad.append((r['id'], g.log, to, g.e.u(OBJ + 8)))
        ok('%s: the game\'s own interpreter lists %s, shows the windows\' lines, comes back from Return, and ends all %d ways in the right 0807 with an empty stack' % (gate['id'], want, ways), not bad and 'wait.frame_sync' in R, bad[:2])
    g = Game(W, L); g.run(); g.e.w(SEQ + 0x28, 1, 1); g.run(0xFFFFFFFF); busy = g.paused is not None; g.run(); still = g.paused is not None; g.e.w(SEQ + 0x28, 0, 1); done = not g.run(); ok('a trip already under way: it asks again every frame until the game can', busy and still and done and g.trip()[3] == 100, (busy, still, done))
    k = W.index(270); wrong = 0
    for w in (W[:k - 2] + [W[k - 2] + 1] + W[k - 1:], [356 if x == 358 else x for x in W]):
        try: g, to = play(w, L, [1, len(stops['parum']), 0xFFFFFFFF]); wrong += to[3] != 100 or 'again' not in g.log
        except Exception: wrong += 1
    ok('scripts made wrong on purpose (another entry; a screen opened twice) are noticed', wrong == 2, wrong)
    if len(sys.argv) > 3:
        import afs, quests360 as Q3; import quests as Q; pack = sys.argv[3] + '/Quest/xf_qe_off_extra_lobby01.afs'; fh = open(pack, 'rb'); E = {n: (o, s) for n, o, s in afs.afs(pack)}; get = lambda n: (fh.seek(E[n][0]), Q3.package(fh.read(E[n][1])))[1]
        def doors(d, base): u = lambda a, f: struct.unpack_from('>' + f, d, a); rel = lambda v: v - base if v >= base else v; r = rel(u(8, 'I')[0]); n, m = u(r + 2, 'HI'); out = {}; m = rel(m); gr = rel(u(m + 4, 'I')[0]); c = u(gr + 0x22, 'H')[0]; at = rel(u(gr + 0x24, 'I')[0]); return {tuple(round(x, 1) for x in u(o + 0x14, '3f')): (u(o + 0x20, '3f'), d[rel(u(o + 0x30, 'I')[0]):][:u(o + 0x2C, 'I')[0]]) for o in range(at, at + 0x34 * c, 0x34) if u(o + 0xE, 'H')[0] == 27}
        a = nbl.part(open(OUT + '/colony4.zone', 'rb').read()); f = next(f for f in a['files'] if f['name'] == 'set_r0.rel'); ours = doors(bytes(a['body'][f['pos']:f['pos'] + f['size']]), f['pos']) ; bad = []
        J = json.load(open(os.environ.get('EXTRA_LOBBY', 'E:/psu-work/full360/extra_lobby.json')))
        for gate in T['gates']:
            b = next(b for b in J['blocks'] if b['file'] == Z[gate['place']]['file'] and b['zone'] > 1); d = next(d for d in b['doors'] if d['kind'] == 0 and d['door'] == gate['number']); raw = bytes.fromhex(d['raw']); d['pos'] == gate['pos'] or max(abs(x - y) for x, y in zip(d['pos'], gate['pos'])) < .01 or bad.append((gate['id'], 'place'))
            if gate['place'] == 'colony-4': o = ours[tuple(round(x, 1) for x in gate['pos'])]; diff = {i for i in range(0x6C) if o[1][i] != raw[i]} - {7, 8, 0x1F}; diff and bad.append((gate['id'], diff))      # +7 is only for a way inside the quest (82307160), +8 only for a counter (8211FB60), +1F the last bit of -15
        ok('the Colony\'s three gates are Sega\'s doors, byte for byte where the game looks; the others stand where Sega\'s do', not bad, bad)
        q = Q3.read_quest(Q3.package(open(OUT + '/colony4.quest', 'rb').read())['quest.ynr']); z = Z['colony-4']; port = (T['spaceport']['quest'], 0, 900, 0); w = {(w['from']['zone'], w['from']['map'], w['from']['n']): tuple(w['to'][k] for k in ('quest', 'zone', 'map', 'n')) for w in q['warps']}
        ok('the city\'s quest file leads every gate to the spaceport, as Sega\'s does (1104000, 0, 900, 0)', all(w.get((Z[g['place']]['zone'], Z[g['place']]['map'], g['number'])) == port for g in T['gates']), w)
        def flags(p): r = p.root(); return p.u32(p.p(r + 0xC) + 0xC)
        mine, sega = (flags(Q3.package(x)['quest.ynr']) for x in (open(OUT + '/port.quest', 'rb').read(), (fh.seek(E['quest_ae.nbl'][0]), fh.read(E['quest_ae.nbl'][1]))[1])); ok('the spaceport\'s zone has Sega\'s flags (%X)' % sega, mine == sega == 0x100, (hex(mine), hex(sega)))
    print('PASS' if all(checks) else 'FAIL', sum(checks), 'of', len(checks)); sys.exit(0 if all(checks) else 1)
