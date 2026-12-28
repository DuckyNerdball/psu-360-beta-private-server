"""A mag that calls a SUV weapon (added 2026-12-27, server/Servers/LobbySuv.cs). run.sh with BOT=suvmagbot (it sets the creatures' health). usage: suvmagbot.py <account> <host> <rows file> on | off
Built for it: a test exe in which form 8 (partner 42) has the shield and Sturm Buster of form 17 (partner 48), as a mag reaches form 17 only by growing up a certain way (sheets/partner_armour.json: 48's items in 42's row for that build). her owner's game and the other player's are told, her hits fill a gauge of her own, her brain asks as the game does (0110 kind 1 under her id), everybody sees it, its hits count as hers;
an end asked for and a fall are answered under her id, and a gauge half full comes back with her. off: PSU_SHEETS with partner_armour 0: no gear, no gauge, refused."""
import os, sys
MODE = sys.argv[-1]; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; text_ = open(TOP_ + '/tools/psuteam/testtechnics/partnerartbot.py', encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(TOP_ + '/tools/psuteam/testtechnics/partnerartbot.py'), 1)
text_ = text_.replace(".get(os.environ.get('KIND'), (8, 42, '2000,500,500,500,45'))", ".get('none', (8, 42, '2000,500,500,500,45'))"); exec(compile(text_[:text_.index('KIT = [r for r')], 'partnerartbot', 'exec')); text_ = text_[text_.index('def swing(kind, step):'):]; exec(compile(text_[:text_.index('def damage(')], 'partnerartbot', 'exec'))
SUV = json.load(open(TOP_ + '/sheets/suv.json', encoding='utf-8')); KIT_ = next(r for r in json.load(open(TOP_ + '/sheets/partner_armour.json', encoding='utf-8'))['rows'] if r['npc'] == 48)['items']; GEAR = {'shield': KIT_[0], 'unit': KIT_[1]}; ROW = next(r for r in SUV['rows'] if r['code'] == GEAR['unit']); N2 = lambda p, a: struct.unpack_from('<H', p, a)[0]; HERS = NPC + 1
bag = next(p for p in CAME[0] if cmd(p) == '0A04'); codes = [bag[0xC0 + i * 0x24 + 8:][:4].hex() for i in range(bag[0x2C])]; ok('her bag holds her shield and unit: %s' % codes[-2:], (GEAR['shield'] in codes and GEAR['unit'] in codes) == ON, codes)
seven = lambda L, at: [p[at + 7] for p in L if cmd(p) == '0105' and p[0x35] == 1 and p[0x36] in (2, 8)]; got = [seven(CAME[0], 0x3C), seven(CAME[1], 0x40)]; ok('her owner\'s game is told the number %d with both, the other player\'s too' % ROW['number'], got == ([[ROW['number']] * 2] * 2 if ON else [[], []]), got)
CARD = next((W4(p, 0x2C) for p in CAME[1] if cmd(p) == '0105'), None)
def ask(kind=1): q = packet(1, 0x10, 0x3C); q[0x2C:0x34] = struct.pack('<II', HERS, HER); q[0x34] = kind; A.send(q); return take(A, .3)
said = lambda L, kind, who: [p for p in L if cmd(p) == '0111' and p[0x34] == kind and W4(p, 0x2C) == who]; out = lambda L, who: [p for p in L if cmd(p) == '0102' and p[0x34] == 0x13 and W4(p, 0x2C) == who]; gauge = lambda L: [N2(p, 0x3C) for p in L if cmd(p) == '0115' and W4(p, 0x2C) == HERS]
def strikes(n=20):
    r = []
    for k in range(n):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', HER, foes_[k % len(foes_)], 0xFFFFFFFF); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); q[0x64:0x74] = bytes([1, 1, 0, 0]) + struct.pack('<3f', X, Y, Z); A.send(q)
        r += [(W4(p, 0x34), W4(p, 0x68)) for p in take(A, .05) if cmd(p) == '0E07' and W4(p, 0x44) == HER and W4(p, 0x34)]
    return r
