"""Who can reach an address range of the beta's program, with today's whole game patch in it (added 2026-12-30; dev tool, reads only). Before code or words are put into a place that looks free, and after: nobody else may come there.
usage: python -X utf8 tools/free_space.py <first> <last> [original]      hex, both included; original: SEGA's program without our rows. Exit code 1 when somebody can. tools/free_space_test.py checks it

What it looks for, everywhere outside the range:
  jump     a branch or a call into it (b, bl, bc)
  address  an address put together from two halves (lis, then addi, ori, or a load or store with an offset): each lis is followed through the program, on every way it can go, through our hooks into our code and back, through copies
           (mr) and added offsets, until its register is written again or a call may have changed it
  word     the address as a word in the data (tables of functions, lists of names), or in one of our own rows
and, told but not counted as reached:
  maybe    the address as a word among SEGA's code (8270xxxx is also the instruction lwz r19), or a lis that is alive where a function goes on through a jump table and has a fitting second half there; letters of our texts that
           read as a jump
  before   somebody makes an address up to NEAR bytes before the range: a list that begins there could go on into it
  function SEGA's own function begins in the range (.pdata)

What it can NOT see, so that "nobody" is not a proof:
  - an address half (or a whole address outside the range) that is handed on through memory, through another register than by mr, or as an argument of a call: base + index, a pointer in a structure, a pointer the server sends
  - a list or a structure that begins more than NEAR bytes before the range and is long enough to reach into it, copies and clearing of whole areas included. A pointer that a loop counts up is followed once round, not to the loop's end
  - what is written there while the game runs by others than this patch: other patch files (cel shading), the Item Manager (mag_table), the emulator. tools/patch_memory.py is the list of who has which part"""
import os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import patch_check      # noqa: E402

BASE, END = 0x82000000, 0x829A0000
PDATA, TEXT = (0x820E5400, 0x8210E9F8), (0x82110000, 0x82710000)      # the program's list of its functions; its code, and ours behind it
KEEPERS = (0x8263A540, 0x8263A5F4)      # __savegprlr and __restgprlr: the only calls that leave r3 to r11 as they are
NEAR, STEPS = 0x40, 300000
SIZE = {32: 4, 33: 4, 34: 1, 35: 1, 36: 4, 37: 4, 38: 1, 39: 1, 40: 2, 41: 2, 42: 2, 43: 2, 44: 2, 45: 2, 46: 4, 47: 4, 48: 4, 49: 4, 50: 8, 51: 8, 52: 4, 53: 4, 54: 8, 55: 8, 58: 8, 62: 8}      # loads and stores with an offset
UPDATES = {33, 35, 37, 39, 41, 43, 45, 49, 51, 53, 55}      # those that write the address back into its register
LOADS = {32, 33, 34, 35, 40, 41, 42, 43}
X_TO_A = {24, 26, 27, 28, 58, 60, 124, 284, 316, 412, 444, 476, 536, 539, 792, 794, 824, 826, 827, 922, 954, 986}      # op 31, logic and shifts: they write the second register named
X_NONE = {0, 4, 7, 32, 39, 54, 68, 71, 86, 103, 135, 144, 146, 149, 150, 151, 167, 178, 199, 214, 215, 231, 246, 278, 359, 407, 467, 470, 487, 519, 535, 551, 598, 599, 647, 661, 662, 663, 679, 725, 727, 775, 807, 854, 903, 918, 935, 982, 983, 1014}      # compares, stores, float and vector loads, cache
X_UPDATE_STORE, X_UPDATE_LOAD, X_UPDATE_FLOAT = {181, 183, 247, 439, 695, 759}, {53, 55, 119, 311, 373, 375}, {567, 631}
signed = lambda v, bits: (v & (1 << bits) - 1) - ((v & 1 << bits - 1) << 1)


def value(r):
    """A patch row's bytes."""
    t, v = r['type'], r['value']
    if t == 'bytes': return bytes.fromhex(v)
    if t == 'array': return v.encode('latin1').ljust(r['max_len'] + 1, b'\0')      # only its length counts here: {server} and the like are filled in later
    if t in ('f32', 'f64'): return struct.pack('>f' if t == 'f32' else '>d', float(v))
    return (int(str(v), 0) & (1 << 8 * patch_check.SIZES[t]) - 1).to_bytes(patch_check.SIZES[t], 'big')


