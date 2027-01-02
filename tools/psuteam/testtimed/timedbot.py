"""AOTI's timed hits, on a practice server (added 2026-12-29). run.sh starts it. usage: timedbot.py <account> <host> <rows file> <mode>
windows: every weapon type, a man and a woman at once: blows in the middle of the window, just inside both its ends, clearly too early, clearly too late, the first of all; the damage of a timed critical against an ordinary one.
rules: the first blow, seven and more in a row, the bit on every blow at a wrong pace, hits with no blow before them, steps and other hits between two blows, a photon art. two: two players at once. creatures: creatures' blows on players.
off: the blows of 'windows' at a server with the switch on 0: every share the ordinary one. ONLY="9 13": these weapon types only; REPS (3): how often each chain of three blows is played, HITS (8): hits in each blow."""
import os, sys
HERE_TIMED = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); TOP_ = HERE_TIMED + '/..'; s_ = open(TOP_ + '/testunused/unusedbot.py', encoding='utf-8').read(); __file__ = TOP_ + '/testunused/unusedbot.py'
exec(compile(s_[:s_.index("if MODE in ('fight', 'off', 'low'")], 'unusedbot', 'exec')); e_ = open(TOP_ + '/testelement/elementbot.py', encoding='utf-8').read(); exec(compile(e_[e_.index('def start('):e_.index('ENEMY = {')], 'elementbot', 'exec'))
exec(compile(open(HERE_TIMED + '/blows.py', encoding='utf-8').read(), 'blows', 'exec')); import base64
KINDS = 'Sword Knuckles Spear DoubleSaber Axe TwinSabers TwinDaggers TwinClaws Saber Dagger Claw Whip Slicer Rifle Shotgun Bow Grenade Laser TwinHandguns Handgun Crossbow Cards Machinegun Rod Wand'.split()
ONLY = [int(x) for x in os.environ.get('ONLY', '').split()] or list(range(1, 26)); REPS, HITS = int(os.environ.get('REPS', 3)), int(os.environ.get('HITS', 8))
CODE = {t: min(c for c in DETAIL if c.startswith('01%02x' % t)) for t in range(1, 26)}; bag = lambda base: [(base + t, int(CODE[t], 16), 1, KINDS[t - 1]) for t in range(1, 26)]      # ids of their own: the server gives new ones where two players' are the same
_write = write_save      # the first player a man, the second a woman: the rows of some weapons differ
def write_save(path, s):
    def sex(m): b = bytearray(base64.b64decode(m[2])); b[0x41] = int(path[:-5].endswith('2')); return m[1] + base64.b64encode(bytes(b)).decode() + '"'
    _write(path, re.sub(r'("Block":")([^"]+)"', sex, s, count=1))
print('   windows from', os.path.basename(W.FILE), 'at %g frames a second' % W.FPS); d_ = W.differences(); W.FILE == W.OWN or ok('the sheet has the game file\'s marks', not d_, d_[:6])
A = make(1, bag(0x7000), ['Gravity Strike'], level=110); C = make(2, bag(0x7100), ['Gravity Strike'], level=110); start(A, C); A.sex, C.sex = 'm', 'w'; A.gun, C.gun = 0x7000, 0x7100; FOES_ = list(FOE.values()); A.foe, C.foe = FOES_[0], FOES_[3]; [quick(P) for P in (A, C)]
def wear(P, t): i = P.gun + t; item_action(P, slot(P, i), 1, i); P.drain(.25); P.weapon = t; P.held_ = i
def hold(P, t):
    """in hand; a one-handed gun beside a saber, as players carry it: 0102 names no weapon, the stance (0104, flag 2: the left hand's gun is up) says which of the two it is"""
    left = 20 <= t <= 23; left and wear(P, 9); wear(P, t); q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', P.gid); q[0x34:0x38] = struct.pack('<I', 2 if left else 0); P.send(q); P.drain(.1)
