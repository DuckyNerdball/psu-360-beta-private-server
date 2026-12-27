"""What a hit gives or costs its owner, worked out by Sega's own function (added 2026-12-27): 823A6780 run in tools/ppc_emu.py with the shares of sheets/drains.json. usage: python -X utf8 tools/drains_test.py [<file to write the cases to>]
Each case: does, level, health taken, health, full -> amount, status word, second word, health after. The server's own sum (server/Data/Drains.cs) is checked against the same cases by the file's reader."""
import json, os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, unused_weapons as U      # noqa: E401, E402

E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read()); u = lambda a: E.u(a, 4); asm = lambda *w: b''.join(struct.pack('>I', x) for x in w)
OWNER, VT, CODE, TABLES, COMMON, HP, ATTACK, SEEN, ME = (0x50A00000 + i * 0x1000 for i in range(9))
def single(x): return struct.unpack('>f', struct.pack('>f', x))[0]
def give(at, value): E.wr(at, asm(0x3C600000 | value >> 16, 0x60630000 | value & 0xFFFF, 0x4E800020))


E.w(OWNER, VT); E.w(VT + 0x94, CODE); give(CODE, TABLES); E.w(TABLES + 0xC, COMMON)
E.wr(0x823ABC78, asm(0x3CA00000 | HP >> 16, 0x60A50000 | HP & 0xFFFF, 0x80C50000, 0x90C40020, 0x80C50004, 0x90C40024, 0x38C00000, 0x90C40000, 0x38600001, 0x4E800020))      # the owner's status read: their health and full health
E.wr(0x823ABC40, asm(0x3CA00000 | SEEN >> 16, 0x60A50000 | SEEN & 0xFFFF, 0x80C40020, 0x90C50000, 0x4E800020))      # and written back
E.wr(0x823A65F8, asm(0x3CA00000 | SEEN >> 16, 0x60A50000 | SEEN & 0xFFFF, 0x38C00001, 0x90C5000C) + b''.join(asm(0x80C40000 | o, 0x90C50000 | 0x10 + i * 4) for i, o in enumerate((4, 0x14, 0x18, 0x34, 0x38, 0x3C, 0x54, 0x58))) + asm(0x4E800020))      # and told
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets', 'drains.json'), encoding='utf-8')); dice = random.Random(1); out, bad = [], 0
for name, bit, row in (('gives', 0x1000000, 0), ('costs', 0x2000000, 1)):
    for beta in (0, 1):
        shares = d['beta_shares' if beta else 'shares']; E.wr(COMMON + 0xC, bytes(shares['gives'] + shares['costs'] + shares['stronger']))
        for k in range(300):
            level, taken, full = dice.randint(1, 5), dice.choice((0, 1, 3, 4, 5, dice.randint(1, 99), dice.randint(1, 9999))), dice.randint(1, 3000); hp = dice.choice((full, 1, dice.randint(1, full)))
            E.wr(ATTACK, struct.pack('>IIIIBBBB', 0x1208, bit, 0, 0, 0, 0, level - 1, 0)); E.w(HP, hp); E.w(HP + 4, full); E.w(SEEN + 0xC, 0); E.call(0x823A6780, ME, OWNER, ME, 0x1234, ATTACK, taken)
            told = u(SEEN + 0xC); amount, who, to, status, word, left, first, second = (u(SEEN + 0x10 + i * 4) if told else 0 for i in range(8)); now = u(SEEN) if told else hp
            share = int(single(single(shares[name][level - 1] * taken) * single(0.01))); want = min(share, full - hp if row == 0 else hp)
            fine = (amount, now) == (want, hp + want if row == 0 else hp - want) and (not told or (who, to, first, second, left) == (0xFFFFFFFF, 0x1234, 0, bit, now) and status & 0x80001 == (0x80000 if row == 0 else 1) and bool(status & 0x20000) == (now == 0)); bad += not fine
            if not fine and bad < 6: print('BAD ', name, level, taken, hp, full, 'Sega', amount, now, hex(status), 'ours', want)
            out.append((row, beta, level, taken, hp, full, amount))
print('%d hits, %d of them moved health' % (len(out), sum(1 for x in out if x[6])))
if len(sys.argv) > 1: open(sys.argv[1], 'w').write('\n'.join('\t'.join(map(str, x)) for x in out))
print('PASS' if not bad else '%d wrong' % bad); sys.exit(bool(bad))
