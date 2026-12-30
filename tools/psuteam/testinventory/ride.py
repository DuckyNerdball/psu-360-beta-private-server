"""See ride.sh. The players are ridergunbot.py's, up to where its own cases begin."""
import os, sys, hashlib, hmac, uuid, urllib.request
MINE = os.path.dirname(os.path.abspath(__file__)); __file__ = os.path.join(MINE, '..', '..', 'ridergunbot.py'); code = open(__file__, encoding='utf-8').read(); exec(code[:code.index('if HANDS:')])
D = os.environ['MELTY_NET_DIR']
def ask(**q):
    q = json.dumps(q); at = '%d %s' % (621355968000000000 + int(time.time() * 1e7), uuid.uuid4().hex); own = hmac.new(open(D + '/save-key.bin', 'rb').read(), b'inventory manager', hashlib.sha256).digest(); body = json.dumps({'ask': q, 'at': at, 'proof': base64.b64encode(hmac.new(own, (q + '\n' + at).encode(), hashlib.sha256).digest()).decode()}).encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s/psu/inventory' % os.environ['PSU_API_PORT'], body), timeout=60).read())
who = next(d['_id'] for d in mg.find(DB, 'PSU') for c in d['characters'] if c['name'] == 'PARTYA')
def gun(): return [x for x in ask(what='look', xuid=who, slot=0)['rows'] if x['name'] == 'Handgun']
def delete(): x = gun()[0]; return ask(what='delete', xuid=who, slot=0, picks=[dict({k: x[k] for k in ('where', 'key', 'code', 'name', 'mark')}, delete=1)], reason='', go=True)
A.ride(LA, 0xEF0); time.sleep(1); A.drive(0xEF0, X + 5, Y, Z); had = gun(); ok('a handgun in the hand, on the board', had and had[0]['use'] == 'in the hand', had); t = time.time(); r = delete(); ok('it is not deleted, with the reason, after %.0f s' % (time.time() - t), not r['ok'] and 'vehicle' in r['text'], r); l = gun(); ok('and it was not put away either', l == had, l)
A.ride(LA, 0xEF0, 1); time.sleep(1); r = delete(); ok('off the board: it goes', r['ok'] and not gun(), r); shoot(A, LA); A.new(); ok('and the empty hand in the mission is harmless', not A.gone); print('PASS' if not bad else 'FAIL'); sys.exit(bool(bad))