def before(P, row): return W.mark(P.weapon, P.sex, row)
def chain(P, place, n=HITS, bit=True, first=False):
    """one combo, each blow so many frames after the one before it: [(row of the blow before, its hits)]; the first blow has no bit unless first. A gun shoots, and shoots again. A blow the bot itself got to too late (more than half a frame) counts for nothing"""
    combo = [(20, 0x12), (21, 0x13)] if P.weapon < 14 else [(20, 0x11)] * 2; act(P, 0x11); out = [(0, report(P, P.foe, P.held_, n, first))]
    for row, step in combo:
        f = W.moment(P.weapon, P.sex, row, place) if before(P, row) else 20      # no window at all: 20 frames, where most weapons have theirs
        if f is None: break
        hold_until(P, f); slip = P.slip; act(P, step); got = report(P, P.foe, P.held_, n, bit)
        if slip < .5: out.append((row, got))
        else: P.slips = getattr(P, 'slips', 0) + 1
    return out
PLACES = ('middle', 'start', 'end', 'early', 'late')
def study(P, types, into):
    for t in types:
        hold(P, t); r = into[t, P.sex] = {k: {} for k in PLACES}; r['plain'] = Tally()
        for _ in range(2): time.sleep(.05); act(P, 0x11); r['plain'].add(report(P, P.foe, P.held_, 78))
        for place in PLACES:
            for _ in range(REPS if place in ('middle', 'early', 'late') else 1):
                for row, got in chain(P, place): r[place].setdefault(row, Tally()).add(got)
        if P is A: print('   %-12s done' % KINDS[t - 1], flush=True)
def total(r, place): return sum((x for row, x in r[place].items() if row), Tally())
def windows(on):
    R_ = {}; together(lambda: study(A, ONLY, R_), lambda: study(C, ONLY, R_)); has = lambda t: before_(t, 'm'); before_ = lambda t, s: W.mark(t, s, 20) is not None
    plain = sum((r['plain'] for r in R_.values()), Tally()); p = plain.crit / plain.n; print('   ordinary blows, no bit: %s critical, %.1f percent; the bot was too late itself %d times' % (plain, p * 100, sum(getattr(P, 'slips', 0) for P in (A, C))))
    name = lambda k: '%s %s' % (KINDS[k[0] - 1], k[1]); dead = [name(k) for k, r in R_.items() if not r['plain'].n]; ok('every weapon hurts the creature', not dead, ', '.join(dead)); L = {k: r for k, r in R_.items() if r['plain'].n}
    print('   critical of landed hits   %s' % '  '.join('%-7s' % x for x in ('no bit', 'first') + PLACES), ' damage: ordinary, ordinary critical, timed')
    for k, r in sorted(L.items()):
        first = sum((r[x].get(0, Tally()) for x in PLACES), Tally()); r['first'] = first; m = total(r, 'middle'); q = lambda s: '%d-%d' % (min(s), max(s)) if s else '-'
        print('   %-24s  %s' % (name(k), '  '.join('%-7s' % x for x in [r['plain'], first] + [total(r, x) for x in PLACES])), '', q(r['plain'].plain), q(r['plain'].hard), q(m.hard) if has(k[0]) else 'no window')
    timed = {k: r for k, r in L.items() if has(k[0])}; none = {k: r for k, r in L.items() if not has(k[0])}
    def judge(what, group, good):
        bad = [name(k) for k, r in group.items() if not good(r)]; group and ok('%s: %d of %d' % (what, len(group) - len(bad), len(group)), not bad, ', '.join(bad))
    every = lambda place: lambda r: bool([1 for row in r[place] if row]) and all(sure(x) for row, x in r[place].items() if row); luck = lambda place: lambda r: ordinary(total(r, place), p)
    for place, what in (('middle', 'in the middle of the window'), ('start', 'just after it opens'), ('end', 'just before it closes')): judge('%s, %s' % (what, 'every hit critical' if on else 'the ordinary share'), timed, every(place) if on else luck(place))
    for place, what in (('early', 'clearly too early'), ('late', 'clearly too late')):
        G = {k: r for k, r in timed.items() if total(r, place).n}; judge(what + ', the ordinary share', G, luck(place)); s = sum((total(r, place) for r in G.values()), Tally()); G and ok('   all of them together %s' % s, ordinary(s, p, 1e4), '%.1f percent' % (100 * s.crit / s.n))
        if len(G) < len(timed): print('   not tested %s, the window opens too soon:' % what, ', '.join(name(k) for k in timed if k not in G))
    judge('weapons without a window, the bit set all the same: the ordinary share', none, lambda r: ordinary(sum((total(r, x) for x in PLACES), Tally()), p)); judge('the first blows, no bit: the ordinary share', L, lambda r: ordinary(r['first'], p))
    def damage(r):      # a critical is one and a half times the blow before it was cut to a whole number
        m = sum((total(r, x) for x in ('middle', 'start', 'end')), Tally()); lo, hi = int(1.5 * min(r['plain'].plain)), int(1.5 * (max(r['plain'].plain) + 1)); return (every('middle')(r) or not on) and all(lo <= d <= hi for d in m.hard | r['plain'].hard) and (not m.hard or not r['plain'].hard or (min(r['plain'].hard) - 1 <= min(m.hard) and max(m.hard) <= max(r['plain'].hard) + 1))
    judge('a critical in the window hurts as much as an ordinary critical', timed, damage)
    lost = lambda g: sum((g(r) for r in timed.values()), Tally()); a, b = lost(lambda r: total(r, 'middle')), lost(lambda r: r['plain']); print('   missed: %d of %d in the middle of the window, %d of %d ordinary' % (a.miss, a.miss + a.n, b.miss, b.miss + b.n))
