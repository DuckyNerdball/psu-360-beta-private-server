"""The length a text file says it has (added 2026-12-30). A file of ga_Text_*.nbl begins with its own length (little-endian; so in all of SEGA's), and the program turns the letters' bytes round only that far when it
loads one (823E7950, called by 823E7A30). Our writers left SEGA's old length there: every text past it stayed the wrong way round and was shown as squares (a double saber's "Attack" beside the X button, the
technics' names). Both write it now (pc_items.text_write, the Item Manager's SetLine); this puts it right in files already made: four bytes a file, no text moves.

usage: python -X utf8 tools/text_lengths.py check|go [--data <DATA>]
       python -X utf8 tools/text_lengths.py test [--data <DATA>]      the program's own code on every text file: each line as it is written in it"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pc_items as P      # noqa: E401, E402

PACKS = ['ga_Text_%s.nbl' % l for l in ('AE', 'F', 'G')]; LOADER = 0x823E7950


def files(raw):
    """[(name, where it begins in the pack's body, its bytes)]"""
    q = nbl.part(raw); return [(f['name'], f['pos'], bytes(q['body'][f['pos']:f['pos'] + f['size']])) for f in q['files'] if f['name'].endswith('.bin')], q


def wrong(raw): return [(n, at, len(d)) for n, at, d in files(raw)[0] if struct.unpack('<I', d[:4])[0] != len(d)]


def made(raw):
    todo = wrong(raw); q = files(raw)[1]; out = bytearray(raw); body = (struct.unpack('>I', raw[8:12])[0] + 0x7FF) & ~0x7FF
    if todo and (q['key'] or q['comp'] or raw[body:body + 0x40] != bytes(q['body'][:0x40])): raise SystemExit('the pack is not a plain one of ours; nothing changed')
    for n, at, size in todo: out[body + at:body + at + 4] = struct.pack('<I', size)
    if wrong(bytes(out)) or [(n, a, d[4:]) for n, a, d in files(bytes(out))[0]] != [(n, a, d[4:]) for n, a, d in files(raw)[0]]: raise SystemExit('read back differs; nothing changed')
    return bytes(out), todo


def problems(data=None):
    out = []
    for p in PACKS:
        path = os.path.join(data or P.DATA, p)
        if os.path.exists(path):
            bad = wrong(open(path, 'rb').read())
            if bad: out.append('%s: %d text files say a wrong length (%s): the game shows squares. Run tools/text_lengths.py go' % (p, len(bad), ', '.join(n for n, _, _ in bad[:3])))
    return out


def test(data):
    import patch_check, ppc_emu
    bad = 0; E = ppc_emu.Emu(None); im = patch_check.image(); AT = 0x60000000
    for a in range(0, 0x710000, 0x10000): E.wr(0x82000000 + a, im[a:a + 0x10000])
    for p in PACKS:
        n = miss = 0
        for name, _, d in files(open(os.path.join(data, p), 'rb').read())[0]:
            E.wr(AT, d + bytes(0x40)); E.call(LOADER, AT, limit=90000000); got = E.rd(AT, len(d)); at = struct.unpack('<I', d[4:8])[0]; first = struct.unpack('<I', d[at:at + 4])[0]; o1 = struct.unpack('<I', d[first:first + 4])[0]
            for k in range(first, o1, 4):
                o = struct.unpack('<I', d[k:k + 4])[0]; e = o
                while e + 1 < len(d) and d[e:e + 2] != b'\0\0': e += 2
                n += 1; miss += got[o:e] != d[o:e].decode('utf-16-le').encode('utf-16-be')
        bad += miss; print('%s %s: %d lines, %d shown wrong' % ('PASS' if not miss else 'FAIL', p, n, miss))
    return bool(bad)


def main():
    a = sys.argv[1:]; data = a[a.index('--data') + 1] if '--data' in a else P.DATA
    if a[:1] == ['check']: q = problems(data); print('\n'.join(q) or 'all text files say their right length'); return bool(q)
    if a[:1] == ['test']: return test(data)
    if a[:1] != ['go']: print(__doc__); return 2
    if P.game_running() and os.path.samefile(data, P.DATA): raise SystemExit('close the game first')
    for p in PACKS:
        path = os.path.join(data, p); raw = open(path, 'rb').read(); new, todo = made(raw)
        if todo: open(path + '.new', 'wb').write(new); os.replace(path + '.new', path)
        print('%s: %d lengths put right' % (p, len(todo)))
    return 0


if __name__ == '__main__': sys.exit(main())
