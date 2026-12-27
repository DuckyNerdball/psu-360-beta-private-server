"""The mags a player owns when sheets/mag_types.json's switch moves (added 2026-12-26). Starts its own servers, one built with types 0 and one with types 1, on the same players: every mag in the bag, on
the palette, in the mag's storage, in a room shop, in a sale left open and in a synthesis under way has to have the other number and nothing else changed, there and back, twice, and with the server killed
while it turns them. Then what the player's game and a second player are told.
usage: python tools/magtypesbot.py <exe with types 0> <exe with types 1> <account json holding a character> <first of 4 free ports> <work folder> <Imported Items.json with the mags under both numbers>
    [--mongo <database that starts with PSUCopy>] [--many <accounts more, for the kills>]"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OFF, ON, SRC_, PORT_, WORK_, IMPORTED = sys.argv[1:7]; rest = sys.argv[7:]; MANY = int(rest[rest.index('--many') + 1]) if '--many' in rest else 150
sys.argv = ['roomshopbot.py', OFF, SRC_, PORT_, WORK_] + (['--mongo', rest[rest.index('--mongo') + 1]] if '--mongo' in rest else [])
exec(compile(open(os.path.join(HERE, 'roomshopbot.py'), encoding='utf-8').read().split('\ndef play():')[0].replace('seconds=15', 'seconds=90'), 'roomshopbot', 'exec'))
MAGS = json.load(open(os.path.join(HERE, '..', 'sheets', 'mag_types.json'), encoding='utf-8'))['mags']; TO = {int(m['old'], 16): int(m['code'], 16) for m in MAGS}; BACK = {v: k for k, v in TO.items()}; NAME = {int(m['old'], 16): m['name'] for m in MAGS}
SLOTS = int(re.search(r'BoardSlots = (\d+)', open(os.path.join(HERE, '..', 'server', 'Generated', 'RoomFile.g.cs'), encoding='utf-8').read()).group(1))
BATNARA, BOARD, DUKE = 0x01190201, 0x0D0B4A00, 0x01170100      # a wand one digit away from Pit, which has to stay one
FAR = 3155378975 * 10 ** 9      # a synthesis that ends in the year 9999


def benc(doc):      # with lists, dates and long numbers, to write documents back
    out = b''
    for k, v in doc.items() if isinstance(doc, dict) else ((str(i), x) for i, x in enumerate(doc)):
        n = k.encode() + b'\0'
        if isinstance(v, bool): out += b'\x08' + n + bytes([v])
        elif isinstance(v, str): b = v.encode() + b'\0'; out += b'\x02' + n + struct.pack('<i', len(b)) + b
        elif isinstance(v, int): out += b'\x10' + n + struct.pack('<i', v) if -2 ** 31 <= v < 2 ** 31 else b'\x12' + n + struct.pack('<q', v)
        elif isinstance(v, float): out += b'\x01' + n + struct.pack('<d', v)
        elif isinstance(v, (list, dict)): out += (b'\x04' if isinstance(v, list) else b'\x03') + n + benc(v)
        elif v is None: out += b'\x0a' + n
    return struct.pack('<i', len(out) + 5) + out + b'\0'


def all_of(name, db):
    r = mongo({'find': name, 'filter': {}, 'batchSize': 5000, '$db': db})['cursor']['firstBatch']; return r


def free():
    for k in range(4):
        try: socket.create_connection(('127.0.0.1', PORT + k), 1).close()
        except OSError: continue
        raise SystemExit('port %d is taken' % (PORT + k))


def seed_mags():
    seed(); os.makedirs(WORK + '/game/dev', exist_ok=True); shutil.copy(IMPORTED, WORK + '/game/dev/Imported Items.json'); a = load(OWNER); c = a['Characters'][0]; n = [0x2000]; items = []
    def thing(code, name, **k): n[0] += 1; items.append(dict({'Id': n[0], 'Code': code, 'Count': 1, 'Type': 1, 'Name': name, 'Technics': []}, **k))
    for j in range(3):      # one of each stays in the bag, one goes into the mag, five go into the shop
        for i, (old, name) in enumerate(NAME.items()): thing(old, name, Grind=(i + 3 * j) % 11, PpUsed=5 + i, Element=1 + i % 6, ElementPercent=10 + i, GrindLimit=10, CritAtp=j)
    items = items[:29]; thing(BATNARA, 'Batnara', Grind=4); items[0]['Technics'] = [0x050F0000, 0]; c['Items'] = items; c['MagBoards'] = [base64.b64encode(struct.pack('<I', 0x7001) + struct.pack('>I', BOARD) + struct.pack('<I', 1) + bytes(20)).decode()] + [None] * (SLOTS - 1)
    c['MagBoardJobs'] = ['%08x 1 %d 0 %08x 1 30' % (DUKE, FAR, BOARD)] + [None] * (SLOTS - 1); c['MagBoardPaid'] = ['%d 07010300:1' % FAR] + [None] * (SLOTS - 1); c['MagBoardsUsed'] = [0] * SLOTS; c['MagDue'] = True; c['MagStored'] = []; c['Level'] = 100; store(OWNER, a)
    a = load(CARL); a['Characters'][0]['Aside'] = [dict(items[0], Id=0x2F01), dict(items[6], Id=0x2F02)]; a['Characters'][0]['Items'].append(dict(items[29], Id=0x2F03)); store(CARL, a)      # a full bag, so what was set aside stays there
    for i in range(MANY):      # more players, each with every mag, so a kill hits the middle
        x = 'feedfacecb%06x' % i; b = copy.deepcopy(load(ANNA)); b['Xuid'] = x; k = b['Characters'][0]; k.update(Name='M%d' % i, Items=[dict(it, Id=0x3000 + q) for q, it in enumerate(items)], MagStored=copy.deepcopy(items[:12]), MagBoardJobs=list(c['MagBoardJobs'])); store(x, b)


FIELDS = ('Id', 'Count', 'Grind', 'GrindLimit', 'CritAtp', 'CritElement', 'Element', 'ElementPercent', 'PpUsed', 'Equipped')
low = lambda k: k[0].lower() + k[1:]


def kept():
    """{place: [(code, the rest)]} of every mag and of the wand, as the files and the database hold them, not asked through a server."""
    out = {}; files = set(os.listdir(WORK + '/accounts'))
    for f in sorted(x for x in files if x.endswith('.json') or x.endswith('.json.tmp') and x[:-4] not in files):      # a kill can leave a .json.tmp: beside its file it is nothing, without it it is the save (Storage.FinishSavedFiles)
        c = json.load(open(WORK + '/accounts/' + f, encoding='utf-8'))['Characters'][0]; f = f[:-4] if f.endswith('.tmp') else f; it = lambda i: (int(i['Code']), tuple(i.get(k, 0) for k in FIELDS) + (tuple(i.get('Technics') or ()), i['Name'])); x = f[:-5]
        out['file %s bag' % x] = [it(i) for i in c['Items']]; out['file %s aside bag' % x] = [it(i) for i in c.get('Aside') or []]; out['file %s storage' % x] = [it(i) for i in c.get('MagStored') or []]; s = c.get('Shop') or {'Out': [], 'Sales': []}
        out['file %s shop' % x] = [it(o['Item']) + (o['Price'],) for o in s['Out'] if o]; out['file %s sales' % x] = [it(o['Item']) + (o['Buyer'],) for o in s['Sales']]; out['file %s work' % x] = [(int(j[:8], 16), j[8:]) for j in c.get('MagBoardJobs') or [] if j]
    if DB:
        it = lambda i: (int(i['item'], 16), tuple(int(i.get(low(k), 0)) for k in FIELDS[1:9]) + (tuple(i.get('technics') or ()), i['name']))
        for d in all_of('PSU', DB):
            for c in d['characters']:
              for part, field in (('bag', 'items'), ('aside bag', 'aside')): out['db %s %s' % (d['_id'], part)] = [(int(i['code']), tuple(int(i.get(low(k), 0) or 0) for k in FIELDS) + (tuple(i.get('technics') or ()), i['name'])) for i in c.get(field) or []]
              out['db %s late' % d['_id']] = sorted((int(m), '') for m in re.findall(r'"Code":(\d+)', c.get('magLate') or ''))
        for name in [d['name'] for d in mongo({'listCollections': 1, 'nameOnly': True, '$db': DB + '-Mags'})['cursor']['firstBatch']]:
            for d in all_of(name, DB + '-Mags'):
                s = d.get('shop') or {}; out['db %s storage' % name] = [it(i) for i in d.get('storage', [])]; out['db %s shop' % name] = [it(i) + (int(i['price']),) for i in s.get('items', [])]
                out['db %s sales' % name] = [it(i['item']) + (i['buyer'],) for i in s.get('sales', [])]; out['db %s work' % name] = [(int(b['job'][:8], 16), b['job'][8:]) for b in d.get('boards', []) if b.get('job')]
        for part in ('-Shops', '-Drops', '-Classes'):
            for name in [d['name'] for d in mongo({'listCollections': 1, 'nameOnly': True, '$db': DB + part})['cursor']['firstBatch']]:
                got = [(int(d['item'], 16), d['_id'], d.get('price'), d.get('percent')) for d in all_of(name, DB + part) if d.get('item') and int(d['item'], 16) in KNOWN]
                if got: out['db %s %s' % (part[1:], name)] = got
        out['db offered'] = sorted((int(x, 16), d['_id']) for d in all_of('ShopStock', DB) for x in d['items'].split() if int(x, 16) in KNOWN)
    # a T-Mag's technics stand on buttons 3 and 4 once its player came in with left_hand 1 (tools/maghandbot.py looks at that): here only which they are
    hand = lambda e: e if e[0] not in KNOWN or len(e) < 2 or not isinstance(e[1], tuple) or len(e[1]) < 2 or not isinstance(e[1][-2], tuple) or len(e[1][-2]) != 4 or any(e[1][-2][:2]) else (e[0], e[1][:-2] + (e[1][-2][2:], e[1][-1])) + e[2:]
    out = {k: [hand(e) for e in v] for k, v in out.items()}
    # not compared: the goggles (their id changes when two players online have the same one), and with MongoDB the account file's own copies of storage, shop and work, which every login empties: the database counts
    return {k: w for k, w in ((k, [e for e in v if e[0] != GOGGLES]) for k, v in out.items() if not (DB and k.startswith('file ') and not k.endswith(' bag'))) if w}


KNOWN = set(TO) | set(BACK)
def turned(state, by): return {k: [(by.get(e[0], e[0]),) + e[1:] for e in v] if k != 'db offered' else sorted((by.get(e[0], e[0]),) + e[1:] for e in v) for k, v in state.items()}
def mags_in(state): return sum(e[0] in KNOWN for v in state.values() for e in v)
def table(rows):
    """How many mags each kind of place holds, one column a state."""
    kind = lambda k: k.split(' ')[0] + ' ' + (k.split(' ', 2)[2] if k.split(' ')[-1] in ('bag', 'storage', 'shop', 'sales', 'work', 'late') else 'shop lists' if k.startswith('db Shops') else 'drop lists' if k.startswith('db Drops') else 'class starts' if k.startswith('db Classes') else k.split(' ', 1)[1])
    count = [collections.Counter() for _ in rows]; [c.update({kind(k): sum(e[0] in KNOWN for e in v)}) for c, (_, state) in zip(count, rows) for k, v in state.items()]; new = [sum(e[0] in BACK for v in state.values() for e in v) for _, state in rows]
    print('| mags in | ' + ' | '.join(n for n, _ in rows) + ' |'); [print('| %s | %s |' % (k, ' | '.join(str(c[k]) for c in count))) for k in sorted(set().union(*count)) if any(c[k] for c in count)]
    print('| all | %s |\n| of them by AOTI\'s number | %s |' % (' | '.join(str(sum(c.values())) for c in count), ' | '.join(map(str, new))))


def compare(what, got, want):
    d = [(k, [e for e in got.get(k, []) if e not in want.get(k, [])][:2], [e for e in want.get(k, []) if e not in got.get(k, [])][:2]) for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k)]
    check('%s (%d mags in %d places)' % (what, mags_in(got), len(got)), not d, len(d), d[:4])


def run(exe, seconds=None):
    """The server up and down again; seconds: killed so long after its start, wherever it is then."""
    global EXE
    EXE = exe
    if seconds is None: server.start(); time.sleep(1.5); server.kill(); return
    env = dict(os.environ, MELTY_NET_DIR=os.path.abspath(WORK)); p = subprocess.Popen([exe, '--server'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env); time.sleep(seconds); p.kill(); p.wait(180)


def said(since=0): return [l.split('] ')[-1].strip() for l in open(WORK + '/server.log', encoding='utf-8', errors='replace').read()[since:].split('\n') if ' mags: ' in l or ' mag(s) under' in l]


def main():
    global EXE
    free(); seed_mags()
    if DB: warm()
    server.start()
    for x in list(NAMES): Player(x).close()
    time.sleep(settle)
    o = Player(OWNER); o.go(OWNER); o.act(0x0A, 0, 1000); bag = load(OWNER)['Characters'][0]['Items']
    for i in [i for i in bag if 0x2000 + 12 < i['Id'] <= 0x2000 + 29]: o.item(0, 1, item_id=i['Id'], block=struct.pack('<I', i['Id']) + struct.pack('>I', i['Code']) + struct.pack('<I', 1) + bytes(20)); time.sleep(0.05)
    time.sleep(1); stock, _ = o.lists(); check('17 mags are in the storage and the owner\'s window lists them', len([e for e in stock if e[0] in TO]) == 17, len(stock), [hex(e[0]) for e in stock])
    if not o.lists()[1]['open']: print('    (the shop is shut)')
    for k, m in enumerate((0x01190200, 0x01170100, 0x01190700, 0x01190603, 0x01170603)): put(o, m, 1, 5000 + k)
    time.sleep(settle); o.close(); time.sleep(settle); server.kill()
    if DB:      # a sale the server was stopped in, for a buyer who doesn't come back in this test
        for name in ('SHOPKEEP',):
            d = all_of(name, DB + '-Mags')[0]; s = d['shop']; s['sales'] = [{'no': 77, 'buyer': 'feedfacecafeffff', 'buyerSlot': 0, 'buyerName': 'GONE', 'price': 9, 'item': {'name': 'Pit', 'item': '01190200', 'count': 1, 'grind': 7}}]
            mongo({'update': name, 'updates': [{'q': {'_id': d['_id']}, 'u': {'$set': {'shop': s}}}], '$db': DB + '-Mags'})
    else: a = load(OWNER); a['Characters'][0]['Shop']['Sales'] = [{'No': 77, 'Buyer': 'feedfacecafeffff', 'BuyerSlot': 0, 'BuyerName': 'GONE', 'Price': 9, 'Item': {'Id': 0, 'Code': 0x01190200, 'Count': 1, 'Type': 1, 'Grind': 7, 'Name': 'Pit', 'Technics': []}}]; store(OWNER, a)
    if DB:      # more players in the database, as copies of the owner
        d = next(x for x in all_of('PSU', DB) if x['_id'] == OWNER); m = all_of('SHOPKEEP', DB + '-Mags')[0]
        for i in range(MANY): mongo({'insert': 'PSU', 'documents': [dict(d, _id='feedfacecc%06x' % i, characters=[dict(d['characters'][0], roomId=0x5000 + i, roomShop=False, name='C%d' % i)])], '$db': DB}); mongo({'insert': 'COPY%d' % i, 'documents': [dict(m, owner='')], '$db': DB + '-Mags'})
        for part in ('-Drops', '-Classes'):      # a host's own rows, where Sega has no mag
            name = sorted(d['name'] for d in mongo({'listCollections': 1, 'nameOnly': True, '$db': DB + part})['cursor']['firstBatch'])[0]
            mongo({'insert': name, 'documents': [{'_id': 'host-row', 'kind': 'enemy', 'enemy': 'polty', 'roll': 9, 'item': '01170b00', 'name': 'Elsral', 'percent': 1.0, 'amount': 1, 'count': 1, 'tier': 'Rare', 'order': 99}], '$db': DB + part})
    old = kept(); new = turned(old, TO); check('before: only numbers of today', not any(e[0] in BACK for v in old.values() for e in v)); print('    %d mags in %d places' % (mags_in(old), len(old)))
    states = [('start, types 0', old)]
    for lap in (1, 2):
        run(ON); states.append(('types 1', kept())); compare('lap %d: types 1, every mag has AOTI\'s number and the rest is the same' % lap, kept(), new); run(ON); compare('lap %d: types 1 again changes nothing' % lap, kept(), new)
        if lap == 1: talk(ON, new, True)
        run(OFF); states.append(('types 0', kept())); compare('lap %d: types 0, everything as it was at the start' % lap, kept(), old)
        if lap == 1: talk(OFF, old, False)
    lost = WORK + '/accounts/feedfacecb000003.json'; os.rename(lost, lost + '.tmp'); open(WORK + '/accounts/feedfacecbffffff.json.tmp', 'w').write('{"Xuid":"feedfacecbffffff","Char')
    run(OFF); check('a save left without its name by a stopped server is there again, half a one is left alone', os.path.exists(lost) and not os.path.exists(WORK + '/accounts/feedfacecbffffff.json')); os.remove(WORK + '/accounts/feedfacecbffffff.json.tmp'); compare('   and nothing else changed', kept(), old)
    table(states)
    # killed while it turns them
    mixed = 0
    for exe, want, there in ((ON, new, TO), (OFF, old, BACK)):
        for k in range(40):
            run(exe, 0.3 + 0.12 * k); s = kept(); n = sum(e[0] in there for v in s.values() for e in v); done = sum(e[0] in there.values() for v in s.values() for e in v)
            check_same = {k_: [(there.get(e[0], e[0]),) + e[1:] for e in v] for k_, v in s.items()}
            if {k_: sorted(map(str, v)) for k_, v in check_same.items()} != {k_: sorted(map(str, v)) for k_, v in want.items()}: compare('killed after %.2f s: nothing lost' % (0.3 + 0.12 * k), turned(s, there), want)
            mixed += bool(n and done)
            if n and done: print('    killed after %.2f s: %d turned, %d not yet, none lost' % (0.3 + 0.12 * k, done, n))
            if not n: break
        run(exe); compare('then started and left alone', kept(), want)
    check('at least one kill was in the middle', mixed > 0, mixed)
    print('magtypesbot: all %d checks passed%s' % (checks, ' on MongoDB' if DB else '')); print('\n'.join('    ' + x for x in said()[:8]))


def talk(exe, state, on):
    """What the owner's game and a visitor's are told."""
    global EXE
    EXE = exe; server.start(); time.sleep(0.5); o = Player(OWNER); by = TO if on else {}; f = lambda c: by.get(c, c)
    o.g.sendall(packet(8, 0x15, 44)); bag, _ = o.wait('0A0A', 0); ids = {e[1][0]: e[0] for e in state[('db %s bag' if DB else 'file %s bag') % OWNER]}; wrong = [i for i, c in ids.items() if c in KNOWN and struct.pack('<I', i) + struct.pack('>I', c) not in bag]
    check('the owner\'s bag names every mag by its number and its own id', not wrong and not any(struct.pack('<I', i) + struct.pack('>I', (BACK if on else TO)[c]) in bag for i, c in ids.items() if c in (BACK if on else TO)), wrong)
    o.go(OWNER); stock, shop = o.lists(); check('the storage window lists them', sorted(e[0] for e in stock if e[0] in KNOWN) == sorted(e[0] for e in state[('db %s storage' % 'SHOPKEEP') if DB else 'file %s storage' % OWNER]), [hex(e[0]) for e in stock])
    check('the shop window too', sorted(v[0] for v in slots(shop).values()) == sorted(f(c) for c in (0x01190200, 0x01170100, 0x01190700, 0x01190603, 0x01170603)))
    b = Player(BERT); b.go(OWNER); seen = {v[0] for v in slots(b.look()).values()}; check('a visitor sees them in the shop', seen == {f(c) for c in (0x01190200, 0x01170100, 0x01190700, 0x01190603, 0x01170603)}, [hex(c) for c in seen], said()[-3:])
    room = [i for i, e in enumerate(o.lists()[0]) if e[0] == f(0x01190500)]; check('Coni can be found in the storage', len(room) >= 1)
    o.close(); b.close(); time.sleep(1); server.kill()



if __name__ == '__main__':
    try: main()
    except OSError: print("the server:", server.p and server.p.poll()); raise
    finally:
        server.kill()
        if DB: drop()
        if 'KEEP_WORK' not in os.environ: shutil.rmtree(WORK, ignore_errors=True)
