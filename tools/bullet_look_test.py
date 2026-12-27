"""Whether the game draws a gun's shot (added 2026-12-27): 821C9610, the function that starts a shot's flash (0) and trail (2), run in tools/ppc_emu.py with the element byte of the bullet's row. The beta's seventh bullets
have 7 there and get neither; AOTI's have 0, and that is what the server sends (BagFile.ArtRow). usage: python -X utf8 tools/bullet_look_test.py"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, unused_weapons as U      # noqa: E401, E402

E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read()); u = lambda a: E.u(a, 4); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w); SHOT, DREW, PLACE = 0x50A00000, 0x50A01000, 0x50A02000; bad = 0
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16, 0x60630000 | value & 0xFFFF, 0x4E800020))


give(0x821DF548, 1); give(0x821DF568, 1); give(0x821A5310, 0); give(0x8239E120, PLACE); give(0x823DF1D0, 1)      # there is a shooter and a gun
E.wr(0x8234DBB8, asm(0x3CA00000 | DREW >> 16, 0x60A50000 | DREW & 0xFFFF, 0x90650000, 0x38600007, 0x4E800020))      # the effect asked for, written down
def drawn(family, element, which):
    E.wr(SHOT, bytes(0x80)); E.wr(SHOT + 10, bytes([element])); E.wr(SHOT + 0x2E, bytes([family])); E.w(DREW, 0); E.call(0x821C9610, SHOT, which, PLACE); p = u(DREW)
    return bytes(E.u(p + i, 1) for i in range(40)).split(b'\0')[0].decode() if p else None


for family in range(14, 24):
    old, new, burning = ([drawn(family, e, w) for w in (0, 2)] for e in (7, 0, 1)); fine = old == [None, None] and new == burning and new[0]; bad += not fine
    print(('ok   ' if fine else 'BAD  ') + 'gun %d: element 7 draws %s, element 0 draws %s' % (family, [x for x in old if x] or 'nothing', new))
print('PASS' if not bad else '%d wrong' % bad); sys.exit(bool(bad))
