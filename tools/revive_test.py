"""A fallen player's own game and a revival (added 2026-12-27), its functions run in tools/ppc_emu.py with the values our server sends. Which bodies a technic counts (821D7830 with 8218E040: standing ones carry 1, a fallen one 10 from 82237070); the
result's status taken over (82170CB0), then the step of each frame that gets a lying player up or lets a standing one fall (82243EB0). usage: python -X utf8 tools/revive_test.py [<program>]"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, unused_weapons as U      # noqa: E401, E402

E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else U.PROGRAM), 'rb').read()); u = lambda a: E.u(a, 4); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w)
ME, VT, STATUS, RESULT, CODE, SAID, SHAPE = (0x50A00000 + i * 0x1000 for i in range(7)); bad = 0
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16, 0x60630000 | value & 0xFFFF, 0x4E800020))


give(0x8216FFD8, STATUS); give(CODE, 0); E.w(ME, VT); E.w(VT + 0x2CC, CODE)      # my status; nothing holds me down
E.wr(0x82246DB8, asm(0x3CA00000 | SAID >> 16, 0x60A50000 | SAID & 0xFFFF, 0x90850000, 0x4E800020))      # instead of sending the state: write it down
def frame(state): give(0x82233948, state); E.w(SAID, 0); E.call(0x82243EB0, ME); return u(SAID)
def result(flags, hp): E.wr(RESULT, struct.pack('>III', flags, 0, hp) + bytes(4)); E.call(0x82170CB0, RESULT, STATUS)


for what, state, flags, hp, want in (('hurt, still up', 1, 0x1, 300, 0), ('a blow that brings them down', 1, 0x20001, 0, 7), ('lying, nothing new', 7, 0x20001, 0, 0), ('Resta or Reverser on them, as the server answers (dead, 0 HP)', 7, 0x20000, 0, 0),
                                     ('Giresta, as the server answers (40000, 785 HP)', 7, 0x40000, 785, 10), ('and once up', 1, 0x40000, 785, 0)):
    result(flags, hp); got = frame(state); bad += got != want; print(('ok   ' if got == want else 'BAD  ') + what + ': ' + {0: 'stays as it is', 7: 'falls', 10: 'gets up'}.get(got, str(got)))
# the bodies a technic counts: its mask (821D7854: flags >> 2 & 10 | 1) against what the shapes carry
E.wr(0x825F3E50, asm(0x7C832378, 0x4E800020)); E.wr(0x825B1BF0, asm(0x4E800020)); give(0x82190E88, 0)      # one body: the handle is the shape itself
arts = {a['name']: a for a in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets', 'photon_arts.json'), encoding='utf-8'))['rows'] if a['category'] == 'technic'}
def counts(name, mark): flags = bytes.fromhex(arts[name]['tiers'][0]['pairs'])[0xC]; E.w(SHAPE + 0x50, 0x10000); E.w(SHAPE + 0x44, mark); return E.call(0x8218E918, SHAPE, 0xFFFFFFFF, 0, flags >> 2 & 0x10 | 1) & 0xFFFFFFFF


for name, want in (('Giresta', (1, 1)), ('Resta', (1, 0)), ('Reverser', (1, 0)), ('Shifta', (1, 0))):
    got = counts(name, 8 | 1), counts(name, 8 | 0x10); bad += got != want; print(('ok   ' if got == want else 'BAD  ') + name + ' reaches a standing player: %s, a fallen one: %s' % tuple('yes' if x else 'no' for x in got))
print('PASS' if not bad else '%d wrong' % bad); sys.exit(bool(bad))