foes_ = [FOE['bil-de-vear'], FOE['fullyen-curtz'], FOE['delnadian']]
r = ask(); ok('her call with an empty gauge is refused under her id', len(said(r, 0, HERS)) == 1 and not out(r, HERS), [cmd(p) for p in r])
def hurt_her(n):
    """a creature's hits on her, as her owner's game reports them, fill it too"""
    seen = []
    for k in range(n):
        q = packet(0xE, 0, 136); q[0x2C:0x30] = struct.pack('<I', 1); q[0x44:0x50] = struct.pack('<III', foes_[k % 3], HER, 0); q[0x54:0x64] = bytes([1, 1, 0, 0]) + struct.pack('<3f', 0, 0, 30); q[0x64:0x74] = bytes([1, 1, 0, 0]) + struct.pack('<3f', X, Y, Z); A.send(q); seen += gauge(take(A, .02))
    return seen
if not ON:
    swing(2, 0x11); r = ask(); ok('no gauge, and refused', not gauge(r) and len(said(r, 0, HERS)) == 1); r = ask(6); ok('an end asked for is answered', len(said(r, 5, HERS)) == 1)
else:
    got = []
    for k in range(8):
        q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', HERS); q[0x34] = 2; q[0x38] = 0x11; q[0x3C:0x48] = struct.pack('<3f', X, Y, Z); A.send(q); got += gauge(take(A, .4))
    ok('her own hits fill it: %s' % got[:6], got and got == sorted(got), got); last = got[-1] if got else 0
    q = packet(8, 0xC, 648); q[0x30:0x32] = struct.pack('<H', NPC); A.send(q); r = take(A, 1.2); new = [struct.unpack_from('<I', p, 0x30)[0] for p in r if cmd(p) == '100F']; HER = new[0] if new else HER; ok('called anew, as in the next block: her gauge comes with her (%d)' % last, gauge(r)[-1:] == [last], gauge(r)); take(C, .8)
    g = hurt_her(12); ok('hits on her fill it too: %s' % g[:4], len(g) > 3 and g[0] > last, g); last = g[-1] if g else last; n = 0
    while last < 10000 and n < 60:      # each time called anew she is well again and keeps her gauge
        q = packet(8, 0xC, 648); q[0x30:0x32] = struct.pack('<H', NPC); A.send(q); r = take(A, .7); HER = next((struct.unpack_from('<I', p, 0x30)[0] for p in r if cmd(p) == '100F'), HER); g = hurt_her(32); last = g[-1] if g else last; n += 1; take(C, .02)
    ok('full after %d rounds of hits on her' % n, last == 10000, last); take(A, .3); take(C, .3)
    plain_ = [x for x, w in strikes(12) if not w & 0x400000]; take(A, .2); take(C, .2)      # what such hits do without a call
    r = ask(); c = take(C, .4); ok('her call: her owner sees it under her id, the other player under her card, the gauge is empty', len(out(r, HERS)) == 1 and gauge(r)[-1:] == [0] and len(out(c, CARD)) == 1, ([cmd(p) for p in r], [cmd(p) for p in c]))
    s = strikes(); d = [x for x, _ in s]; ok('it strikes as hers: %d hits of %d to %d, %s among them' % (len(d), min(d or [0]), max(d or [0]), ROW['status']), len(d) > 8 and any(w & int(ROW['bit'], 16) for _, w in s), s[:6])
    q = packet(1, 2, 92); q[0x2C:0x30] = struct.pack('<I', HERS); q[0x34] = 8; A.send(q); take(A, .2); e = [x for x, w in strikes(9) if not w & 0x400000]; ok('her next step ends it: %s, as before her call: %s' % (e, sorted(set(plain_))), e and max(e) <= max(plain_) * 1.05 < max(d), (e, plain_, d))
    r = ask(6); ok('an end asked for is answered under her id', len(said(r, 5, HERS)) == 1); g = hurt_her(30); r = ask(7); ok('she falls: her gauge is empty (it held %s)' % g[-1:], g and gauge(r)[-1:] == [0], gauge(r))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
