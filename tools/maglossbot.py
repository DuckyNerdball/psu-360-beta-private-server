"""Moments in which a player could lose a mag around sheets/mag_types.json's switch, each played (added 2026-12-26):
 back      a server from before (it doesn't know the types) started on turned saves, players in and out, the storage and the shop opened, the storage changed; then the server with the types again: every mag is
           there with its id, grind, PP, element and technics, only put away;
 copy      the copy of a save a player's launcher kept from before the switch, handed in after the server lost its own;
 friend    a friend whose game doesn't know the items: it reports a bag without them again and again;
 sale      a sale a stopped server left open: the buyer comes after the switch and gets the mag once, the seller's side is closed;
 zero      after all of it types 0: everything as at the start.
usage: python tools/maglossbot.py <exe with types 0> <exe with types 1> <the server from before> <account json> <first of 4 free ports> <work folder> <Imported Items.json with both numbers> [--mongo <PSUCopy...>]"""
import os, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); BEFORE_ = sys.argv.pop(3); sys.argv += ['--many', '3']; t_ = open(os.path.join(HERE, 'magtypesbot.py'), encoding='utf-8').read(); __file__ = os.path.join(HERE, 'magtypesbot.py')
exec(compile(t_.split('\ndef main():')[0], 'magtypesbot', 'exec')); setup = t_[t_.index("    free(); seed_mags()"):t_.index("    old = kept(); new = turned(old, TO)")]; ns = {}
def up(exe):
    global EXE
    EXE = exe; server.start(); time.sleep(.5)
def down(): time.sleep(settle); server.kill()
def lines(*w): return [l[13:260] for l in open(WORK + '/server.log', encoding='utf-8', errors='replace').read().split('\n') if any(x in l for x in w)]
flat = lambda s: {k.replace(' aside bag', ' bag'): v for k, v in s.items()}
def things(state):
    """Every mag of each player's places, sorted, bag and aside together, whatever is worn."""
    out = {}
    for k, v in state.items():
        if k.startswith(('db Shops', 'db Drops', 'db Classes', 'db offered')): continue
        name = k.replace(' aside bag', ' bag'); got = [(e[0], e[1][:9] + (0,) + e[1][10:] if name.endswith(' bag') else e[1]) + e[2:] for e in v if e[0] in KNOWN or e[0] == BATNARA]; out.setdefault(name, []).extend(got)
    return {k: sorted(map(repr, v)) for k, v in out.items() if v}
