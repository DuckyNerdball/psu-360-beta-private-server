"""tools/free_space.py on places that are known (added 2026-12-30): what is in use must be reported, with the patch rows and without, and every way it says it follows must be followed. usage: python -X utf8 tools/free_space_test.py"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import free_space as F, gen, whip_patch      # noqa: E401, E402
bad = 0
def check(ok, what):
    global bad
    if not ok: bad += 1; print('WRONG', what)
if not os.path.exists(F.patch_check.PE): print('no program here'); sys.exit(0)
sure = lambda p, lo, hi: F.certain(p.reached(lo, hi)); rows = gen.patch_rows(); now, sega = F.Program(rows), F.Program()

for at in (0x82231368, 0x82231D50, 0x823D7950, 0x82707000):      # two states of the player, a window's function, the room goods' name tables: named only by two halves in the code
    found = sure(now, at, at + 4); check(any(k == 'address' and to == at for k, _, to, _ in found), '%08X is reached: %s' % (at, found))
for at in (0x82231368, 0x82231D50, 0x823D7950): check(sure(sega, at, at + 4), "%08X is reached in SEGA's program too" % at)
check(not sure(sega, 0x82707000, 0x82707794), "nobody comes to 82707000 in SEGA's program")
found = sega.reached(0x8270DE00, 0x8270EDA0); check(not F.certain(found), "nobody comes to 8270DE00-8270ED9F in SEGA's program: %s" % found)
check(any(k == 'jump' and at == 0x821CD408 for k, at, _, _ in sure(sega, 0x82269D00, 0x82269D04)), 'a call (821CD408 to 82269D00)'); check(any(k == 'word' and at == 0x82018754 for k, at, _, _ in sure(sega, 0x821DF250, 0x821DF254)), 'a table of functions (82018754)')

import patch_memory      # noqa: E402
after = [x for x in patch_memory.RANGES if 0x8270E720 <= x[0] < 0x8270EBC0]      # the lash's neighbours behind it, as they are registered (since 2026-12-30 the chat bubble and whom a rider aims at); a place without an owner is free
for lo, hi, name, own, _, what in after:
    found = sure(now, lo, hi); others = {w for _, _, _, w in found if not own or not w.startswith(own if own != 'rider-gun-code-14' else 'rider-gun-')}
    check(not others and (found or not own), '%s, %08X-%08X (%s): others come there %s' % (name, lo, hi - 1, what, sorted(others)))
def without(rows): return [r for r in rows if not r['id'].startswith(('whip-', 'rider-gun-') + tuple(x[3] for x in after if x[3]))]
lash = whip_patch.sheet(); lash['on'] = 1; on = F.Program(without(rows) + whip_patch.rows(lash)); off = F.Program(without(rows))      # the lash by its switch: its hooks and nobody else
check({w for _, _, _, w in sure(on, 0x8270DE00, 0x8270EBC0)} <= {'whip-hook-' + n for n in ('frame', 'end', 'draw', 'glow', 'begin', 'leave')} and sure(on, 0x8270DE00, 0x8270EBC0), 'with the lash only its own hooks come to 8270DE00')
check(not sure(off, 0x8270DE00, 0x8270EBC0) and not sure(off, 0x8297E000, 0x8297F400), 'without it nobody comes to its code and its values')
free = max(int(p['address'], 16) + p['size'] for p in lash['places']); check(0x8270DE00 < free < 0x8270EBC0 and not sure(on, free, 0x8270EBC0), 'the free end %08X-8270EBBF' % free); check(all('whip-code' in w for _, _, _, w in sure(on, 0x8297E000, 0x8297F400)), "only the lash's code uses its values")

for x in [x for x in patch_memory.RANGES if x[2] == 'timed_hits_code']:      # the neighbour behind the lash's free room
    who = sure(now, x[0], x[1]); check(who and all('timed-hits' in w for _, _, _, w in who), 'only the timed hits come to %08X-%08X: %s' % (x[0], x[1] - 1, who))

LO, HI, HOOK, CAVE = 0x8297F400, 0x8297F500, 0x8218B000, 0x8270E700      # made-up code: SEGA's at HOOK, a stub of ours at CAVE; the range LO is free
lis, addi = (lambda r, h: 15 << 26 | r << 21 | h & 0xFFFF), (lambda r, a, v: 14 << 26 | r << 21 | a << 16 | v & 0xFFFF); d = lambda op, r, a, v: op << 26 | r << 21 | a << 16 | v & 0xFFFF
b = lambda at, to, link=0: 18 << 26 | to - at & 0x3FFFFFC | link; mr = lambda to, r: 31 << 26 | r << 21 | to << 16 | r << 11 | 444 << 1; BLR, NOP, H = 0x4E800020, 0x60000000, 0x8298
def made(at_hook, at_cave=()):
    w = lambda x: b''.join(struct.pack('>I', v) for v in x); r = [{'id': 'hook', 'type': 'bytes', 'address': '0x%08X' % HOOK, 'value': w([*at_hook, BLR]).hex()}]
    return F.Program(r + ([{'id': 'cave', 'type': 'bytes', 'address': '0x%08X' % CAVE, 'value': w(at_cave).hex()}] if at_cave else []))
CASES = (('lis, addi', [lis(11, H), NOP, addi(11, 11, LO)], (), 1), ('nothing', [NOP], (), 0), ('a store', [lis(9, H), d(36, 3, 9, LO + 0x10)], (), 1), ('ori', [lis(9, 0x8297), d(24, 9, 3, LO)], (), 1), ('through mr', [lis(9, H), mr(31, 9), lis(9, 0), addi(3, 31, LO)], (), 1),
         ('base and offset', [lis(9, H), addi(9, 9, LO - 0x1000), d(32, 3, 9, 0x1010)], (), 1), ('a float store that begins before', [lis(9, H), d(54, 0, 9, LO - 4)], (), 1), ('one byte before it', [lis(9, H), d(38, 0, 9, LO - 1)], (), 0), ('just behind', [lis(9, H), addi(9, 9, HI)], (), 0),
         ('written over', [lis(9, H), addi(9, 0, 0), addi(3, 9, LO)], (), 0), ('a load over it', [lis(9, H), d(32, 9, 1, 0x50), addi(3, 9, LO)], (), 0), ('a compare is no write', [lis(9, H), d(11, 9 & 28, 9, 0), d(36, 9, 1, 0x50), addi(3, 9, LO)], (), 1), ('a float load is none either', [lis(9, H), 31 << 26 | 9 << 21 | 4 << 16 | 5 << 11 | 535 << 1, addi(3, 9, LO)], (), 1),
         ("a call of SEGA's in between", [lis(9, H), b(HOOK + 4, 0x82269D00, 1), addi(3, 9, LO)], (), 0), ('the same, a register that is kept', [lis(30, H), b(HOOK + 4, 0x82269D00, 1), addi(3, 30, LO)], (), 1),
         ('the second half in our stub', [lis(9, H), b(HOOK + 4, CAVE, 1), NOP], [addi(3, 9, LO), BLR], 1), ('the first half in our stub', [b(HOOK, CAVE, 1), addi(3, 9, LO)], [lis(9, H), BLR], 1), ('there and back by jumps', [b(HOOK, CAVE), addi(3, 9, LO)], [lis(9, H), b(CAVE + 4, HOOK + 4)], 1),
         ('a branch around', [lis(9, H), 0x419A0008, lis(9, 0), addi(3, 9, LO)], (), 1), ('a loop that counts up to it is not followed', [lis(9, H), addi(9, 9, LO - 0x200), addi(9, 9, 4), b(HOOK + 12, HOOK + 8)], (), 0), ('a word in our own row', [NOP], [LO + 8], 1))
for what, hook, cave, want in CASES:
    p = made(hook, cave); found = [x for x in sure(p, LO, HI) if x[3].split(',')[0] in ('hook', 'cave')]; check(bool(found) == bool(want), '%s: %s' % (what, found))
check(any(x[0] == 'before' for x in made([lis(9, H), addi(9, 9, LO - 0x20)]).reached(LO, HI)), 'a list that begins just before is told')
print('%d wrong' % bad if bad else 'free_space_test ok (%d rows, %d made-up cases)' % (len(rows), len(CASES))); sys.exit(bool(bad))