def share(P, n=6):
    """the ordinary share with this weapon"""
    t = Tally()
    for _ in range(n): act(P, 0x11); t.add(report(P, P.foe, P.held_, 78)); time.sleep(.02)
    return t
def rules():
    hold(A, 9); hold(C, 9); base = share(A, 20); p = base.crit / base.n; print('   a saber\'s ordinary blows: %s critical, %.1f percent' % (base, p * 100)); row = lambda k: 20 + k % 3; mid = lambda k: W.moment(9, 'm', row(k), 'middle')
    t = Tally()
    for _ in range(6): time.sleep(3); act(A, 0x11); t.add(report(A, A.foe, A.held_, 40, True))
    ok('the first blow after three seconds of rest, with the bit: the ordinary share, %s' % t, ordinary(t, p))
    def run_of(n, plain=0):      # blow after blow, each in the middle of the window of the one before; one letter each: T every hit critical, . not
        time.sleep(3); act(A, 0x11); out = [Tally(report(A, A.foe, A.held_, 12, not plain))]
        for k in range(1, n): hold_until(A, mid(k - 1)); act(A, 0x11 + k % 3); out.append(Tally(report(A, A.foe, A.held_, 12, k >= plain)))
        return ''.join('T' if sure(x) else '.' for x in out)
    got = [run_of(16) for _ in range(2)]; want = ('.' + 'T' * W.MOST) * 3; ok('sixteen in a row at the right pace: the first is not timed, then %d, then one is not, and so on: %s' % (W.MOST, got), all(g == want[:16] for g in got), 'wanted ' + want[:16])
    ok('   the first %d timed' % W.MOST, all(g[1:1 + W.MOST] == 'T' * W.MOST for g in got)); ok('   and the seventh is not', all(g[1:1 + W.MOST] == 'T' * W.MOST and g[1 + W.MOST] == '.' for g in got))
    g = run_of(12, 4); w = '....' + 'T' * W.MOST + '.T'; ok('four blows at the right pace that the game does not call timed, then the bit on each: only blows with the bit count towards the %d: %s' % (W.MOST, g), g == w, 'wanted ' + w)
    for frames in (2, 5):
        t = Tally(); time.sleep(3)
        for k in range(80):
            if k: hold_until(A, frames)
            act(A, 0x11 + k % 3); t.add(report(A, A.foe, A.held_, 6, True))
        ok('the bit on every one of 80 blows, %d frames apart: the ordinary share, %s' % (frames, t), ordinary(t, p))
    t = Tally(); time.sleep(3)
    for k in range(20): t.add(report(A, A.foe, A.held_, 12, True)); time.sleep(mid(k) / W.FPS)
    ok('hits with the bit and no blow before them, at the right pace: the ordinary share, %s' % t, ordinary(t, p))
    def pair(between=None, n=8, reps=8, hits=1):
        t = Tally()
        for _ in range(reps):
            act(A, 0x11); report(A, A.foe, A.held_, 1)
            if between: hold_until(A, 12); between()
            hold_until(A, mid(0)); act(A, 0x12)
            for _ in range(hits): t.add(report(A, A.foe, A.held_, n, True))
        return t
    t = pair(); ok('blow and blow: %s critical' % t, sure(t)); t = pair(n=3, hits=4); ok('   one timed blow that strikes four times, each in a message of its own: %s' % t, sure(t))
    t = pair(lambda: act(A, 0, 1)); ok('   the player moves in between (0102 of kind 1): %s' % t, sure(t)); t = pair(lambda: act(A, 0, 8)); ok('   a side step in between (kind 8): %s' % t, sure(t))
    t = pair(lambda: report(A, A.id, 0, 1, by=FOES_[1])); ok('   a creature strikes the player in between: %s' % t, sure(t))
    # Gravity Strike after the third blow, and its second part after the first
    arts = [a['Name'] for a in A.account()['Arts']]; item_action(A, slot(A, A.held_), 3, A.held_, arts.index('Gravity Strike'), 0); A.drain(.4); part = lambda k: A.held_ | k << 29; got = {k: [Tally(), Tally()] for k in (1, 2)}
    for place, i in (('middle', 0), ('late', 1)):
        for _ in range(6):
            act(A, 0x13); report(A, A.foe, A.held_, 1); hold_until(A, W.moment(9, 'm', 22, place)); act(A, 0x21, ART_); got[1][i].add(report(A, A.foe, part(1), 6, True))
            if W.mark(9, 'm', 23): hold_until(A, W.moment(9, 'm', 23, place)); act(A, 0x31, ART_); got[2][i].add(report(A, A.foe, part(2), 6, True))
    for k, what in ((1, 'an art\'s first part after the third blow'), (2, 'its second part after the first')):
        a, b = got[k]; a.n + a.miss and ok('%s: timed %s, too late %s critical' % (what, a, b), sure(a) and ordinary(b, p)); b.plain and a.hard and ok('   and the timed one hurts one and a half times as much: %s, untimed %s' % (sorted(a.hard), sorted(b.plain)), all(1.5 * min(b.plain) * .97 <= d <= 1.5 * (max(b.plain) + 1) * 1.03 for d in a.hard))
