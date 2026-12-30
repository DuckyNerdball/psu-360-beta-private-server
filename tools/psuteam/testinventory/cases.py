# the cases of inventorybot.py, one after the other (added 2026-12-29)
A, B, C, E_ = [Hears(n) for n in range(4)]
START = [it(0x1001, SABER, 'Saber', Equipped=1, Grind=2), it(0x1002, GUN, 'Handgun', Equipped=1), it(0x1003, SWORD, 'Sword', PpUsed=7), it(0x1004, SHIELD, 'Carline', Equipped=1), it(0x1005, MATE, 'Monomate', Count=10), it(0x1006, PHOTON, 'Photon', Count=40)]
PAL = [0x1001, 0x1001, 0x1003, NONE, NONE, NONE, 0x1002, NONE, NONE, NONE, NONE, NONE, MATE, 0, 0, 0, 0, 0]
STORED = [it(0, SABER, 'Saber', Grind=1), it(0, PHOTON, 'Photon', Count=20), it(0, SWORD, 'Sword', Element=1, ElementPercent=20)]
BAG_ONLY = (r'\.Items new', r'\.items new', r'\.NextItem', r'\.nextItem')
def fresh(): [account(g, START, PAL, MagStored=STORED) for g in (A, B, C)]; account(E_, [START[0], START[4]], None)
def n_of(g, code): return sum(x['Count'] for x in things(g) if x['Code'] == code)
def settled(g): r = saved(g); return r
fresh()
# ---- the server off
print('-- the server off')
r = look(A); ok('look: the bag, the storage, the palette and the MAG', r['ok'] and [x['name'] for x in r['rows'] if x['where'] == 'bag'] == [x['Name'] for x in START] and [x['name'] for x in r['rows'] if x['where'] == 'storage'] == ['Saber', 'Photon', 'Sword'] and r['palette'][0] == ['Saber +2 and Handgun', 'Monomate'] and r['mag']['level'] == 1, r)
ok('nothing of it looks odd', not [x for x in r['rows'] if x['odd']], [(x['name'], x['odd']) for x in r['rows'] if x['odd']])
start(); A.sign_in(); A.go('/room'); A.sign_off(); [(g.sign_in(), g.sign_off()) for g in (B, C)]; time.sleep(5); stop()      # everybody was here once: the saves are as the server writes them
def away(name):
    """Everything that is done to somebody who isn't in the game."""
    was = saved(A); r = give(A, SWORD, grind=3, element=1, percent=30, go=False); ok(name + 'asking first changes nothing', r['ok'] and 'Give 1 Sword +3 (Fire 30%)' in r['text'] and not only(was, saved(A)), r, only(was, saved(A)))
    r = give(A, SWORD, grind=3, element=1, percent=30); now = saved(A); d = only(was, now, *BAG_ONLY); new = [x for x in things(A) if x['Grind'] == 3]
    ok(name + 'a sword +3 fire 30% given: the account differs by it alone', r['ok'] and not d and len(new) == 1 and (new[0]['Element'], new[0]['ElementPercent'], new[0]['Equipped'], new[0]['OffPalette']) == (1, 30, 0, 1), r['text'], d)
    if MONGO: ok(name + 'and MongoDB has the same', [(x['code'], x['grind'], x['element'], x['elementPercent']) for x in now['mongo']['characters'][0]['items']][-1] == (SWORD, 3, 1, 30))
    r = look(A); row = [x for x in r['rows'] if x['where'] == 'bag' and x['grind'] == 3][0]; ok(name + 'the window shows it, not odd, with a note', (row['element'], row['percent'], row['odd'], row['palette'], row['use']) == ('Fire', 30, '', '', '') and 'given' in row['note'], row)
    last = changes(A)[0]; r = undo(last['no']); d = only(was, saved(A), r'\.NextItem', r'\.nextItem'); ok(name + 'taken back: as before', r['ok'] and not d, r['text'], d)
    r = undo(last['no']); ok(name + 'only once', not r['ok'], r)
    r = give(A, MATE, 5); d = only(was, saved(A), r'[Ii]tems\[\d\]\.[Cc]ount', r'[Nn]extItem'); ok(name + '5 Monomates go onto the 10', r['ok'] and not d and n_of(A, MATE) == 15, r['text'], d); undo(changes(A)[0]['no'])
    before = saved(A); r = delete(A, pick(rows(A, 'bag', PHOTON)[0], 15)); d = only(before, saved(A), r'[Ii]tems\[\d\]\.[Cc]ount'); ok(name + '15 of 40 Photons deleted', r['ok'] and not d and n_of(A, PHOTON) == 25, r['text'], d)
    r = undo(changes(A)[0]['no']); d = only(before, saved(A)); ok(name + 'and put back', r['ok'] and not d, r['text'], d)
    before = saved(A); r = delete(A, pick(rows(A, 'bag', SABER)[0])); now = saved(A); p = palette(A)
    ok(name + 'the worn saber on two palette places deleted: off both, the handgun stays', r['ok'] and p[:2] == [NONE, NONE] and p[2] == 0x1003 and p[6] == 0x1002 and [x['Equipped'] for x in things(A) if x['Id'] == 0x1002] == [1] and not [x for x in things(A) if x['Id'] == 0x1001], r['text'], p)
    d = only(before, now, r'Items gone', r'items gone', r'\.[Pp]alette'); ok(name + 'nothing else differs', not d, d)
    r = undo(changes(A)[0]['no']); p = palette(A); x = [x for x in things(A) if x['Id'] == 0x1001]; ok(name + 'put back: its old number and places, not in the hand', r['ok'] and len(x) == 1 and x[0]['Equipped'] == 0 and x[0]['Grind'] == 2 and p[:17] == PAL[:17], r['text'], x, p)
    before = saved(A); r = delete(A, pick(rows(A, 'storage', PHOTON)[0], 5), pick(rows(A, 'storage', SWORD)[0])); left = rows(A, 'storage'); ok(name + 'out of the storage: 5 Photons and the fire sword', r['ok'] and [(x['name'], x['count']) for x in left] == [('Saber', 1), ('Photon', 15)], r['text'], left)
    ch = [x for x in changes(A) if not x['undone']][:2]; rs = [undo(x['no']) for x in ch]; left = rows(A, 'storage'); ok(name + 'both put back into the storage', all(r['ok'] for r in rs) and sorted((x['name'], x['count'], x['percent']) for x in left) == [('Photon', 20, 0), ('Saber', 1, 0), ('Sword', 1, 20)], rs, left)
    d = only(before, saved(A), r'MagStored', r'storage'); ok(name + 'the rest as it was', not d, d)
