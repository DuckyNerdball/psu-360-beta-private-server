"""A learned art back into its disc (added 2026-12-27, server/Servers/LobbyArtDiscs.cs), with what the game sends (0105 action 12h, the place and the code): in a mission refused; in the city the art is gone, the disc in the bag
keeps its level, also through a login, an exchange with another player's bag (dropped and picked up) and learning it again; a linked art stays, a place that is not there or another's code does nothing, a link with the old
places before the new list is out does nothing. MODE disc of testaoti/run.sh."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testaoti/rodbot.py'; text_ = open(HERE_, encoding='utf-8').read(); __file__ = HERE_
ART_ = ['Rising Strike', 'Grand Crusher', 'Foie', 'Burning Shot', 'Gravity Strike']; text_ = text_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", 'NAMES = ' + repr(ART_)).replace("[(ROD, 0x01180000, 1, 'Rod'), (WAND, 0x01190100, 1, 'Staff')]", "[(ROD, 0x01180000, 1, 'Rod'), (0x7002, 0x01090000, 1, 'Saber')]")
at_ = text_.index('invite_all(A, [C])'); src_ = text_[:at_]
exec(compile(src_, 'rodbot', 'exec')); arts = lambda P: [(a['Name'], a['Level']) for a in P.account()['Arts']]; names = lambda P: [n for n, _ in arts(P)]; bagged = lambda P, n: [x for x in P.account()['Items'] if x['Name'] == n]
def level(P, name, lv):
    P.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', P.xuid + '.json'); s = open(path, encoding='utf-8-sig').read(); s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 100), s); s, n = re.subn(r'("Name":"%s","Level":)\d+' % name, lambda m: m[1] + str(lv), s); assert n, 'the art is not in the save'
    open(path, 'w', encoding='utf-8').write(s); time.sleep(.5); login(P, False); P.say('/colony'); P.until('021B'); P.arrive(); P.drain(.5)
def back(P, place, code): q = packet(1, 5, 0x3C); q[0x2C:0x30] = struct.pack('<I', P.gid); q[0x35], q[0x36] = 0x12, place; q[0x38:0x3C] = struct.pack('>I', code); P.send(q)
def fresh_(P):
    """the same spot again: the whole bag that comes with it"""
    keep = []; until_ = P.until
    def until(*a, **k): r = until_(*a, **k); keep.extend(bytes(x) for x in [r[0], *r[1]]); return r
    P.until = until; P.arrive(); P.until = until_; keep += [bytes(x) for x in P.drain(1.5)]; return next(x for x in reversed(keep) if cmd(x) == '0A0A')
CODE_ = {r['name']: int(r['code'], 16) for r in sheet('photon_arts')}; DISK_ = {r['name']: int(r['disk'], 16) for r in sheet('photon_arts')}
level(A, 'Grand Crusher', 17); ok('Grand Crusher known at level 17', ('Grand Crusher', 17) in arts(A), arts(A)); n0 = names(A)
back(A, 200, CODE_['Foie']); back(A, n0.index('Foie'), CODE_['Rising Strike']); A.drain(1); time.sleep(3.5); ok('a place that is not there, and another art\'s code: nothing happens', names(A) == n0, names(A))
item_action(A, slot(A, 0x7002), 3, 0x7002, n0.index('Rising Strike'), 0); A.drain(.5); back(A, n0.index('Rising Strike'), CODE_['Rising Strike']); A.drain(1); time.sleep(3.5); ok('a linked art stays', names(A) == n0 and not bagged(A, 'Rising Strike'), names(A))
i = n0.index('Grand Crusher'); back(A, i, CODE_['Grand Crusher']); time.sleep(.1); item_action(A, slot(A, 0x7002), 3, 0x7002, n0.index('Gravity Strike'), 0); A.until('021B'); p = fresh_(A); n1 = [x for x in n0 if x != 'Grand Crusher']; time.sleep(3.5)
bag_arts = [p[0x2C + 0x24 + 8 * k + 4:][:4].hex() for k in range(p[0x2D])]; ok('Grand Crusher is gone, in the save and in the new list the game gets', names(A) == n1 and bag_arts == ['%08x' % CODE_[x] for x in n1], (names(A), bag_arts))
d = bagged(A, 'Grand Crusher'); ok('its disc is in the bag, with level 17', len(d) == 1 and d[0]['Code'] == DISK_['Grand Crusher'] and d[0].get('ArtLevel') == 17, d); ok('the link sent with the old places did nothing', next(x for x in A.account()['Items'] if x['Id'] == 0x7002)['Technics'][0] == CODE_['Rising Strike'])
A.g.close(); time.sleep(4); login(A, False); A.say('/colony'); A.until('021B'); A.arrive(); A.drain(.5); d = bagged(A, 'Grand Crusher'); ok('after a login too', len(d) == 1 and d[0].get('ArtLevel') == 17, d)
item_action(A, slot(A, d[0]['Id']), 7, d[0]['Id'], 0x24, 0); p, ps = A.until('0105'); q = [x for x in ps + A.drain(1.5) if cmd(x) == '0A0B']; time.sleep(3.6); ok('learned again: at level 17, the disc is used up', ('Grand Crusher', 17) in arts(A) and not bagged(A, 'Grand Crusher'), arts(A)); ok('   and the game hears the row of that level', bool(q), len(q))
now = names(A); level_ = dict(arts(A)); back(A, now.index('Grand Crusher'), CODE_['Grand Crusher']); A.until('021B'); fresh_(A); time.sleep(3.6); d = bagged(A, 'Grand Crusher'); ok('and back once more', len(d) == 1 and d[0].get('ArtLevel') == 17, d)
# two requests at once: the second names the place the next art has now
now = names(A); k = now.index('Burning Shot'); q = packet(1, 5, 0x3C); q[0x35], q[0x36] = 0x12, k; q[0x38:0x3C] = struct.pack('>I', CODE_['Burning Shot']); A.g.sendall(bytes(q) * 3); A.until('021B'); fresh_(A); time.sleep(3.6)
ok('three requests in one go: one disc, one art less', names(A) == [x for x in now if x != 'Burning Shot'] and len(bagged(A, 'Burning Shot')) == 1, (names(A), len(bagged(A, 'Burning Shot'))))
# gone in the middle of it: the request and the cable pulled
now = names(A); k = now.index('Gravity Strike'); q[0x36] = k; q[0x38:0x3C] = struct.pack('>I', CODE_['Gravity Strike']); A.g.sendall(bytes(q) * 2); A.g.close(); time.sleep(5); login(A, False); A.say('/colony'); A.until('021B'); A.arrive(); A.drain(.5)
both = ('Gravity Strike' in names(A)) + len(bagged(A, 'Gravity Strike')); ok('cut off right after asking: the art or its disc, never both and never none', both == 1, (names(A), len(bagged(A, 'Gravity Strike'))))
# a class that may not use that level: a Hunter's bullets end at 10
i = bagged(A, 'Burning Shot')[0]['Id']; level(A, 'Foie', 23); cap = [r for r in sheet('art_caps') if r.get('job') == 0][0]['technic_cap']; k = names(A).index('Foie'); back(A, k, CODE_['Foie']); A.until('021B'); fresh_(A); time.sleep(3.6); d = bagged(A, 'Foie'); ok('Foie of level 23 is a disc of level 23', len(d) == 1 and d[0].get('ArtLevel') == 23, d)
item_action(A, slot(A, d[0]['Id']), 7, d[0]['Id'], 0x24, 0); A.until('0105'); A.drain(1); time.sleep(3.6); A.g.close(); time.sleep(4); bag2, _ = login(A, False), None; time.sleep(.5); ok('a Hunter learns it: level 23 is his, he uses what his class may', ('Foie', 23) in arts(A), (arts(A), cap)); A.say('/colony'); A.until('021B'); A.arrive(); A.drain(.5)
C.drain(.2); exec(compile(text_[at_:text_.index('def button(')], 'rodbot', 'exec')); n2 = names(A); back(A, n2.index('Foie'), CODE_['Foie']); A.drain(1); time.sleep(3.5); ok('in a mission it is refused', names(A) == n2, names(A))
# on the ground: the level lies there with it, and only one of two hands gets it
d = bagged(A, 'Grand Crusher')[0]; q = packet(1, 5, 0x4C); q[0x2C:0x30] = struct.pack('<I', A.gid); q[0x34], q[0x35], q[0x37] = slot(A, d['Id']), 5, 4; q[0x38:0x4C] = struct.pack('<IIfff', d['Id'], 1, 0, 0, 0); C.drain(.1); A.send(q); p, _ = C.until('0A02'); A.drain(.4); time.sleep(3.6); ok('dropped: out of the bag, the other player sees it', not bagged(A, 'Grand Crusher') and p[0x78:0x7C].hex() == '%08x' % DISK_['Grand Crusher'], p[0x78:0x7C].hex())
t = packet(1, 6, 92); t[0x35] = 6; t[0x3C:0x5C] = p[0x74:0x94]; import threading; both = [threading.Thread(target=P.g.sendall, args=(bytes(t) * 4,)) for P in ALL]; [x.start() for x in both]; [x.join() for x in both]; A.drain(1); C.drain(1); time.sleep(3.6); h = bagged(A, 'Grand Crusher') + bagged(C, 'Grand Crusher'); ok('both reach for it at once, four times each: one has it, with level 17', len(h) == 1 and h[0].get('ArtLevel') == 17, h)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
