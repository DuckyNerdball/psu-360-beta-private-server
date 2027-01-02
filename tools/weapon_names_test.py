"""Whether the game finds every weapon's shape, bones and pictures (added 2026-12-30: SEGA's Asura-hiken asks for wp_xxx_sl_nw_12_06, its file has ..._06_r). The program's own code (tools/ppc_emu.py, with the whole
game patch) picks model and part by the weapon's number (821CB638), counts the parts (821CAF78), makes the names (825EE2A8) and looks them up in the pack (825EC9D8), as 821CBE40 does.
usage: python -X utf8 tools/weapon_names_test.py <DATA folder> [--all]      --all: SEGA's places no weapon has a row for, too"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_types_patch_test as T, nbl, unused_numbers as N, unused_weapons as U      # noqa: E401, E402
PACK, ROWS, TEXTS, THINGS, TABLE, OUT, SLOT, ASK, ENTRY = 0x90000000, 0x90001000, 0x90010000, 0x90020000, 0x90030000, 0x90040000, 0x90040100, 0x90040200, 0x90040300
FOUND, NAMES, KINDS = 0x90050000, 0x82746AB0, ((0x82717724, 0x594E4A00, 'shape'), (0x8271772C, 0x594E4100, 'bones'), (0x82717728, 0x594E5400, 'pictures'))


def fill(E, names):
    at = TEXTS
    for i, n in enumerate(names): E.wr(at, n.encode() + b'\0'); E.wr(ROWS + i * 0x14, bytes(0x14)); E.w(ROWS + i * 0x14, THINGS + i * 0x10); E.w(ROWS + i * 0x14 + 0x10, at - TEXTS + 1, 2); E.w(THINGS + i * 0x10, TABLE); at += len(n) + 1
    E.w(PACK + 0x5C, ROWS); E.w(PACK + 0x60, TEXTS - 1); E.w(PACK + 0x70, len(names))


def asked(E, slot, piece, names, count):
    """[(name the program makes, what it is, found)]"""
    out = []; fill(E, names)
    for k in range(count):
        for ext, tag, what in KINDS:
            E.call(0x825EE2A8, OUT, 0x20, 0x8200E90C, E.u(NAMES + (piece + k) * 4), E.u(ext)); n = E.rd(OUT, 0x20).split(b'\0')[0].decode(); r = E.call(0x825EC9D8, PACK, OUT, tag, 0) & 0xFFFFFFFF
            out.append((n, what, r >= FOUND))
    return out


def main():
    g = U.Game(sys.argv[1]); every = '--all' in sys.argv; E = T.program(g, True, 'real', 1); del E.hook[0x825EC9D8]; E.hook[FOUND - 0x1000] = lambda E: FOUND + (E.g[3] - THINGS); E.wr(TABLE, struct.pack('>4I', *[FOUND - 0x1000] * 4))
    datas = U.C.afs_read(g.raw[U.AFS])[0]; R = N.rows(g.param); codes = {c: c[:4] + '%02x' % b[2] + c[6:] for c, b in R.items()}; codes.update({c: c for c in g.more})
    if every: codes.update({'place ' + c: c for t in range(1, 29) for m in range(4) for i in range(15) for c in ['01%02x%02x%02x' % (t, i, m)] if c not in codes.values()})
    bad = n = 0; seen = {}
    for c, ask in sorted(codes.items()):
        E.wr(ASK, bytes(0x10)); E.wr(OUT, bytes.fromhex(ask))
        if not E.call(0x821CB638, ASK, OUT) & 0xFF:
            if not c.startswith('place'): print('--  %s %s has no model at all' % (c, (g.text('AE', c) or '').strip()))
            continue
        slot, piece = E.u(ASK + 8, 2), E.u(ASK + 10, 2); E.wr(SLOT, bytes(0xA8)); E.wr(ENTRY, bytes(0x20)); E.call(0x821CAF78, SLOT, ASK, ENTRY); count = E.u(SLOT + 1, 1); n += 1
        files = [f['name'] for f in nbl.part(datas[slot])['files']] if slot < len(datas) else []; got = asked(E, slot, piece, files, count); miss = [(a, w) for a, w, ok in got if not ok]
        if miss: bad += 1; print('BAD %s %s, model %d: %s not found; the file has %s' % (c, (g.text('AE', c.split()[-1]) or '').strip(), slot, ', '.join(a for a, _ in miss), ', '.join(f for f in files if f.startswith('wp_'))))
    print('%d weapons and places looked up, %d without something they ask for' % (n, bad)); return bad


if __name__ == '__main__': sys.exit(bool(main()))
