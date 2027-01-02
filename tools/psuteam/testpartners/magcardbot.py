"""The MAG's partner card is handed over once (added 2026-12-30; Lobby.SendHeld, 1602). magcard.sh starts it: first, then the server is started anew, then again. usage: magcardbot.py <account> <host> <rows file> first | again
The bot keeps the list the game keeps (82312AB0) and does what the game does after a feeding (8236CDB0, 82312C40): a fighting partner whose number 2Ah isn't in the list is handed over with a message, 1603 twice and 1605. Fed until it evolves
and on, out of the room and back, logged in anew, after a restart: one message in all, and her card once in the list that invites her (1501)."""
import json, os, re, sys
MODE = sys.argv.pop(); HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testunused/unusedbot.py'; s_ = open(HERE_, encoding='utf-8').read(); sys.argv.append('off'); s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index("if MODE in ('fight'")].replace('MODE = sys.argv.pop(); ', 'sys.argv.pop(); ', 1), 'unusedbot', 'exec'))
KEEP = os.path.join(DATA, 'magcard.json'); DBN = os.environ.get('DB'); U4 = lambda p, a: struct.unpack_from('<I', p, a)[0]; PARTNERS = {r['form'] for r in sheet('mag_evolution') if r['partner']}
if DBN: import mission_drops as MD; MG = MD.Mongo('127.0.0.1', 49709)
class Game:
    """what this player's game knows"""
    def __init__(g): g.held, g.lists, g.rows = [], 0, None
G = Game(); told = 0
def hear(L):
    for p in L:
        if cmd(p) == '1602': G.held = [struct.unpack_from('<HHI', p, 0x30 + 8 * i) for i in range(U4(p, 0x188))]; G.lists += 1; G.name = bytes(p[0x18C:0x1CC]).decode('utf-16-le').split('\0')[0]; assert len(p) == 0x1D0
        if cmd(p) == '1501': G.rows = [(U4(p, 0x30 + i * 0x1D8 + 0x48), bytes(p[0x30 + i * 0x1D8:][:0x40]).decode('utf-16-le').split('\0')[0]) for i in range(U4(p, 0x2C))]
    return L
plain = Player.rd
def rd(P, *a): p = plain(P, *a); hear([bytes(p)]); return p
rd.__defaults__ = plain.__defaults__; Player.rd = rd
has = lambda: any(n == 0x2A for n, g, b in G.held)
def feed(P, code='03010000'):
    """one item; the form she has after it; the game's own end of a feeding"""
    global told
    item = next(x for x in P.account()['Items'] if '%08x' % x['Code'] == code); q = packet(0x13, 0x0F, 104); q[0x2C:0x34] = struct.pack('<IHH', P.gid, 4, 1); q[0x44:0x48] = struct.pack('<I', item['Id']); q[0x48:0x54] = struct.pack('<I', item['Id']) + struct.pack('>I', item['Code']) + struct.pack('<I', 1); P.send(q)
    p, _ = P.until('1312'); form = struct.unpack_from('<H', p, 0x32)[0]; P.drain(.4); at_once = has()
    if form in PARTNERS and not has():
        told += 1
        for bit in (0, 1): q = packet(0x16, 3, 0x34); struct.pack_into('<HBB', q, 0x30, 0x2A, bit, 0); P.send(q)
        P.send(packet(0x16, 5, 0x30)); P.drain(.5)
    return form, at_once
cards = lambda: [r for r in G.rows or [] if r[0] >> 24 == 0x7E]
def invited(P):
    q = packet(0x10, 0x1B, 112); q[0x2C:0x30] = struct.pack('<I', cards()[0][0]); P.send(q); P.until('1005'); P.drain(.3); return True
def db_cards(): d = next(x for x in MG.find(DBN, 'mags') if x['_id'] == 'partner cards'); return [c for l in d['players'].values() for c in l if c['kind'] == 'mag']
if MODE == 'first':
    A = make(1, [(0x7000, 0x03010000, 30, 'Monomate'), (0x7001, 0x01090000, 1, 'Saber')]); A.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', A.xuid + '.json'); s = read_save(path)
    s = re.sub(r'"SaveNumber":(\d+)', lambda m: '"SaveNumber":%d' % (int(m[1]) + 600000), s); s, n = re.subn(r'"MagStats":\[[^\]]*\]', '"MagStats":[3499,0,0,0,45]', s); assert n; write_save(path, s)
    if DBN:
        for c in MG.collections(DBN + '-Mags'):
            for d in MG.find(DBN + '-Mags', c):
                if 'stat1' in d: MG.cmd(DBN + '-Mags', {'update': c, 'updates': [{'q': {'_id': d['_id']}, 'u': {'$set': {'stat1': 3499, 'stat2': 0, 'stat3': 0, 'stat4': 0, 'stat5': 45}}}]})
    login(A, False); A.drain(1); ok('before: no card anywhere, and the list says so (%d of them came)' % G.lists, G.lists > 0 and not has() and not cards(), (G.held, G.rows))
    q = packet(0x16, 3, 0x34); struct.pack_into('<HBB', q, 0x30, 0x2A, 0, 0); A.send(q); A.send(packet(0x16, 5, 0x30)); A.drain(.5); ok('1603 alone gives nobody a card', not has() and not cards(), (G.held, G.rows))
    forms = []
    for code in ('03010000', '03010000', '01090000'): f, at_once = feed(A, code); forms.append(f)      # the blade is what her last level lacks
    ok('fed until she fights beside her owner: forms %s' % forms, forms[-1] in PARTNERS); ok('   her card is in the list that invites her, once: %s' % cards(), len(cards()) == 1); ok('   the game\'s list keeps her out until the card is handed over, then has her, in a group the party menu lists nobody of', not at_once and told == 1 and has() and [g for n, g, b in G.held] == [0x7F] and G.held[0][2] == 3, (at_once, told, G.held))
    more = [feed(A)[0] for _ in range(4)]; ok('fed four times more (%s): no message' % more, told == 1); A.say('/colony'); A.until('021B'); A.arrive(); A.drain(.5); ok('out of the room: the list has her', has() and len(cards()) == 1); ok('she can be invited as before', invited(A)); time.sleep(3.6)
    json.dump([A.xuid, A.name], open(KEEP, 'w'))
else: A = Player(1); A.xuid, A.name = json.load(open(KEEP))
for turn in range(2):
    if MODE == 'first' or turn: A.g.close(); time.sleep(4)
    G.__init__(); login(A, False); A.drain(1); was = told if MODE == 'first' else 0
    if MODE == 'again': told = was
    ok('logged in %s: the list has her at once, her card is there once: %s' % ('after a restart' if MODE == 'again' and not turn else 'anew', cards()), has() and len(cards()) == 1); more = [feed(A) for _ in range(3)]; ok('   fed three times: no message', told == was, told)
if DBN: c = db_cards(); ok('one card of hers in the database: %s' % c, len(c) == 1)
time.sleep(3.6); ok('nothing new in the save', 'MagCardNew' not in json.dumps(A.account())); print('PASS' if checks and all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
