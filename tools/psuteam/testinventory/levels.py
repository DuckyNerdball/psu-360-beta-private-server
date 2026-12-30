# levels and stats of somebody in the game and away, and that looking holds nobody up (added 2026-12-29); part of inventorybot.py (levels)
A, B = Hears(0), Hears(1); SHEET = sheet('levels'); EXP = {r['level']: r['exp'] for r in SHEET if r['race'] == 0 and r['sex'] == 0}
START = [it(0x1001, SABER, 'Saber', Equipped=1, Grind=2), it(0x1002, GUN, 'Handgun', Equipped=1), it(0x1003, 0x01180000, 'Rod'), it(0x1004, SHIELD, 'Carline')]
for g in (A, B): account(g, START, [0x1001, 0x1003] + [NONE] * 4 + [0x1002] + [NONE] * 5, Level=50, Exp=EXP[50] + 10, ClassPoints=[1000, 300, 0], MagStats=[0] * 5)
stat = lambda r: {x['name']: x for x in r['stats']['stats']}
off = look(A); ok('away, the server off: level, EXP, type and what is missing', off['ok'] and (off['stats']['level'], off['stats']['exp'], off['stats']['missing'], off['stats']['type'], off['stats']['race'], off['stats']['sex']) == (50, EXP[50] + 10, EXP[51] - EXP[50] - 10, 'Hunter', 'Human', 'male'), off.get('stats')); ok('nothing odd in the numbers', not off['oddNumbers'], off['oddNumbers'])
ok('the types with their points', [(t['name'], t['points']) for t in off['stats']['types'] if t['points']] == [('Hunter', 1000), ('Ranger', 300)] and [t['name'] for t in off['stats']['types'] if t['now']] == ['Hunter'], off['stats']['types'])
start(); A.sign_in(); A.go('/colony'); on = look(A); p = [p for _, c, p in A.said if c == '0201'][-1]; H = 0x2C + 0x180
ok('in the game: the same numbers', stat(on) == stat(off), stat(on), stat(off)); hp, shown = stat(on)['HP']['total'], U(p, H + 0x24); ok('the HP the game itself was given: %d' % shown, hp == shown, hp)
A.act(3, 1, 0x1004); time.sleep(.5); r = look(A); d = {k: v['line'] for k, v in stat(r).items() if v['line']}; ok('the line shield put on: DFP, EVP and MST rise at once by its own (%s)' % d, d.get('DFP', 0) > 0 and d.get('EVP', 0) > 0 and r['stats']['line'] == 'Carline', d)
A.act(2, 1, 0x1003); time.sleep(.5); r = look(A); ok('a rod in the hand: its power is TP, not ATP', stat(r)['TP']['weapon'] > 0 and stat(r)['ATP']['weapon'] == 0 and r['stats']['weapon'] == 'Rod', stat(r)); A.act(0, 1, 0x1001); time.sleep(.3)
ok('the hits of both hands', [x['weapon'] for x in look(A)['stats']['hits']][:1] == ['Saber +2'])
# looking all the time while the player acts: how long an answer of the server takes them
def answers(n):
    l = []
    for k in range(n): t = time.time(); A.act(3, 1 + k % 2, 0x1004); end = t + 5; [time.sleep(.002) for _ in iter(lambda: not A.since(t, '0105') and time.time() < end, False)]; l.append(time.time() - t)
    return sorted(l)
quiet = answers(80); stopit = threading.Event(); looks = []
def watch():
    while not stopit.is_set(): t = time.time(); look(A); looks.append(time.time() - t)
ts = [threading.Thread(target=watch, daemon=True) for _ in range(3)]; [t.start() for t in ts]; loud = answers(80); stopit.set(); [t.join() for t in ts]
print('     an answer to the player: %.0f ms, at most %.0f; while three windows look without a pause (%d looks, %.0f ms each): %.0f ms, at most %.0f' % (quiet[40] * 1000, quiet[-1] * 1000, len(looks), sum(looks) / len(looks) * 1000, loud[40] * 1000, loud[-1] * 1000)); ok('looking holds nobody up', loud[40] < quiet[40] + .1 and loud[-1] < .6, loud[-3:])
was = saved(A); [look(A) for _ in range(5)]; ask(what='odd'); ok('and changes nothing', not only(was, saved(A), 'pp')); A.sign_off(); time.sleep(4.5); stop()
account(B, START, None, Level=120, Exp=EXP[50], Meseta=2000000000, ClassPoints=[70000] + [0] * 17 + [5], MagStats=[9900, 9900, 0, 0, 0], Arts=[{'Code': ART['Rising Strike'], 'Name': 'Rising Strike', 'Level': 77, 'Exp': 0}])
if MONGO: mm = mission_drops.Mongo('127.0.0.1', 49709); mm.cmd(DB, {'delete': 'PSU', 'deletes': [{'q': {'_id': B.xuid}, 'limit': 1}]}); mm.cmd(DB + '-Mags', {'delete': B.name, 'deletes': [{'q': {}, 'limit': 0}]})
o = look(B)['oddNumbers']; print('\n'.join('     %s: %s' % (x['name'], x['odd']) for x in o)); ok('hacked numbers are marked: level, points, a type there is not, Meseta, the MAG, an art', len(o) == 6, o); r = ask(what='odd'); ok('and in the list of all players, only his', r['ok'] and {x['character'] for x in r['rows']} == {B.name} and len([x for x in r['rows'] if x['where'] == 'numbers']) == 6, r['text'])
