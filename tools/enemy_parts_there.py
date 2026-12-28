"""Has a creature the part that a switch shows, and what does the game do where it hasn't? (added 2026-12-27; dev tool, never shipped, reads only)
Our enemy files switch parts on (sheets/enemy_marks.json, enemy_parts.json; bytes +4 to +8 of an entry). 1: for each creature and switch we send: the part in the creature's own description (type +0x84 + 0x2C a part:
package, models, which one; our own types and Infinity's out of PspTypes.ynr in the player's own su_EnemyLVTableZN.nbl), its model, its picture and the bone of the body it hangs on, all looked up in the files themselves.
2: Sega sends switches for creatures that have no such part (the beta's too). The game's own code run with such a switch on. 82337F38 looks for the part's package, FFFFFFFF, in the 40 places for loaded packages (82900E78), and a
free place holds FFFFFFFF: so the part gets the number before that place's first, the 17th model of the place before it (or 65D, the 50th of the last townsperson; the longest of those lists has 14). No creature's package has a 17th,
so nothing is ever loaded under that number: 8232FBD8 makes an empty object (switch on or off), 8232FC88 asks for its model, gets none (821F3B38, 821F3520) and never marks it as placed, 8232FCF0, 8232FD28 and 8232FD60 draw only
what is placed. With all 40 places taken there is no object at all, and they go back at once. No null address is touched either way. 3: who else looks at a switch: the effects (8233A300; one that hangs on a part that isn't there would get a place out of
leftovers, 82339C38 skips it) and the think scripts (calls 16 to 20, 82341CA8 ..): neither may name a switch we send without its part. Exit 1 if a rule is broken.
--wrong: the empty objects find a model, the check has to fail.
usage: python -X utf8 tools/enemy_parts_there.py <DATA folder of the patched game> [--table] [--wrong]"""
import collections, json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); SHEETS = os.path.join(HERE, '..', 'sheets')
import nbl, ppc_emu, pspi_enemies as P, pspi_scripts as S, unused_weapons as U      # noqa: E401, E402
load = lambda n: json.load(open(os.path.join(SHEETS, n), encoding='utf-8')); NONE = 0xFFFFFFFF; B = 0x82000000; BETA = 94; WRONG = '--wrong' in sys.argv
IMG = open(os.path.expanduser(U.PROGRAM), 'rb').read(); signed = lambda v: v - (1 << 32) if isinstance(v, int) and v >> 31 else v