away('away: ')
for what, r in (('100 Photons at once', give(A, PHOTON, 100)), ('2 swords at once', give(A, SWORD, 2)), ('a sword +11', give(A, SWORD, grind=11)), ('fire 90% on a sword', give(A, SWORD, element=1, percent=90)), ('fire 60% on a handgun', give(A, GUN, element=1, percent=60)), ('fire on a rod', give(A, 0x01180000, element=1, percent=20)), ('fire on a launcher', give(A, next(int(x['item'], 16) for x in sheet('item_catalog') if x['folder'] == 'Weapons - Grenade Launchers'), element=1, percent=20)), ('element 7', give(A, SWORD, element=7, percent=20)), ('an unknown number', give(A, 0x01FF0000)), ('Meseta', give(A, 0x12000000)), ('the goggles', give(A, int(re.search(r'FixedItem = 0x([0-9a-fA-F]+)', open(TOOLS + '/../server/Generated/Systems.g.cs').read())[1], 16))), ('a ground Monomate', give(A, MATE, grind=1)), ('100% on a shield is allowed', give(A, SHIELD, element=6, percent=100, go=False)), ('50% on a handgun is allowed', give(A, GUN, element=6, percent=50, go=False))):
    ok(what + (' refused' if 'allowed' not in what else ''), r['ok'] == ('allowed' in what), r)
