"""Another boss's body on a beta boss's program, from sheets/boss_looks.json (added 2026-12-27). Used by gen.py and preflight.py; the files: tools/mother_brain.py.

A boss made of parts (TBossComponent, 8217E278) takes everything from tables: the packages' file names and the names inside them (82714660, 0x34 a package), and its class's list of parts (Dulk Fakis 1, online form: 8271169C).
The gate says which look with its byte +0xD, which the game only passes along (Sega's gates have 1 there, ours 0); 82175B50, where every gate begins, gets it less one in the last byte of r3 beside the boss's row.
  look    (82175B50) row and look as the sheet names them, and all three files there (8264F678)? Then the nine words of the table below become hers, for any other gate his again. A word is changed only while none of the three
          packages is loaded (their use counts, 828F76D0): a room's leave destroys its boss (82164D70 -> 82269E68, 8216FCA8 runs enter, loop, leave) before the next room's gate is made, so they never are; if they were, the look
          that is loaded stays, whole
  name    (82172C8C) the health bar's name while the look is on: the text table has eleven names, hers is not among them
Without the files the gate makes the beta's own boss, whose files every game has: the fight can always be won."""
import struct

import coin_patch
from slot_patch import Asm, EQ, NE, LT, GE, GT, LE                      # noqa: F401

NOW, PATHS, WORDS = 0, 4, 0x10                                          # the data: the column that is on (4 the beta's, 8 the look's), the files' paths, the words {address, the beta's, the look's}
be = lambda *v: struct.pack('>%dI' % len(v), *[x & 0xFFFFFFFF for x in v])


def numbers(sheet): return coin_patch.numbers(sheet['code'])


def data(sheet):
    """The data block and the words it changes: [(address, the beta's, the look's)]"""
    n, look = numbers(sheet), sheet['looks'][0]; at = n['data_address']; out = bytearray(WORDS + 12 * 9); names = {}

    def put(b, align=4):
        out.extend(bytes(-len(out) % align)); a = at + len(out); out.extend(b); return a

    def text(t):
        if t not in names: names[t] = put(t.encode() + b'\0')
        return names[t]
    paths = [text(n['folder'] + f) for f in look['files']]; k = len(n['folder']); struct.pack_into('>4I', out, NOW, 4, *paths)
    lists = {what: put(be(*[text(x) for x in look['names'][what]])) for what in ('models', 'textures', 'bones', 'moving')}
    word = lambda v: 0xFFFFFFFF if v == -1 else struct.unpack('>I', struct.pack('>f', v))[0] if isinstance(v, float) else n[v] if v in n else text(v) if isinstance(v, str) else v
    parts = put(b''.join(be(*[word(v) for v in p]) for p in look['parts']))
    row = lambda r, o: n['packages'] + 0x34 * r + o; body, arms, tail = look['packages']
    rows = [(row(body, 0), paths[0] + k), (row(arms, 0), paths[1] + k), (row(tail, 0), paths[2] + k), (row(arms, 4), lists['models']), (row(arms, 0xC), lists['textures']), (row(arms, 0x14), lists['bones']), (row(arms, 0x1C), lists['moving']),
            (n['class_parts'] + 8, parts), (n['class_parts'] + 0xC, len(look['parts']))]
    words = [(a, int(b, 16), new) for (a, new), b in zip(rows, look['beta_words'])]; bar = put(look['name'].encode('utf-16-be') + b'\0\0')
    for i, w in enumerate(words): struct.pack_into('>3I', out, WORDS + 12 * i, *w)
    if len(out) > n['data_size']: raise SystemExit('boss_looks: the data is %d of %d bytes' % (len(out), n['data_size']))
    return bytes(out), words, bar


def code(sheet, bar):
    n, look = numbers(sheet), sheet['looks'][0]; D = n['data_address']; ha, lo = (lambda v: v + 0x8000 >> 16), (lambda v: (v & 0xFFFF) - ((v & 0x8000) << 1)); use = [n['loaded'] + 4 * p for p in look['packages']]

    def body(o):
        a = Asm(o)
        a.label('look'); a.enter(3, 0x90); a.std(3, 1, 0x50); a.std(4, 1, 0x58); a.la(29, D); a.li(31, 4); a.rlwinm(11, 3, 0, 16, 31); a.cmplwi(11, look['boss'] << 8 | look['look'] - 1); a.bc(*NE, 'look-have')
        a.li(30, PATHS); a.label('look-file'); a.x(23, 3, 29, 30); a.b(n['file_there'], 1); a.cmpwi(3, -1); a.bc(*EQ, 'look-have'); a.addi(30, 30, 4); a.cmplwi(30, PATHS + 12); a.bc(*LT, 'look-file'); a.li(31, 8)
        a.label('look-have'); a.lwz(11, 29, NOW); a.cmplw(11, 31); a.bc(*EQ, 'look-out'); a.lis(10, ha(use[0])); a.lwz(9, 10, lo(use[0]))
        a.lwz(8, 10, lo(use[1])); a.or_(9, 9, 8); a.lwz(8, 10, lo(use[2])); a.w(0x7C000379 | 9 << 21 | 9 << 16 | 8 << 11); a.bc(*NE, 'look-out')      # or. r9, r9, r8
        a.stw(31, 29, NOW); a.addi(10, 29, WORDS); a.li(9, 9); a.w(0x7C0903A6 | 9 << 21)      # mtctr r9
        a.label('look-word'); a.lwz(11, 10, 0); a.x(23, 8, 10, 31); a.stw(8, 11, 0); a.addi(10, 10, 12); a.bc(16, 0, 'look-word')      # bdnz
        a.label('look-out'); a.ld(3, 1, 0x50); a.ld(4, 1, 0x58); a.leave(3, 0x90); o.words.pop(); a.w(0x7D8802A6); a.b(n['gate'] + 4)      # mflr r12, the instruction the hook took the place of
        a.label('name'); a.lis(11, ha(D)); a.lwz(10, 11, lo(D) + NOW); a.cmplwi(10, 8); a.bc(*NE, 'name-own'); a.addi(3, 11, lo(bar)); a.w(0x4E800020); a.label('name-own'); a.b(n['text'])
        code.at = dict(o.labels)
    if len({ha(x) for x in use}) > 1 or ha(bar) != ha(D): raise SystemExit('boss_looks: addresses too far apart')
    c = coin_patch.assemble(n['code_address'], body)
    if len(c) > n['code_size']: raise SystemExit('boss_looks: the code is %d of %d bytes' % (len(c), n['code_size']))
    return c, code.at


def rows(sheet):
    if not sheet['on']: return []
    n = numbers(sheet); d, words, bar = data(sheet); c, at = code(sheet, bar); b = lambda t, link=0: '0x%08X' % (18 << 26 | (t[1] - t[0]) & 0x03FFFFFC | link)
    row = lambda i, t, a, v, why: {'id': 'boss-looks-' + i, 'type': t, 'address': '0x%08X' % a, 'value': v, 'max_len': 4 if t == 'be32' else len(v) // 2, 'purpose': why, 'source': 'sheets/boss_looks.json, tools/boss_looks_patch.py'}
    return [row('data', 'bytes', n['data_address'], d.hex().upper(), "Mother Brain's file names, name lists and parts, and the nine words they change"), row('code', 'bytes', n['code_address'], c.hex().upper(), 'The gate says which look a boss has'),
            row('hook-gate', 'be32', n['gate'], b((n['gate'], at['look'])), 'Every boss gate picks the look first'), row('hook-name', 'be32', n['name_call'], b((n['name_call'], at['name']), 1), "The health bar's name goes with the look")]