def two():
    [hold(P, 9) for P in (A, C)]; base = Tally(); [base.add(report(P, P.foe, P.held_, 78)) for P in (A, C) for _ in range(10)]; p = base.crit / base.n
    def play(P, place, reps, into): [into.add(got) for _ in range(reps) for row, got in chain(P, place) if row]
    for X, Y in ((A, C), (C, A)):
        a, b = Tally(), Tally(); together(lambda: play(X, 'middle', 8, a), lambda: play(Y, 'early', 14, b)); ok('both at once, %s times and %s strikes too early, both with the bit: %s and %s critical' % (X.sex, Y.sex, a, b), sure(a) and ordinary(b, p))
        a, b = Tally(), Tally(); Y.foe, keep = X.foe, Y.foe
        def lean():      # the other sends only hits with the bit, right behind each timed blow, on the same creature
            for _ in range(8):
                for row, got in chain(X, 'middle'):
                    if row: a.add(got); b.add(report(Y, Y.foe, Y.held_, 8, True))
        lean(); Y.foe = keep; ok('   %s only sends hits with the bit behind %s\'s: %s and %s' % (Y.sex, X.sex, a, b), sure(a) and ordinary(b, p))
    a, b = Tally(), Tally(); together(lambda: play(A, 'middle', 8, a), lambda: play(C, 'middle', 8, b)); ok('both time: %s and %s' % (a, b), sure(a) and sure(b))