# ---- given before they ever played (no palette yet)
r = give(E_, RAPIER); ok('a weapon for a character with no palette yet', r['ok'], r['text'])
# ---- the server on, the player away
print('-- the server on, the player away'); start(); away('server on, away: ')
E_.sign_in(); time.sleep(5); p = palette(E_); x = [x for x in things(E_) if x['Code'] == RAPIER][0]; ok('their first palette takes their own saber, not the gift', x['Equipped'] == 0 and x['Id'] not in p and x['Id'] not in E_.worn and 0x1001 in p, x, p); E_.sign_off()
# ---- in the game
print('-- in the game')
A.sign_in(); B.sign_in(); A.go('/colony'); B.go('/colony'); time.sleep(1)
def same_bag(g):
    """The game's own bag against the server's."""
    s = {x['Id']: x['Count'] for x in things(g)}; return {i: v[2] for i, v in g.bag.items()} == s, 'game %s server %s' % ({'%X' % i: v[2] for i, v in g.bag.items()}, {'%X' % k: v for k, v in s.items()})
def online(name, g):
    was = saved(g); had = dict(g.rows), set(g.worn); t = time.time(); r = give(g, RAPIER, grind=5, element=3, percent=40); time.sleep(.5); m = g.since(t, '0106'); now = saved(g)
    ok(name + 'given: their game hears it at once, on no palette place', r['ok'] and len(m) == 1 and m[0][1][0x35] == 0xB and m[0][1][0x37] == 0 and m[0][1][0x34] != 0, r['text'], [p.hex() for c, p in m])
    if not r['ok']: return
    p = m[0][1]; i = U(p, 0x3C); ok(name + 'with its grind, element and percent (0106 +0x3C the item)', p[0x48 + 6] >> 4 == 5 and p[0x48 + 8] == 3 and p[0x48 + 9] == 40 and p[0x40:0x44].hex() == '%08x' % RAPIER, p[0x3C:0x5C].hex())
    d = only(was, now, *BAG_ONLY, r'\.PpUsed', r'ppUsed', r'ppNow'); ok(name + 'the account differs by it alone', not d and same_bag(g)[0], d, same_bag(g)[1])
    ok(name + 'not in the hand, nothing else put away', i not in g.worn and g.worn == had[1] and g.rows[i] == 0)
    s = [x['Id'] for x in things(g)].index(i); g.act(s, 1, i); time.sleep(.5); ok(name + 'the player puts it on: it works', i in g.worn); first = next(k for k, x in enumerate(things(g)) if x['Code'] == SABER); g.act(first, 1, things(g)[first]['Id']); time.sleep(.5)
    r = undo(changes(g)[0]['no']); return i
def gone(name, g, code, n=None, **k):
    row = rows(g, 'bag', code)[0]; i = row['key']; worn, places = i in g.worn, g.rows.get(i, 0); t = time.time(); r = delete(g, pick(row, n), **k); time.sleep(.6); m = [(c, p[0x35] if c == '0105' else p[0x34], U(p, 0x38)) for c, p in g.since(t, '0105', '010A') if U(p, 0x38) == i]
    want = ([('0105', 2, i)] if worn else []) + ([('0105', 4, i)] if places or row['palette'] else []) + [('010A', 3, i)]; ok(name + ': %s' % ' then '.join('put away' if x[1] == 2 else 'off the palette' if x[1] == 4 else 'gone' for x in want), r['ok'] and m == want, r['text'], m, want); return i, r