class Types:
    """Every creature's description, out of the program and the installed types file. A place is ('t', in the types file) or ('e', in the program)."""
    def __init__(s, data):
        s.data = data; a = nbl.read(os.path.join(data, P.LEVELS)); x = next(f for f in a['files'] if f['name'] == P.TYPES_FILE); s.t = a['body'][x['pos']:x['pos'] + x['size']]; pos = x['pos']; s.cache = {}
        s.ptrs = {q - (pos if min(a['ptrs'][x['ppos'] // 4:(x['ppos'] + x['psize']) // 4]) >= pos else 0) for q in a['ptrs'][x['ppos'] // 4:(x['ppos'] + x['psize']) // 4]}; s.pos = pos
        n, kinds, pairs, stamp = struct.unpack_from('>4I', s.t, struct.unpack_from('>I', s.t, 8)[0]); assert stamp == P.STAMP, 'a types file for other tables'
        s.kinds = s.t[kinds - pos:kinds - pos + P.KINDS]; s.set = {struct.unpack_from('>I', s.t, pairs - pos + 8 * i)[0]: s.word('t', pairs - pos + 8 * i + 4) for i in range(n)}
    def word(s, where, at):
        if where == 't': v = struct.unpack_from('>I', s.t, at)[0]; return ('t', v - s.pos) if at in s.ptrs else v
        v = struct.unpack_from('>I', IMG, at - B)[0]; return ('e', v) if B + 0x400 < v < B + len(IMG) else v
    def at(s, ref, o=0): return s.word(ref[0], ref[1] + o)
    def text(s, ref): d, o = (s.t, ref[1]) if ref[0] == 't' else (IMG, ref[1] - B); return d[o:d.index(0, o)].decode('latin1')
    def type(s, kind): return kind if kind < P.TYPES[0] else s.kinds[kind]
    def table(s, name, old, i, size=4): return s.word('e', old + size * i) if i < {'package': 220, 'effect': 164}.get(name, BETA) else s.set.get(P.T[name] + size * i)
    def of(s, kind): d = s.table('desc', 0x8273DBC8, s.type(kind)); return d if isinstance(d, tuple) else None
    def package(s, i): v = s.table('package', 0x82726FE0, i); return s.text(v) if isinstance(v, tuple) else None
    def loads(s, d): return [s.at(s.at(d), 16 * j) for j in range(s.at(d, 4))]
    def files(s, name):
        if name not in s.cache:
            f = os.path.join(s.data, name or '-'); m = nbl.read(f) if os.path.exists(f) else None; t = m and nbl.textures(f); s.cache[name] = (m, {y['name'] for y in m['files']} | {y['name'] for y in (t['files'] if t else [])} if m else set())
        return s.cache[name]
    def one(s, d, package, names, which):
        """(file, name, whether it is there and loaded) of a model or picture; None: the description names none"""
        p = s.at(d, package)
        if p == NONE or isinstance(p, tuple) or s.at(d, which) == NONE: return None
        n = s.text(s.at(s.at(d, names), 4 * s.at(d, which))); f = s.package(p); return f, n, n in s.files(f)[1] and p in s.loads(d)
    def bones(s, d):
        """the body's own skeleton names, as they stand in its files"""
        r = b''
        for package, names, which in ((8, 0x14, 0x18), (0x1C, 0x28, 0x2C)):
            if s.at(d, package) == NONE or not isinstance(s.at(d, names), tuple): continue
            f, n, _ = s.one(d, package, names, which); m = s.files(f)[0]; r += b''.join(m['body'][y['pos']:y['pos'] + y['size']] for y in (m['files'] if m else []) if y['name'] == n)
        return r
    def part(s, kind, i):
        d = s.of(kind); o = 0x84 + 0x2C * i; b = s.at(d, o + 0x20); return s.one(d, o, o + 4, o + 8), s.one(d, o + 0x14, o + 0x18, o + 0x1C), s.text(b) if isinstance(b, tuple) else None
    def effects(s, kind, i):
        """its effects that wait for this switch (+4 = -2, -3, -4) or hang on this part (+14)"""
        h = s.table('effect_a', 0x8273DD40, s.type(kind)); r = []
        if not isinstance(h, tuple): return r
        for q in range(s.at(h)):
            e = [s.at(s.at(h, 4), 0x34 * q + 4 * j) for j in range(13)]
            if signed(e[1]) == -2 - i and i < 3 or signed(e[5]) == i: r.append(e[0])
        return r
    def asks(s, kind):
        """the switches its think scripts ask for: numbered calls 16 to 20 of the table at 827414F0"""
        r = collections.defaultdict(set); d = s.of(kind)
        for p in s.loads(d):
            m = s.files(s.package(p))[0]
            for y in m['files'] if m else []:
                if re.search(r'Tutor.*\.bin$|^u\.bin$', y['name']):
                    for f in S.Script(S.unpack(m['body'][y['pos']:y['pos'] + y['size']], '>'), '>').funcs:
                        for _, op, a in f.code:
                            if op == 0x61 and 16 <= a[0] <= 20: r[a[0] - 16].add(f.name)
        return r


def sent():
    """{(kind, switch): creatures it is on for, all layouts; 0 = what enemy_parts gives}"""
    forms = collections.defaultdict(set); row = {r['id']: r['row'] for r in load('enemies.json')['rows']}; out = collections.Counter(); names = {}
    for r in load('enemy_forms.json')['rows']: forms[r['row']].add(r['kind']); names[r['kind']] = r['name']
    for r in load('enemy_parts.json')['rows']: out.update({(r['kind'], p): 0 for p in r['parts']})
    for f in load('enemy_marks.json')['fights']:
        for w, on in zip(f['who'].split(), f['on']):
            who, n = w.split('*')
            for k in forms[row[who]]:
                for i in range(5):
                    if on > 0 and on >> i & 1: out[k, i] += int(n)
    return out, names


class Watched(ppc_emu.Emu):
    """No address below 64 KB may be touched: a null pointer that is used."""
    def page(s, p):
        if p < 0x10: raise MemoryError('null address used at %X' % s.pc)
        return super().page(p)


def game(T, without, with_part):
    """The program's own code, the switch on: a creature without the part and, beside it, one that has it. [(kind, switch, what went wrong)]"""
    bad = []; FILE, OUT, WHO, OBJ, LIST, MODELS, HOLD, MATRIX = 0x50A00000, 0x50B00000, 0x50B10000, 0x50B20000, 0x82900E78, 0x50B30000, 0x50B40000, 0x50B50000; E = Watched(None); E.wr(B, IMG); t = bytearray(T.t); touched = []
    for q in T.ptrs: struct.pack_into('>I', t, q, struct.unpack_from('>I', t, q)[0] - T.pos + FILE)
    E.wr(FILE, bytes(t)); E.hook[0x821F29F8] = lambda e: None; E.hook[0x8219CE10] = lambda e: OBJ; E.hook[0x825B4860] = lambda e: e.wr(e.g[3], one); E.w(0x828F89B4, HOLD); E.w(HOLD, MODELS); one = struct.pack('>16f', *[float(r == c) for r in range(4) for c in range(4)])      # the heap; a matrix that turns nothing (vector code); the list of loaded models, empty
    if WRONG: E.hook[0x821F4298] = lambda e: 1      # the empty object finds a model
    def drawing(e): touched.append(hex(e.pc)); return 0
    for f in (0x821FEE80, 0x821FEF10, 0x821FF108, 0x821FF7F8, 0x821F44F8, 0x821F3AC0, 0x821F4448, 0x821F50E0): E.hook[f] = drawing      # what 8232FCF0 .. call first when they do draw
    def run(kind, i, there, places):
        d = T.of(kind); slot = T.type(kind) if T.type(kind) < BETA else 0; old = E.u(0x8273DBC8 + 4 * slot); E.w(0x8273DBC8 + 4 * slot, d[1] + FILE if d[0] == 't' else d[1]); del touched[:]
        for q, p in enumerate(places): E.w(LIST + 4 * q, p)
        E.wr(MODELS, bytes(4 * 0xD00)); E.wr(OBJ, bytes(0x100)); E.wr(OUT, bytes(0x48)); E.wr(MATRIX, one * 2); E.wr(WHO, bytes(0x400)); E.wr(WHO + 0x60, one)
        try:
            E.call(0x82337F38, OUT, 0, slot, 0); E.call(0x82331EB8, WHO + 0x2C0, OUT); part = WHO + 0x314 + 8 * i; number = E.u(WHO + 0x2CC + 12 * i)
            E.call(0x8232FBD8, part, WHO + 0x60, WHO + 0x2CC + 12 * i); made = E.u(part); E.wr(part + 5, b'\1')
            if there: return None if made == OBJ and 0x65E <= number < 0x65E + 40 * 17 and (number - 0x65E) % 17 < 16 else 'its part is not made: number %X' % number
            if FULL not in (places[-1],) and number != 0xCE7 and (number - 0x65E) % 17 != 16: return 'no part, but the number %X, which a model can have' % number
            if (number == 0xCE7) != (made == 0): return 'an object %X for the number %X' % (made, number)
            r = E.call(0x8232FC88, part, MATRIX, MATRIX + 0x40)
            if r & 0xFF and made and E.u(part + 4, 1): return 'placed'
            for f in (0x8232FC58, 0x8232FCF0, 0x8232FD28, 0x8232FD60): E.call(f, part)
            return 'something is drawn: %s' % touched if touched or E.u(part + 4, 1) else None
        except MemoryError as x: return str(x)
        finally: E.w(0x8273DBC8 + 4 * slot, old)
    FULL = 0x77; ran = 0
    for kind, i, there in [(k, i, False) for k, i in without] + [(k, i, True) for k, i in with_part]:
        l = T.loads(T.of(kind)); free = lambda n: [NONE] * n
        for places in (l + free(40 - len(l)), free(1) + l + free(39 - len(l)), [FULL] * 9 + l + free(31 - len(l)), l + [FULL] * (40 - len(l))):      # the first to come; the first place free again; between others; no place free
            w = run(kind, i, there, places); ran += 1
            if w: bad.append((kind, i, w))
    return bad, ran


def main():
    T = Types(sys.argv[1]); on, names = sent(); bad = []; without, with_part, rows = [], [], []; asks = {k: T.asks(k) for k in {k for k, _ in on}}
    for (k, i), n in sorted(on.items()):
        model, picture, bone = T.part(k, i); e = T.effects(k, i); a = sorted(asks[k].get(i, ())); rows.append((k, names[k], i, n, model[1] if model else '-', model[0] if model else '-', bone or '-'))
        if model is None:
            without.append((k, i))
            if e: bad.append('%s (%d) switch %d: no such part, but its effects %s wait for it' % (names[k], k, i, e))
            if a: bad.append('%s (%d) switch %d: no such part, but its think script asks for it in %s' % (names[k], k, i, a))
            continue
        with_part.append((k, i))
        if not model[2] or not picture or not picture[2]: bad.append('%s (%d) switch %d: the part is described but not in the file: %s %s' % (names[k], k, i, model, picture))
        if not bone or bone.encode() + b'\0' not in T.bones(T.of(k)): bad.append('%s (%d) switch %d: the body has no bone %s' % (names[k], k, i, bone))
    if '--table' in sys.argv: print('\n'.join('\t'.join(map(str, r)) for r in [('kind', 'name', 'switch', 'creatures', 'model', 'file', 'bone')] + rows))
    print('%d creatures and switches we send: %d have the part (model, picture and bone in the installed files), %d have none' % (len(on), len(with_part), len(without)))
    b, ran = game(T, without, with_part); bad += ['%s (%d) switch %d: %s' % (names[k], k, i, w) for k, i, *w in b]
    if not b: print('the game\'s own code with the switch on, %d runs: %d without the part place and draw nothing, %d with it get their own' % (ran, len(without), len(with_part)))
    kinds = [k for k in names if T.of(k)]; most = max((T.at(T.of(k), o + 8), names[k]) for k in kinds for o in [8, 0x1C] + [0x84 + 0x2C * i for i in range(5)] if NONE not in (T.at(T.of(k), o), T.at(T.of(k), o + 8))); print('longest list of models: place %d (%s)' % most)
    if most[0] >= 16: bad.append('%s has a 17th model: a part that is not there would show it' % most[1])
    print('not to be sent, an effect hangs on a part that is not there:', [(names[k], k, i) for k in kinds for i in range(5) if T.part(k, i)[0] is None and T.effects(k, i)])
    print('\n'.join(['PASS'] if not bad else ['FAIL'] + bad)); sys.exit(bool(bad))


if __name__ == '__main__': main()
