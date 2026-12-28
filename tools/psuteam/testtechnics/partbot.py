"""Creatures that are harder or softer in one place, and a hit in the name of someone who is gone (added 2026-12-27; sheets/enemy_part_defence.json). run.sh with BOT=partbot (it asks for the creatures and gives them health). usage: partbot.py <account> <host> <rows file> on | off
The same blow of the same sword on part 0 and part 1 of Galvapas, Orgdus and Lutus Jigga: the difference is their DFP times the sheet's factor. From behind nothing misses. Another player's blow counts while they are here and not after they left. off (PSU_SHEETS with part_defence and sure_from_behind 0): no difference."""
import os, sys
MODE_ = sys.argv[-1]; ON = MODE_ == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; U_ = TOP_ + '/tools/psuteam/testunits/unitsbot.py'; s_ = open(U_, encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(U_), 1)
exec(compile(s_[:s_.index('def struck(P')], 'unitsbot', 'exec')); ROWS_ = {(r['name'], r['part']): r['dfp'] for r in json.load(open(TOP_ + '/sheets/enemy_part_defence.json', encoding='utf-8'))['rows']}; RULE_ = {r['id']: r['value'] for r in json.load(open(TOP_ + '/sheets/damage_rules.json', encoding='utf-8'))['rows']}
A, C = start(1), start(2); L = [A, C]; mission(L)
def hit(P, who, foe, weapon, part, front=True):
    """one blow as the game reports it, with the part it struck: (damage, status)"""
    P.drain(.002); q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x54] = struct.pack('<IIII', who, foe, weapon, part); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30 if front else -30); q[0x64:0x74] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 0); P.send(q)
    for p in P.drain(.05):
        if cmd(p) == '0E07' and U(p, 0x48) == foe and U(p, 0x44) == who: return U(p, 0x34), U(p, 0x64)
    return 0, 0
for P in L: wear(P, 'saber')
def plain(foe, part, n=90):
    v = [d for d, st in (hit(A, A.id, FOE[foe], A.ids['saber'], part) for _ in range(n)) if d and not st & 0x400000]; return sum(v) / len(v) if v else 0, len(v)
for foe, name in (('galvapas', ('Galvapas', 'Zamvapas')), ('orgdus', ('Orgdus',)), ('lutus-jigga', ('LutusJigga',))):
    (one, n0), (two, n1) = plain(foe, 0), plain(foe, 1); factor = [ROWS_[(x, 0)] for x in name]; ok('%s: part 0 %.0f (%d blows did harm), part 1 %.0f (%d); its DFP there times %s' % (foe, one, n0, two, n1, factor), n1 > 9 and (n0 > 9 or ON and factor[0] > 1) and ((one < two * .98) == (factor[0] > 1) and abs(one - two) > 1 if ON else abs(one - two) < two * .03), (n0, n1))
front, back = ([hit(A, A.id, FOE['orgdus'], A.ids['saber'], 1, side) for _ in range(120)] for side in (True, False)); miss = lambda v: sum(1 for d, st in v if not d); ok('of 120 blows %d miss from the front, %d from behind' % (miss(front), miss(back)), miss(front) > 3 and (miss(back) == 0) == ON, (miss(front), miss(back)))
r = [hit(A, C.id, FOE['orgdus'], C.ids['saber'], 1)[0] for _ in range(20)]; ok('a blow in C\'s name counts while C is here: %s' % r[:5], any(r)); C.g.close(); time.sleep(2); A.drain(.3); r = [hit(A, C.id, FOE['orgdus'], C.ids['saber'], 1)[0] for _ in range(20)]; ok('and not once C is gone: %s' % r[:5], not any(r), r)
r = [hit(A, A.id, FOE['orgdus'], A.ids['saber'], 1)[0] for _ in range(20)]; ok('A\'s own still do', any(r), r)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