online('in the colony: ', A)
was = saved(A); t = time.time(); i, r = gone('the worn saber', A, SABER); ok('two of B\'s kind see it go too', any(c == '0105' and p[0x35] == 2 and U(p, 0x38) == i for c, p in B.since(t, '0105'))); now = saved(A); d = only(was, now, r'Items gone', r'items gone', r'[Pp]alette', r'PpUsed', r'pp'); ok('only it is gone, the palette places are empty', not d and palette(A)[:3] == [NONE, NONE, 0x1003] and same_bag(A)[0], d, palette(A), same_bag(A)[1])
post(None, path='psu/bag-check', raw=' '.join('%x' % i for i in A.bag).encode()); time.sleep(5); t = time.time(); post(None, path='psu/bag-check', raw=' '.join('%x' % i for i in A.bag).encode()); time.sleep(1); ok('the launcher\'s bag check does not bring it back', not A.since(t, '0106'))
r = undo(changes(A)[0]['no']); time.sleep(.5); m = [p for c, p in A.since(t, '0106')]; ok('put back: into the bag with its number, on rows 1 and 2, not in the hand', r['ok'] and len(m) == 1 and U(m[0], 0x3C) == 0x1001 and m[0][0x37] == 3 and 0x1001 not in A.worn, r['text'], [x.hex() for x in m]); time.sleep(4); ok('the saved palette has it again', palette(A)[:17] == PAL[:17], palette(A))
A.act(0, 1, 0x1001); time.sleep(.3)
i, r = gone('a sword on the palette, not in the hand', A, SWORD); B_ = give(A, SWORD)
A.sign_off(); A.sign_in(); A.go('/colony'); time.sleep(4); p = palette(A); sw = [x for x in things(A) if x['Code'] == SWORD][0]; ok('signed in again: the new sword lies in the bag, row 3 is still empty, the saber is in the hand', p[2] == NONE and sw['Id'] not in p and sw['Equipped'] == 0 and A.rows.get(sw['Id']) == 0 and sw['Id'] not in A.worn, p, sw)
ch = [x for x in changes(A) if x['kind'] == 'deleted' and not x['undone']][0]; A.send(packet(1, 9, 124, (0x34, '12I', 0x1001, 0x1001, sw['Id'], NONE, NONE, NONE, 0x1002, NONE, NONE, NONE, NONE, NONE), (0x64, '4s', struct.pack('>I', MATE)))); time.sleep(.5); r = undo(ch['no']); time.sleep(4); p = palette(A); ok('its old place is taken meanwhile: put back into the bag only', r['ok'] and p[2] == sw['Id'] and [x['OffPalette'] for x in things(A) if x['Id'] == 0x1003] == [1], r['text'], p)
i, r = gone('12 of the Photons', A, PHOTON, 12); ok('28 are left', [x['Count'] for x in things(A) if x['Code'] == PHOTON] == [28] and same_bag(A)[0], same_bag(A)[1]); undo(changes(A)[0]['no'])
i, r = gone('all Monomates, on the item palette', A, MATE); time.sleep(4); ok('their palette place is empty', palette(A)[12] == 0, palette(A)); undo(changes(A)[0]['no']); time.sleep(4); ok('and theirs again when they are put back', palette(A)[12] == MATE, palette(A))
i, r = gone('the worn shield', A, SHIELD); undo(changes(A)[0]['no'])
# the last weapons
for g in (B,):
    for code in (SWORD, GUN, SABER): gone('one weapon after the other', g, code)
    time.sleep(4); ok('no weapon left: an empty palette, an empty hand', palette(g)[:12] == [NONE] * 12 and not [x for x in things(g) if x['Type'] == 1] and not g.worn & {0x1001, 0x1002, 0x1003}, palette(g)); g.swing(); g.step(); g.sign_off(); g.sign_in(); g.go('/colony'); g.swing(); time.sleep(1); ok('it is harmless: they swing, walk, sign in again', g.on)
    r = give(g, SABER); time.sleep(4); i = [x['Id'] for x in things(g) if x['Code'] == SABER][0]; ok('a saber for the empty hand and the empty palette: it lies in the bag', r['ok'] and i not in g.worn and i not in palette(g), r['text']); g.sign_off(); g.sign_in(); g.go('/colony'); time.sleep(4); ok('and still does after signing in again', i not in g.worn and i not in palette(g) and g.rows.get(i) == 0, palette(g))
    s = [x['Id'] for x in things(g)].index(i); g.act(s, 1, i); time.sleep(.4); r = undo(changes(g)[0]['no']); ok('a gift in the hand is not taken back any more', not r['ok'] and i in {x['Id'] for x in things(g)}, r)