def main():
    exec(compile('def fill():\n    global EXE\n' + setup, 'setup', 'exec'), globals()); fill()
    a = {'db': None}; old = things(kept()); want = things(turned(kept(), TO)); print('    %d mags in %d places' % (sum(map(len, old.values())), len(old)))
    # a player's own copy from before the switch
    up(OFF); o = Player(OWNER); b = Player(BERT); time.sleep(1); copies = json.loads(urllib.request.urlopen('http://127.0.0.1:%d/psu/save-copy' % PORT, timeout=20).read()); mine = [c for c in copies['copies'] if c['xuid'] == OWNER]; o.close(); b.close(); down()
    check('copy: the launcher keeps a signed copy with today\'s numbers', len(mine) == 1 and '"Code":18416128' in mine[0]['account'] and '"Code":18481152' not in mine[0]['account'], [len(copies['copies'])]); old = things(kept()); want = things(turned(kept(), TO))
    # the switch, then the server from before on the turned saves
    up(ON); o = Player(OWNER); o.go(OWNER); o.lists(); o.close(); down(); check('types 1: every mag by its number, the rest as it was', things(kept()) == want, {k: (len(v), len(want.get(k, []))) for k, v in things(kept()).items() if v != want.get(k)})
    up(BEFORE_)
    for x in (OWNER, CARL, ANNA): Player(x).close()
    o = Player(OWNER); o.go(OWNER); stock, shop = o.lists(); print('    the server from before shows %d of the stored mags and %d of the shop\'s' % (len([e for e in stock if e[0] in BACK]), len(slots(shop))))
    o.act(0x0A, 0, 500); MATE_ = 0x2F55; at = o.item(0, 1, item_id=load(OWNER)['Characters'][0]['Items'][-1]['Id'], block=struct.pack('<I', load(OWNER)['Characters'][0]['Items'][-1]['Id']) + struct.pack('>I', load(OWNER)['Characters'][0]['Items'][-1]['Code']) + struct.pack('<I', 1) + bytes(20)); time.sleep(1)
    v = Player(ANNA); v.go(OWNER); v.look(); v.close(); o.close(); down(); aside = lines('set aside'); print('    ' + (aside[0][:200] if aside else 'nothing set aside'))
    up(BEFORE_); Player(OWNER).close(); down()
    up(ON); o = Player(OWNER); o.go(OWNER); o.lists(); Player(CARL).close(); o.close(); down(); got = things(kept()); check('back: the server from before was there twice, then the types again: %d mags, each as it was' % sum(map(len, got.values())), got == want, {k: ([e for e in got.get(k, []) if e not in want.get(k, [])][:2], [e for e in want.get(k, []) if e not in got.get(k, [])][:2]) for k in set(got) | set(want) if got.get(k) != want.get(k)})
    # a friend whose game has no such items (an old launcher): it reports a bag without them, over and over, sends a palette without them and goes from place to place
    f = load(ANNA); c = f['Characters'][0]; thing = lambda i, code, name, **k: dict({'Id': i, 'Code': code, 'Count': 1, 'Type': 1, 'Name': name, 'Technics': [], 'Equipped': 0}, **k)
    c['Items'] = [thing(0x5001 + i, old_, n_, Grind=i % 5, PpUsed=i) for i, (old_, n_) in enumerate(NAME.items())] + [thing(0x5101 + i, 0x01090000, 'Saber') for i in range(16)]; f['SaveNumber'] = f.get('SaveNumber', 0) + 100; store(ANNA, f); up(ON); p = Player(ANNA); p.g.sendall(packet(8, 0x15, 44)); p.wait('0A06', 0); place = ('db %s bag' if DB else 'file %s bag') % ANNA; mags_of = lambda: things({k: v for k, v in kept().items() if ANNA in k}).get(place, [])
    def report():
        ids = [i for i in range(0x5101, 0x5111)] + [i['Id'] for i in load(ANNA)['Characters'][0]['Items'] if i['Code'] == GOGGLES]; q = urllib.request.Request('http://127.0.0.1:%d/psu/bag-check' % PORT, data=' '.join('%x' % i for i in ids).encode(), method='POST'); return urllib.request.urlopen(q, timeout=20).read()
    mark = len(p.got)
    for k in range(6): report(); time.sleep(2.2)
    sent = [x for x in p.got[mark:] if cmd(x) == '0106']; q = packet(1, 9, 124); q[52:124] = struct.pack('<18I', *([0xFFFFFFFF] * 12 + [0] * 6)); p.g.sendall(q); time.sleep(.5); p.go(ANNA)
    for k in range(3): report(); time.sleep(2.2)
    p.close(); down(); got = mags_of(); check('friend: his game reports a bag without the mags nine times and saves a palette without them: the server sends them again (%d) and keeps all %d' % (len(sent), len(got)), len(got) == 12 and len(sent) >= 12, len(got), len(sent)); up(ON); p = Player(ANNA); bag, _ = p.wait('0A0A', 0); p.close(); down(); check('   at his next login all 12 are in the bag he is sent, by AOTI\'s numbers', all(struct.pack('<I', 0x5001 + i) + struct.pack('>I', TO[old_]) in bag for i, old_ in enumerate(NAME)) and mags_of() == got)
    # the open sale: BERT is the buyer
    if DB: d = all_of('SHOPKEEP', DB + '-Mags')[0]; s = d['shop']; s['sales'] = [{'no': 78, 'buyer': BERT, 'buyerSlot': 0, 'buyerName': 'BERT', 'price': 9, 'item': {'name': 'Pit', 'item': '01190200', 'count': 1, 'grind': 7}}]; mongo({'update': 'SHOPKEEP', 'updates': [{'q': {'_id': d['_id']}, 'u': {'$set': {'shop': s}}}], '$db': DB + '-Mags'})
    else: a = load(OWNER); a['Characters'][0]['Shop']['Sales'] = [{'No': 78, 'Buyer': BERT, 'BuyerSlot': 0, 'BuyerName': 'BERT', 'Price': 9, 'Item': {'Id': 0, 'Code': 0x01190200, 'Count': 1, 'Type': 1, 'Grind': 7, 'Name': 'Pit', 'Technics': []}}]; store(OWNER, a)
    has = lambda: [(e[0], e[1][2]) for e in kept().get(('db %s bag' if DB else 'file %s bag') % BERT, []) if e[0] in KNOWN]; before = has(); up(ON); Player(BERT).close(); down(); up(ON); Player(BERT).close(); down(); now_ = has()
    check('sale: the buyer comes after the switch and has the Pit once, by AOTI\'s number, grind 7', sorted(now_) == sorted(before + [(0x011A0000, 7)]), before, now_); check('   the seller\'s note is gone', not any(e[1] and 'GONE' not in e for k, v in kept().items() if k.endswith(' sales') and ('SHOPKEEP' in k or OWNER in k) for e in v), [v for k, v in kept().items() if k.endswith(' sales')][:1])
    # the server lost its save; the copy from before the switch comes in
    if DB: mongo({'delete': 'PSU', 'deletes': [{'q': {'_id': OWNER}, 'limit': 1}], '$db': DB})
    os.remove(path(OWNER)); up(ON); q = urllib.request.Request('http://127.0.0.1:%d/psu/save-copy' % PORT, data=json.dumps({'copies': mine}).encode(), method='POST'); urllib.request.urlopen(q, timeout=20).read(); o = Player(OWNER); time.sleep(1); o.close(); down()
    bag = things(kept())[('db %s bag' if DB else 'file %s bag') % OWNER]; check('copy: the save is back from it, its %d mags by AOTI\'s number' % len(bag), bag == want[('db %s bag' if DB else 'file %s bag') % OWNER], bag[:2], want[('db %s bag' if DB else 'file %s bag') % OWNER][:2])
    print('maglossbot: all %d checks passed%s' % (checks, ' on MongoDB' if DB else ''))
try: main()
finally:
    server.kill()
    if DB: drop()
    if 'KEEP_WORK' not in os.environ: shutil.rmtree(WORK, ignore_errors=True)