def creatures():
    hold(C, 9); n = 0; by = FOES_[1]; numbers = [k for k, x in enumerate(ATT[KIND[list(FOE)[1]]]) if int(x.split()[0], 16) & 0x1600 == 0x1200][:2]; got = {}
    for bit in (False, True):
        for k in numbers:
            for _ in range(8): got.setdefault(bit, Tally()).add(report(C, C.id, k, 60, bit, by=by))
    a, b = got[False], got[True]; p = (a.crit + b.crit) / max(1, a.n + b.n); ok('a creature\'s blows on a player, without the bit %s, with it %s critical' % (a, b), a.n and b.n and 0 < p < .3 and ordinary(a, p) and ordinary(b, p))
    t = Tally()
    for _ in range(12): act(C, 0x11); report(C, C.foe, C.held_, 1); hold_until(C, W.moment(9, 'w', 20, 'middle')); act(C, 0x12); t.add(report(C, C.id, numbers[0], 30, True, by=by))
    ok('   and while that player times: %s' % t, ordinary(t, p))
def same():
    """the same blows with the same dice, every byte of the answers written down: same.sh compares two servers' lists. BITS=0: no blow has the bit"""
    bits = os.environ.get('BITS') != '0'
    for t in ONLY:
        for P in (A, C):
            hold(P, t); record(P, '%s %s, no bit' % (KINDS[t - 1], P.sex), lambda: (act(P, 0x11), report(P, P.foe, P.held_, 40, wait=False)))
            for place in ('middle', 'late'):
                record(P, '%s %s, %s, blow 1' % (KINDS[t - 1], P.sex, place), lambda: (act(P, 0x11), report(P, P.foe, P.held_, 4, wait=False)))
                for row, step in ((20, 0x12), (21, 0x13)) if t < 14 else ((20, 0x11), (20, 0x11)):
                    hold_until(P, W.moment(t, P.sex, row, place) if W.mark(t, P.sex, row) else 20); record(P, '%s %s, %s, step %x' % (KINDS[t - 1], P.sex, place, step), lambda: (act(P, step), report(P, P.foe, P.held_, 6, bits, wait=False)))
    hold(A, 9); arts = [a['Name'] for a in A.account()['Arts']]; item_action(A, slot(A, A.held_), 3, A.held_, arts.index('Gravity Strike'), 0); A.drain(.4)
    for k in range(6):
        act(A, 0x13); hold_until(A, W.moment(9, 'm', 22, 'middle')); record(A, 'art, part 1, %d' % k, lambda: (act(A, 0x21, ART_), report(A, A.foe, A.held_ | 1 << 29, 4, bits, wait=False)))
        hold_until(A, W.moment(9, 'm', 23, 'middle')); record(A, 'art, part 2, %d' % k, lambda: (act(A, 0x31, ART_), report(A, A.foe, A.held_ | 2 << 29, 4, bits, wait=False)))
    for f, foe in FOE.items():
        for k in range(min(6, len(ATT[KIND[f]]))): record(C, '%s, attack %d on a player' % (f, k), lambda: report(C, C.id, k, 5, bits, by=foe, wait=False), foe)
    written(); ok('%d answers written down' % len(LIST_), len(LIST_) > 50)
if MODE == 'same': same()
elif MODE in ('windows', 'off'): windows(MODE == 'windows')
elif MODE == 'rules': rules()
elif MODE == 'two': two()
elif MODE == 'creatures': creatures()
else: fail('no such mode: ' + MODE)
print('PASS' if checks and all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks), flush=True)