def writes(v):
    """The registers (r0 to r31) an instruction writes."""
    op, d, a = v >> 26, v >> 21 & 31, v >> 16 & 31
    if op in (7, 8, 12, 13, 14, 15): return {d}
    if op in (20, 21, 23, 24, 25, 26, 27, 28, 29, 30): return {a}
    if op == 46: return set(range(d, 32))
    if op in SIZE and op not in (58, 62): return ({d} if op in LOADS else set()) | ({a} if op in UPDATES else set())
    if op == 58: return {d} | ({a} if v & 3 == 1 else set())
    if op == 62: return {a} if v & 3 == 1 else set()
    if op == 31:
        x = v >> 1 & 0x3FF
        if x in X_TO_A: return {a}
        if x in X_NONE: return set()
        if x in X_UPDATE_STORE or x in X_UPDATE_FLOAT: return {a}
        return {d, a} if x in X_UPDATE_LOAD else {d}
    return set()


class Program:
    def __init__(s, rows=()):
        """rows: patch rows as gen.patch_rows() gives them; none: SEGA's program"""
        image = patch_check.image()
        if image is None: raise SystemExit('free_space: no program at ' + patch_check.PE)
        s.m = bytearray(image.ljust(END - BASE, b'\0')); s.rows = []
        for r in rows:
            at, b = int(r['address'], 16), value(r); s.m[at - BASE:at - BASE + len(b)] = b; s.rows.append((at, at + len(b), r['id']))
        s.words = struct.unpack('>%dI' % ((END - BASE) // 4), s.m); s.functions = []
        for at in range(PDATA[0], PDATA[1], 8):
            start, info = struct.unpack_from('>II', image, at - BASE)
            if start: s.functions.append((start, start + 4 * (info >> 8 & 0x3FFFFF)))
        s.functions.sort(); s.owners, s.callers = {}, None
        for lo, hi, name in s.rows: s.owners.update((a, (lo, hi, name)) for a in range(lo & ~3, hi, 4))

    def word(s, at): return s.words[at - BASE >> 2]
    def name(s, at): return s.owners[at][2] if at in s.owners else 'SEGA'
    def target(s, at):
        """Where a branch goes, None for anything else."""
        v = s.word(at); op = v >> 26
        if op == 18: return (signed(v & 0x3FFFFFC, 26) + (0 if v & 2 else at)) & 0xFFFFFFFF
        if op == 16: return (signed(v & 0xFFFC, 16) + (0 if v & 2 else at)) & 0xFFFFFFFF

    def text(s, at):
        """Letters in one of our rows, not an instruction: this word and those beside it."""
        return at in s.owners and all(c == 0 or 32 <= c < 127 for c in s.m[at - BASE - 4:at - BASE + 8])

    def returns(s, at):
        """Where one of our stubs goes back to: behind every call into its row."""
        if s.callers is None:
            s.callers = {}
            for p in range(*TEXT, 4):
                if s.word(p) >> 26 == 18 and s.word(p) & 1 and s.target(p) in s.owners: s.callers.setdefault(s.owners[s.target(p)], []).append(p + 4)
        return s.callers.get(s.owners.get(at), [])

    def next(s, at, reg):
        """Where the program can go on with the register unchanged by a call; None: through a jump table."""
        v = s.word(at); op = v >> 26; to = s.target(at); link = v & 1; volatile = reg == 0 or 3 <= reg <= 12
        if op in (16, 18):
            if not link: return [to] if op == 18 or (v >> 21 & 0x14) == 0x14 else [to, at + 4]
            if to in s.owners: return [to, at + 4]      # a stub of ours: it may use what the caller has, and leave it
            return [at + 4] if not volatile or KEEPERS[0] <= to < KEEPERS[1] and reg != 12 else []
        if op == 19 and v >> 1 & 0x3FF in (16, 528):
            always = (v >> 21 & 0x14) == 0x14
            if link: return [] if volatile else [at + 4]
            if v >> 1 & 0x3FF == 528 and always: return None
            return (s.returns(at) if v >> 1 & 0x3FF == 16 else []) + ([] if always else [at + 4])
        return [at + 4]

    def follow(s, start, lo, hi):
        """What a lis comes to: yields (kind, instruction, address)."""
        v = s.word(start); todo = [(start + 4, v >> 21 & 31, (v & 0xFFFF) << 16)]; seen, rounds = set(), {}
        while todo:
            state = at, reg, have = todo.pop()
            if state in seen or not TEXT[0] <= at < TEXT[1] or lo <= at < hi: continue
            seen.add(state)
            if len(seen) > STEPS: yield 'maybe', at, have; return
            v = s.word(at); op, d, a = v >> 26, v >> 21 & 31, v >> 16 & 31; made = None; size = 1
            if op in (14, 15) and a == reg: made = have + (signed(v, 16) << (16 if op == 15 else 0)) & 0xFFFFFFFF; into = d
            elif op == 24 and d == reg and v & 0xFFFF: made = have | v & 0xFFFF; into = a
            elif op in SIZE and a == reg: made = have + signed(v & (0xFFFC if op in (58, 62) else 0xFFFF), 16) & 0xFFFFFFFF; size = SIZE[op] * (32 - d if op in (46, 47) else 1); into = a if op in UPDATES or op in (58, 62) and v & 3 == 1 else None
            elif (op == 31 and v >> 1 & 0x3FF == 444 and d == reg and v >> 11 & 31 == reg) or (op == 24 and d == reg): made = have; into = a      # mr; ori with nothing
            if made is not None:
                if made < hi and made + size > lo: yield 'address', at, made; into = None      # it is there: enough
                elif lo - NEAR <= made < lo: yield 'before', at, made
                if into == reg and op != 24: rounds[at] = rounds.get(at, 0) + 1      # a register that adds to itself: a loop, the second time it comes here
                if into is not None and rounds.get(at, 0) < 3 and lo - 0x8000 <= made < hi + 0x8000: todo.append((at + 4, into, made))
            if reg in writes(v): continue
            go = s.next(at, reg)
            if go is None:      # a jump table: any place of the function could be next
                f = next((f for f in s.functions if f[0] <= at < f[1]), None)
                for p in range(*f, 4) if f else ():
                    w = s.word(p)
                    if w >> 26 in (14, *SIZE) and w >> 16 & 31 == reg and lo <= have + signed(w, 16) < hi: yield 'maybe', p, have + signed(w, 16)
            else: todo += [(p, reg, have) for p in go]

    def reached(s, lo, hi):
        """[(kind, where from, where to, whose)], the range being lo up to hi - 1"""
        out = {}; put = lambda kind, at, to, more='': out.setdefault((kind, at, to), s.name(at) + more)
        for at in range(*TEXT, 4):
            if lo <= at < hi: continue
            v = s.word(at); op = v >> 26; to = s.target(at)
            if to is not None and lo <= to < hi: put('maybe' if s.text(at) else 'jump', at, to)
            if lo <= v < hi: put('word' if at in s.owners else 'maybe', at, v)
            if op == 15 and not v >> 16 & 31 and lo - 0x18000 < (v & 0xFFFF) << 16 < hi + 0x18000:
                for kind, p, to in s.follow(at, lo, hi): put(kind, p, to, ', lis at %08X' % at)
        for at in range(BASE, END, 4):
            if TEXT[0] <= at < TEXT[1] or PDATA[0] <= at < PDATA[1] or lo <= at < hi: continue
            if lo <= s.word(at) < hi: put('word', at, s.word(at))
        for f in s.functions:
            if lo < f[1] and f[0] < hi: put('function', f[0], f[1] - 1)
        real = {(at, to) for kind, at, to in out if kind == 'address'}
        return sorted((kind, at, to, whose) for (kind, at, to), whose in out.items() if kind != 'maybe' or (at, to) not in real)


def certain(found): return [x for x in found if x[0] in ('jump', 'address', 'word')]


def main():
    if len(sys.argv) < 3 or not all(re.fullmatch('(0x)?[0-9A-Fa-f]{8}', a) for a in sys.argv[1:3]): raise SystemExit(__doc__)
    lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16) + 1; rows = []
    if 'original' not in sys.argv:
        import gen; rows = gen.patch_rows()
    p = Program(rows); found = p.reached(lo, hi); sure = certain(found)
    for kind, at, to, whose in found: print('%-8s %08X %s %08X   %s' % (kind, at, '-' if kind == 'function' else '->', to, whose))
    here = sorted({n for a, b, n in p.rows if a < hi and b > lo}); filled = sum(map(bool, p.m[lo - BASE:hi - BASE]))
    print('%08X-%08X (%d patch rows in): %s; %d of %d bytes are not 0%s' % (lo, hi - 1, len(rows), '%d ways into it' % len(sure) if sure else 'nobody found who reaches it', filled, hi - lo, '; rows there: ' + ', '.join(here) if here else ''))
    return bool(sure)


if __name__ == '__main__': sys.exit(main())
