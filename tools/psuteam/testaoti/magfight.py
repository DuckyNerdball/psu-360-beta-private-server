"""A T-Mag casts, a second player sees both kinds of mag put on, and an R-Mag's shots at one creature: how many hit and what they do (added 2026-12-26). magfight.sh starts it.
usage: magfight.py <account> <host> <rows file> 0 | 1      0: the server knows the mags by today's numbers, 1: by AOTI's (sheets/mag_types.json types). SHOTS (400): shots of each R-Mag. LEFT: the hand of the T-Mags, else as the sheet has it."""
import os, sys
TYPES = sys.argv[-1] == '1'; HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/../testunused/unusedbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/../testunused/unusedbot.py'
exec(compile(s_[:s_.index("if MODE in ('fight', 'off', 'low'):")], 'unusedbot', 'exec'))
MT = json.load(open(HERE + '/../sheets/mag_types.json', encoding='utf-8')); MAGS = {m['name']: m for m in MT['mags']}; LEFT = os.environ.get('LEFT', str(int(TYPES and next(r['value'] for r in MT['rows'] if r['id'] == 'left_hand')))) == '1'      # a T-Mag is in the left hand since 2026-12-26 (left_hand 1): it casts only once that hand is out (the sheet says so; LEFT=0 or 1 for a server built otherwise)
code = lambda n: MAGS[n]['code' if TYPES else 'old']; WAIT = {'Duke': 60, 'Elsral': 60}; SHOTS = int(os.environ.get('SHOTS', 400))
bag = [(0x7000 + i, int(code(n), 16), 1, n) for i, n in enumerate(('Pit', 'Delpi', 'Duke', 'Elsral'))]; IDS = {b[3]: b[0] for b in bag}
A = make(1, bag, ['Foie'], level=int(os.environ.get('LEVEL', 100))); C = make(2, [(0x7900, 0x01090000, 1, 'Saber')]); ALL = [A, C]
invite_all(A, [C]); [to_counter(P, M['counter']) for P in ALL]; q = packet(0xC, 1, 48); q[0x2C:0x30] = struct.pack('<I', QUEST); A.send(q)
if A.until('0C02')[0][0x2C]: fail('the mission could not start')
C.until('1015'); warp(A, QUEST, 0xFFFF, 0xFFFF, 0xFFFF); A.loaded(mission=True); C.until('0236'); C.loaded(mission=True, member=True); time.sleep(.5)
for P in ALL: P.id = P.lid(); P.drain(.3)
seen = []
def put_on(name):
    C.drain(.02); i = IDS[name]; item_action(A, slot(A, i), 1, i); p, _ = C.until('0105')
    while not (U(p, 0x38) == i and p[0x35] == 1): p, _ = C.until('0105')
    return bytes(p)
for n in IDS: seen.append(bytes.fromhex((MAGS[n] if TYPES else DETAIL[MAGS[n]['old']])['equip']) in put_on(n) or n)
ok('the second player sees each put on, with its model, shots and sound', all(x is True for x in seen), seen)
def pp(want, wait=3):
    end = time.time() + wait
    while time.time() < end:
        try: p = A.rd(max(.01, end - time.time()))
        except (socket.timeout, TimeoutError): return None
        if cmd(p) == '0105' and p[0x35] == 0xA and U(p, 0x38) == want: return U(p, 0x3C)
def drawn(): q = packet(1, 4, 56); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34:0x38] = struct.pack('<I', 2); A.send(q)      # the left hand's weapon out
def attack(kind, step): q = packet(1, 2, 92); q[0x34] = kind; q[0x38:0x3C] = struct.pack('<I', step); A.send(q)
foe = next(iter(FOE)); number = FOE[foe]; index = [a['Name'] for a in A.account()['Arts']]
for n in ('Pit', 'Delpi'):
    i = IDS[n]; put_on(n); full = int(MAGS[n]['tail'][2:4] + MAGS[n]['tail'][:2], 16); item_action(A, slot(A, i), 3, i, index.index('Foie'), 0); A.drain(.4); C.drain(.1); LEFT and drawn(); attack(2, 0x11); left = pp(i); d = next((d for d in (blow(A, number, A.id, i | (2 if LEFT else 0) << 29)[0] for _ in range(20)) if d), 0); told = [cmd(p) for p in C.drain(.5)]
    ok('%s casts Foie: %s of %d PP left, it does %d, the second player is told (%s)' % (n, left, full, d, ' '.join(sorted(set(told)))), left == full - 8 and d > 0 and '0102' in told, (left, full, d, told))
print('| %s | %s | shots | hit | mean of a hit | mean of a shot | a minute |' % ('AOTI\'s number' if TYPES else 'number of today', foe))
for n in ('Duke', 'Elsral'):
    put_on(n); hits = []
    for k in range(SHOTS): d, st, word, hp = blow(A, number, A.id, IDS[n]); hits.append(d); C.drain(.01) if k % 40 == 0 else None
    good = [d for d in hits if d]; print('| %s | %s | %d | %.0f%% | %.1f | %.1f | %.0f |' % (n, code(n), len(hits), 100 * len(good) / len(hits), sum(good) / max(1, len(good)), sum(hits) / len(hits), sum(hits) / len(hits) * 60 / (WAIT[n] / 30))); ok('%s\'s shots hurt' % n, bool(good) and hp > 0, hp)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