# the moments nothing can be taken
def to_shop(g):
    g.go('/colony')
    for at in ((192, 34.7, -520), (4.4, 116.9, -891.5), (-2.8, 226.4, -1289.9), (-482, 280, -1052), (-487, 5.5, 2), (-572, 0, -245)):
        g.start(); g.send(packet(5, 3, 0x70, (0x2C, 'I', g.gid), (0x44, '3f', *at)))
        if not g.there(9, 'walk'): return False
    g.send(packet(0x1A, 1, 0x40, (0x30, 'I', 3))); g.send(packet(1, 0x0A, 0x3C, (0x34, 'B', 1), (0x38, 'I', 3))); time.sleep(.5); return True
ok('at the GRM shop', to_shop(A)); t = time.time(); had = len(things(A)); r = delete(A, pick(rows(A, 'bag', SWORD)[0])); ok('a shop window open: refused with the reason after %.0f s, nothing gone' % (time.time() - t), not r['ok'] and 'shop' in r['text'] and len(things(A)) == had and same_bag(A)[0], r['text'])
t = time.time(); r = give(A, RAPIER, element=2, percent=20); time.sleep(.5); ok('a gift comes in with the window open', r['ok'] and len(A.since(t, '0106')) == 1, r['text']); i = U(A.since(t, '0106')[0][1], 0x3C); m = json.load(open(path(A), encoding='utf-8-sig'))['Characters'][0]['Meseta']
A.send(packet(1, 0x0A, 0x3C, (0x34, '4B', 4, 0, 1, 0), (0x38, 'I', i))); time.sleep(4.5); ok('the player sells the given rapier', i not in {x['Id'] for x in things(A)} and raw(A)['Meseta'] > m, raw(A)['Meseta']); A.send(packet(1, 0x0A, 0x3C, (0x34, 'B', 5), (0x38, 'I', 3))); time.sleep(.3); r = delete(A, pick(rows(A, 'bag', SWORD)[0])); ok('the window closed: now it goes', r['ok'], r['text']); undo(changes(A)[0]['no'])
A.go('/colony'); A.swing(); t = time.time(); r = delete(A, pick(rows(A, 'bag', SABER)[0])); ok('in the middle of a blow: it waits (%.1f s), then it goes' % (time.time() - t), r['ok'] and 1 < time.time() - t < 9, r['text']); undo(changes(A)[0]['no'])
stopit = threading.Event(); threading.Thread(target=lambda: [A.swing() or time.sleep(.5) for _ in iter(stopit.is_set, True)], daemon=True).start(); A.act(0, 1, 0x1001); time.sleep(.5); r = delete(A, pick([x for x in rows(A, 'bag', SABER) if x['use']][0] if [x for x in rows(A, 'bag', SABER) if x['use']] else rows(A, 'bag', SABER)[0])); stopit.set(); ok('who keeps fighting keeps it: refused with the reason, nothing put away', not r['ok'] and 'fighting' in r['text'] and [x for x in things(A) if x['Id'] == 0x1001], r)
# a full bag, a full storage
n = 60 - len(things(A)); rs = [give(A, SWORD) for _ in range(n)]; time.sleep(4); ok('%d gifts fill the bag, each with its own number' % n, all(r['ok'] for r in rs) and len(things(A)) == 60 == len({x['Id'] for x in things(A)}) and same_bag(A)[0], [r['text'] for r in rs if not r['ok']][:2], len(things(A)))
had = len(rows(A, 'storage')); r = give(A, SWORD); ok('one more goes into the storage, and the question says so', r['ok'] and 'storage' in r['text'] and len(rows(A, 'storage')) == had + 1 and len(things(A)) == 60, r['text'])
r = undo(changes(A)[0]['no']); ok('that one is deleted in the storage, not taken back', not r['ok'], r)
many = rows(A, 'bag', SWORD)[:20]; r = delete(A, *[pick(x) for x in many]); time.sleep(4); ok('20 deleted at once', r['ok'] and len(things(A)) == 40 and same_bag(A)[0], r['text'][:200], len(things(A)))
r = delete(A, *[pick(x) for x in rows(A, 'bag')[:21]]); ok('more than 20 at once are refused', not r['ok'], r)
# two at once
out_ = []; ts = [threading.Thread(target=lambda k=k: out_.append(give(A, (RAPIER, SWORD)[k % 2], element=1 + k % 6, percent=20))) for k in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]; time.sleep(4); ok('eight gifts in the same moment: all there, all numbers different', all(r['ok'] for r in out_) and len(things(A)) == 48 == len({x['Id'] for x in things(A)}) and same_bag(A)[0], [r['text'] for r in out_ if not r['ok']], len(things(A)))
row = pick(rows(A, 'bag', RAPIER)[0]); out_ = []; ts = [threading.Thread(target=lambda: out_.append(delete(A, row))) for k in range(4)]; [t.start() for t in ts]; [t.join() for t in ts]; time.sleep(3); ok('one thing deleted four times at once goes once', sum(r['ok'] for r in out_) == 1 and len(things(A)) == 47, [r['text'] for r in out_])
# in their own room: the storage's list goes by places
A.go('/room'); time.sleep(1); r = delete(A, pick(rows(A, 'storage')[0])); ok('in their own room nothing is taken out of the storage', not r['ok'] and 'room' in r['text'], r['text']); r = give(A, PHOTON, 3); time.sleep(.5); ok('but a gift comes into the bag there too', r['ok'] and same_bag(A)[0], r['text'], same_bag(A)[1])
# used afterwards: worn, stored, sold
i = [x['Id'] for x in things(A) if x['Code'] == RAPIER][0]; block = struct.pack('<I', i) + struct.pack('>I', RAPIER) + struct.pack('<I', 1) + bytes(20); before = len(rows(A, 'storage')); A.send(packet(0x13, 0x0F, 104, (0x2C, 'IHHIII', A.gid, 0, 1, 0, 0, 0), (0x44, 'I', i), (0x48, '32s', block))); time.sleep(4.5); st = rows(A, 'storage', RAPIER); ok('the player stores a given rapier: its element goes along', len(st) >= 1 and st[-1]['element'] and i not in {x['Id'] for x in things(A)}, st)
A.go('/colony'); time.sleep(.5)
# ---- the mission
print('-- in a mission')
C.sign_in(); C.scene = 'mission'; C.go('/colony'); C.start(); C.send(packet(8, 0x11, 60, (0x2C, 'B', 1), (0x2E, 'HHHI', ZONE['zone'], ZONE['map'], DOOR['entry'], DOOR['counter']))); C.there(20, 'the counter'); t = time.time(); r = give(C, SWORD, go=False); print('     (at the counter: %s after %.0f s)' % (r['text'].replace('\n', ' ')[:110], time.time() - t))
C.send(packet(0xC, 5, 48)); time.sleep(1); C.start(); C.send(packet(0xC, 1, 48, (0x2C, 'I', QUEST))); time.sleep(1); C.mission = True; C.send(packet(8, 7, 60, (0x2C, 'IHHH', QUEST, 0xFFFF, 0xFFFF, 0xFFFF))); ok('in the mission', C.there(20, 'into the mission')); time.sleep(2)
online('in the mission: ', C); time.sleep(3); i, r = gone('in the mission, the worn saber', C, SABER); r = undo(changes(C)[0]['no']); time.sleep(.5); ok('put back in the mission', r['ok'] and i in C.bag, r['text']); time.sleep(4); ok('the game and the server agree', same_bag(C)[0], same_bag(C)[1])
# ---- the shop of a room
print('-- a shop'); B.sign_off(); time.sleep(4.5); stop(); account(B, START, PAL, MagStored=STORED, RoomAoti=True, RoomShop=True, **({} if not MONGO else {'MagDue': True})); drop_one = MONGO and mission_drops.Mongo('127.0.0.1', 49709); MONGO and (drop_one.cmd(DB, {'delete': 'PSU', 'deletes': [{'q': {'_id': B.xuid}, 'limit': 1}]}), drop_one.cmd(DB + '-Mags', {'delete': B.name, 'deletes': [{'q': {}, 'limit': 0}]}))
start(); B.sign_in(); B.go('/room'); time.sleep(1); item = lambda kind, n=0, price=0, many=0: B.send(packet(0x13, 0x0F, 104, (0x2C, 'IHHIII', B.gid, kind, n & 0xFFFF, price, many, 0))); [B.send(packet(0x13, 0x0D, 68, (0x2C, '4I', B.gid, 0x0C, 0, k))) for k in (2, 3)]; time.sleep(1); item(0x11, 1, 50, 8); time.sleep(1); [B.send(packet(0x13, 0x0D, 68, (0x2C, '4I', B.gid, 0x0C, 0, k))) for k in (2, 3)]; time.sleep(1); item(0x11, 0, 900, 1); time.sleep(1)
sh = rows(B, 'shop'); ok('the shop is shown: 8 Photons and a Saber', [(x['name'], x['count']) for x in sh] == [('Photon', 8), ('Saber', 1)], sh)
if len(sh) == 2:
    was = saved(B); r = delete(B, pick(sh[0], 3), pick(sh[1])); sh = rows(B, 'shop'); ok('3 of the Photons and the Saber out of the shop, while they are in the game', r['ok'] and [(x['name'], x['count']) for x in sh] == [('Photon', 5)], r['text'], sh); d = only(was, saved(B), r'[Ss]hop', r'version'); ok('nothing else differs', not d, d)
    B.sign_off(); time.sleep(5); r = delete(B, pick(sh[0])); ok('and the rest while they are away', r['ok'] and not rows(B, 'shop'), r['text']); r = undo(changes(B)[0]['no']); ok('put back: into the storage', r['ok'] and [x['count'] for x in rows(B, 'storage', PHOTON)] == [17], r['text'], rows(B, 'storage'))
