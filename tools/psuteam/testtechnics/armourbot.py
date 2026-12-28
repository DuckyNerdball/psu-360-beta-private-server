"""A mag's shield and unit (added 2026-12-27, server/Data/PartnerArmour.cs). run.sh with BOT=armourbot. usage: armourbot.py <account> <host> <rows file> on | off
Form 16 has AOTI's Orpaline and Tero / HP Restore: in her bag, told to both games; what her brain asks at the start (0105, action 1, under her id) is answered as a player's is; a creature's hits take less from her with the shield on than without, and none of the
story partners' numbers change; the unit heals her. off (PSU_SHEETS with partner_armour 0): nothing of it."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; text_ = open(TOP_ + '/tools/psuteam/testtechnics/partnerartbot.py', encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(TOP_ + '/tools/psuteam/testtechnics/partnerartbot.py'), 1)
text_ = text_.replace(".get(os.environ.get('KIND'), (8, 42, '2000,500,500,500,45'))", ".get('none', (16, 47, '5500,1000,500,500,75'))"); exec(compile(text_[:text_.index('KIT = [r for r')], 'partnerartbot', 'exec'))
KIT_ = next(r for r in sheet('partner_armour') if r['npc'] == NPC)['items']; SHIELD, UNIT = KIT_; HERS = NPC + 1; foes_ = [FOE['bil-de-vear'], FOE['fullyen-curtz'], FOE['delnadian']]
bag = next(p for p in CAME[0] if cmd(p) == '0A04'); rows_ = {bag[0xC0 + i * 0x24 + 8:][:4].hex(): (i, W4(bag, 0xC0 + i * 0x24 + 4)) for i in range(bag[0x2C])}; ok('her bag has both: %s' % [c for c in rows_ if c[:2] in ('02', '08')], all(c in rows_ for c in KIT_) == ON)
told = lambda L: [(p[0x36], p[0x37], len(p)) for p in L if cmd(p) == '0105' and p[0x35] == 1 and p[0x36] in (2, 8)]; got = [told(x) for x in CAME]; ok('both games are told of both: %s' % got, [[g[:2] for g in x] for x in got] == ([[(2, 0), (8, 0)]] * 2 if ON else [[], []]), got); CARD = next((W4(p, 0x2C) for p in CAME[1] if cmd(p) == '0105'), None)
def ask(code, action):
    place, id_ = rows_.get(code, (4, 0x7777)); take(C, .02); q = packet(1, 5, 0x4C); q[0x2C:0x30] = struct.pack('<I', HERS); q[0x34], q[0x35], q[0x37] = place, action, 1; q[0x38:0x3C] = struct.pack('<I', id_); A.send(q)
    return [[(W4(p, 0x2C), p[0x34], p[0x35], p[0x36], p[0x37], len(p)) for p in take(P, .3) if cmd(p) == '0105'] for P in (A, C)]
def hurt(n):
    """what a creature's hits take from her: (damage of each that harmed, how many missed)"""
    out = []
    for k in range(n):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', foes_[0], HER, 0); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); q[0x64:0x74] = bytes([1, 1, 0, 0]) + struct.pack('<3f', X, Y, Z); A.send(q)
        out += [W4(p, 0x34) for p in take(A, .06) if cmd(p) == '0E07' and W4(p, 0x48) == HER and W4(p, 0x44) == foes_[0]]
    return out
def anew():
    global HER
    q = packet(8, 0xC, 648); q[0x30:0x32] = struct.pack('<H', NPC); A.send(q); r = take(A, 1); HER = next((struct.unpack_from('<I', p, 0x30)[0] for p in r if cmd(p) == '100F'), HER); b = next((p for p in r if cmd(p) == '0A04'), None); take(C, .5)
    if b is not None: rows_.clear(); rows_.update({b[0xC0 + i * 0x24 + 8:][:4].hex(): (i, W4(b, 0xC0 + i * 0x24 + 4)) for i in range(b[0x2C])})
def average(n=30):
    L = []
    while len([x for x in L if x]) < n and len(L) < 400: anew(); on_(); L += hurt(5)
    return sorted(x for x in L if x), len(L)
if not ON:
    r = ask(SHIELD, 1); ok('her brain has nothing to ask for, and an ask for nothing is left alone', r == [[], []], r); anew(); d = hurt(3); time.sleep(1); ok('she is hurt as before: %s' % d, any(d))
else:
    r = ask(SHIELD, 1); ok('her brain asks for the shield: answered under her id, the other player hears it under her card', [[x[0], x[2], x[3], x[4]] for x in r[0]] == [[HERS, 1, 2, 0]] and [[x[0], x[2], x[4]] for x in r[1]] == [[CARD, 1, 0]] and r[0][0][5] < 0x4D <= r[1][0][5], r)
    r = ask(UNIT, 1); ok('and for the unit', [[x[0], x[2], x[3], x[4]] for x in r[0]] == [[HERS, 1, 8, 0]] and len(r[1]) == 1, r)
    on_ = lambda: None; w, nw = average(); on_ = lambda: ask(SHIELD, 2); o, no = average(); mid = lambda v: v[len(v) // 2]
    ok('a creature\'s hit takes %d from her with the shield (%d of %d harm), %d without (%d of %d)' % (mid(w), len(w), nw, mid(o), len(o), no), mid(w) < mid(o), (w, o))
    anew(); take(A, .2); lost = sum(hurt(4)); r = take(A, 25); h = [(W4(p, 0x34), W4(p, 0x6C)) for p in r if cmd(p) == '0E07' and W4(p, 0x48) == HER and W4(p, 0x44) == 0xFFFFFFFF]; ok('hurt by %d, her unit heals her: %s' % (lost, h[:4]), lost and h and h[0][0] > 0, [cmd(p) for p in r][:20])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
