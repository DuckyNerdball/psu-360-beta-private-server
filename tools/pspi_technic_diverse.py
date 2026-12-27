"""Diverse (number 37, earth kind 6): the caster's PP rise during the cast counts, as in Infinity (08AB2314) (added 2026-12-26).
While a technic is held, 821D7150 keeps the weapon's PP as a number of its own and writes it over the item every tick, so PP the server adds would be gone a tick later. For Diverse alone a rise of
5 or more is taken into that number. Everything else about Diverse is Sega's class Round and the server's (which adds the PP)."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mag_patch      # noqa: E402
CODE, CODE_END, NUMBER, RISE, HOOK, WAS = 0x82709F40, 0x82709F80, 37, 5, 0x821D71BC, 0xC01E0000


def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def assemble(lab):
    a = mag_patch.Asm(CODE, lab)                                          # r31 the technic, r30 its own PP number (float), r10 the weapon's PP now; f0 goes back as that number
    a.lab('rise'); a.lfs(0, 0, 30); a.lbz(9, 0x73, 31); a.cmplwi(9, NUMBER); a.e(0x4C820020)                                          # bnelr: another technic, as before
    a.e(63 << 26 | 13 << 21 | 0 << 11 | 15 << 1); a.stfd(13, 0x50, 1); a.lwz(9, 0x54, 1); a.subf(9, 9, 10); a.cmpwi(9, RISE); a.e(0x4D800020)      # fctiwz f13,f0; bltlr
    a.std(10, 0x50, 1); a.lfd(0, 0x50, 1); a.e(63 << 26 | 0 << 11 | 846 << 1); a.e(63 << 26 | 0 << 11 | 12 << 1); a.e(0x4E800020)       # r10 (lha: sign and all) -> f0: fcfid, frsp
    return a


def rows():
    lab = {}; assemble(lab); a = assemble(lab); b = b''.join(struct.pack('>I', w) for w in a.w)
    if a.at() > CODE_END: raise SystemExit('too long')
    return [('diverse-code', CODE, b, bytes(len(b)), "Diverse: PP the caster gains during the cast is kept (tools/pspi_technic_diverse.py assemble)"),
            ('diverse-hook', HOOK, branch(HOOK, lab['rise'], 1), WAS, "821D7150, the held technic's PP: the number it goes on from")]


if __name__ == '__main__':
    for r in rows(): print(r[0], '%08X' % r[1], len(r[2]) if isinstance(r[2], bytes) else '%08X' % r[2])