# ---- who may ask
print('-- who may ask')
other = next((a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET) if not a[4][0].startswith('127.')), None)
r = post({'what': 'look', 'xuid': A.xuid, 'slot': 0}, host=other) if other else {'ok': False}; ok('a request that comes over the network is refused (%s)' % ('tried' if other else 'no network here'), not r['ok'] and 'rows' not in r, r)
r = post({'what': 'look', 'xuid': A.xuid, 'slot': 0}, key=b'x' * 32); ok('one without the right proof is refused, from this PC too', not r['ok'] and 'rows' not in r, r)
at = '%d %s' % (621355968000000000 + int(time.time() * 1e7), 'once'); q = {'what': 'look', 'xuid': A.xuid, 'slot': 0}; r1, r2 = post(q, at=at), post(q, at=at); ok('one sent a second time is refused', r1['ok'] and not r2['ok'], r2); r = post(q, at='%d old' % (621355968000000000 + int((time.time() - 600) * 1e7))); ok('an old one is refused', not r['ok'], r)
ok('rubbish is refused', not post(None, raw=b'rubbish')['ok'] and not post(None, raw=b'{}')['ok'])
# ---- odd things
print('-- what looks odd'); [g.sign_off() for g in (A, C)]; time.sleep(5); stop()
f = json.load(open(path(C), encoding='utf-8-sig')); clean = rows(C); ok('none of the ordinary things looks odd', not [x for x in clean if x['odd']], [(x['name'], x['odd']) for x in clean if x['odd']])
ODD = [it(0x1201, 0x01090099 << 0 | 0x00FE0000 & 0, 'Saber'), it(0x1202, SWORD, 'Sword', Grind=14), it(0x1203, SWORD, 'Sword', Element=1, ElementPercent=99), it(0x1204, GUN, 'Handgun', Element=2, ElementPercent=80), it(0x1205, PHOTON, 'Photon', Count=500), it(0x1206, SABER, 'Saber'), it(0x1206, SABER, 'Saber'), it(0x1207, 0x01180000, 'Rod', Equipped=1), it(0x1208, MATE, 'Monomate', Grind=2), it(0x1209, 0x01FE0000, 'Hacked')]
if MONGO: mm = mission_drops.Mongo('127.0.0.1', 49709); mm.cmd(DB, {'delete': 'PSU', 'deletes': [{'q': {'_id': C.xuid}, 'limit': 1}]})
account(C, START + ODD[1:], PAL); r = rows(C, 'bag'); print('\n'.join('     %-9s x%-3s +%s %s %s%%: %s' % (x['name'], x['count'], x['grind'], x['element'], x['percent'], x['odd']) for x in r if x['odd'])); ok('nine odd ones are marked, the ordinary ones are not', [bool(x['odd']) for x in r] == [False] * 6 + [True] * 9, [(x['name'], x['odd']) for x in r])
r = ask(what='odd'); ok('all players: the same nine', r['ok'] and len([x for x in r['rows'] if x['character'] == C.name]) == 9, r['text']); r = delete(C, *[pick(x) for x in rows(C, 'bag') if x['name'] == 'Hacked']); ok('a hacked one deleted', r['ok'] and not [x for x in things(C) if x['Name'] == 'Hacked'], r)
r = ask(what='items'); l = r['items']; ok('%d items can be given, none twice, none without a name' % len(l), r['ok'] and len(l) == len({x['code'] for x in l}) and all(x['name'] and x['name'] != 'Un-named item' for x in l))
start(); rs = {}; free = [x for x in l]
E_.sign_in(); E_.go('/colony'); time.sleep(1); fails = []
for n, x in enumerate(R.sample(l, 40)):
    r = post(dict(what='give', xuid=E_.xuid, slot=0, code=x['code'], count=x['stack'], grind=x['grind'], element=5 if x['most'] else 0, percent=x['most'], go=True)); r['ok'] or fails.append((x['name'], r['text']))
time.sleep(4); before = {x['Id'] for x in things(E_)}; E_.sign_off(); E_.sign_in(); time.sleep(4.5); left = {x['Id'] for x in things(E_)}; ok('40 items of all kinds, at their most: the server\'s own bag check at the login keeps every one', not fails and before == left and not [x for x in raw(E_).get('Aside') or []], fails[:4], len(before - left))
odd = [x for x in rows(E_, 'bag') if x['odd']]; ok('and none of them looks odd', not odd, [(x['name'], x['odd']) for x in odd]); E_.sign_off(); time.sleep(4.5)
log = open(D + '/server.log', encoding='utf-8', errors='replace').read(); w = [l[13:300] for l in log.splitlines() if ' WARN ' in l and 'inventory manager: a request' not in l]; ok('the server warned of nothing', not w, w[:5]); ok('the server log has a line for every gift', log.count('inventory manager: gave') >= 40)
b = os.listdir(D + '/item-changes/backups'); lines = [json.loads(x) for x in open(D + '/item-changes/changes.jsonl', encoding='utf-8')]; ok('%d copies of accounts and %d lines in the list of changes' % (len(b), len(lines)), len(b) > 50 and all(('reason' in x) == (x.get('kind') == 'deleted') for x in lines)); stop()
