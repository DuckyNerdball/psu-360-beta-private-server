"""A filled mag and a MongoDB that isn't as the server left it (added 2026-12-26: at 'gone' and 'files' the server ended when the storage was opened). magdb.sh starts the server for each case; the bot counts
every item of the bag, the storage and what is set aside. usage: magdb.py <account> <host> <rows file> fill|gone|empty|files|due|dueodd|away  |  magdb.py prepare <case> <db> <data folder>  |  magdb.py relay <port> <flag file>"""
import collections, glob, json, os, re, socket, sys, threading, time
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); ODD = {'name': 'A Thing Nobody Knows', 'item': '0109ff00', 'count': 3, 'mark': 'mine'}
if sys.argv[1] == 'relay':      # between the server and MongoDB; while the flag file is there, MongoDB is away
    S = socket.socket(); S.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); S.bind(('127.0.0.1', int(sys.argv[2]))); S.listen(50); live = []
    def pump(a, b):
        try:
            while True:
                d = a.recv(65536)
                if not d: break
                b.sendall(d)
        except OSError: pass
        for x in (a, b):
            try: x.close()
            except OSError: pass
    def watch():
        while True:
            if os.path.exists(sys.argv[3]):
                while live:
                    x = live.pop()
                    try: x.shutdown(2)
                    except OSError: pass
            time.sleep(.05)
    threading.Thread(target=watch, daemon=True).start()
    while True:
        c, _ = S.accept()
        if os.path.exists(sys.argv[3]): c.close(); continue
        m = socket.create_connection(('127.0.0.1', 49709)); live += [c, m]; [threading.Thread(target=pump, args=q, daemon=True).start() for q in ((c, m), (m, c))]
sys.path.insert(0, HERE_ + '/../..'); import mission_drops as DR
if sys.argv[1] == 'prepare':
    case, db, data = sys.argv[2:5]; assert db.startswith('PSUCopy'); m = DR.Mongo('127.0.0.1', 49709); names = [x['name'] for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases']]; M = db + '-Mags'
    if case == 'gone':      # this mag's document only; another's stays
        m.cmd(M, {'insert': 'Somebody Else', 'documents': [{'_id': 'mag', 'owner': 'nobody 0', 'storage': [{'name': 'Saber', 'item': '01090000', 'count': 1}]}]}); [m.cmd(M, {'drop': c}) for c in m.collections(M) if c.startswith('SIX')]
    if case == 'empty': m.cmd(M, {'dropDatabase': 1})
    if case == 'files': [m.cmd(x, {'dropDatabase': 1}) for x in names if x == db or x.startswith(db + '-')]
    if case in ('due', 'dueodd'):      # the save is newer than the document: MagDue, one more item in the save than in the document
        p = data + '/accounts/' + json.load(open(data + '/who.json')) + '.json'; s = open(p, encoding='utf-8-sig').read(); assert s.count('"MagDue":false'); s = s.replace('"MagDue":false', '"MagDue":true'); s = re.sub(r'"SaveNumber":(\d+)', lambda x: '"SaveNumber":%d' % (int(x[1]) + 100), s); open(p, 'w', encoding='utf-8').write(s)
        for c in m.collections(M):
            for x in m.find(M, c):
                for k, v in x.items():
                    if c.startswith('SIX') and isinstance(v, list) and v and isinstance(v[0], dict) and 'count' in v[0]: m.set(M, c, x['_id'], {k: v[:-1] + ([ODD] if case == 'dueodd' else [])}); print('   document: %d of %d entries left%s' % (len(v) - 1, len(v), ', and one nobody knows' if case == 'dueodd' else ''))
    sys.exit()
CASE = sys.argv[4]; s_ = open(HERE_ + '/storagebot.py', encoding='utf-8').read(); src_ = s_[s_.index('def mag(kind'):s_.index('want = []')]; __file__ = HERE_ + '/storagebot.py'
exec(compile(s_[:s_.index('A = make(1, L);')], 'storagebot', 'exec')); exec(compile(src_, 'storagebot', 'exec')); NOTE = os.environ['PSU_TEST_NOTE']; FLAG = os.environ['PSU_TEST_AWAY']; mg = DR.Mongo('127.0.0.1', 49709); db = os.environ['PSU_TEST_DB'] + '-Mags'
def docs(): return [x for c in mg.collections(db) if c.startswith('SIX') for d in mg.find(db, c) for v in d.values() if isinstance(v, list) for x in v if isinstance(x, dict) and 'item' in x and 'count' in x]
def count():
    n = collections.Counter(); a = A.account()
    for x in a['Items'] + a.get('Aside', []): n['%08x' % x['Code']] += x['Count']
    for x in docs(): n[x['item'].lower()] += int(x['count'])
    return n
def settled(want, wait=45):      # the save comes seconds later, a MongoDB that was away is asked again after a while
    end = time.time() + wait; n = count()
    while n != want and time.time() < end: time.sleep(1); n = count()
    return n
def more(a, b): return {k: (a[k], b[k]) for k in set(a) | set(b) if a[k] != b[k]}
if CASE == 'fill':
    A = make(1, L); json.dump(A.xuid, open(NOTE, 'w')); A.g.close(); time.sleep(4); login(A, False); before = count(); mag(0x16, n=0)
    for i, code, _, _ in L[:-1]: mag(0, code, i); time.sleep(.2)
    n = settled(before); ok('%d items put into the mag; bag and mag %d before, %d after' % (len(L) - 1, sum(before.values()), sum(n.values())), n == before and len(docs()) == len(L) - 1, more(before, n)); json.dump(n, open(NOTE + '.count', 'w'))
else:
    before = collections.Counter(json.load(open(NOTE + '.count'))); before.pop(ODD['item'], 0); A = Player(1); A.xuid = json.load(open(NOTE)); login(A, False)
    if CASE == 'dueodd': before[ODD['item']] = 3
    mag(0x16, n=0); A.drain(.5)
    if CASE == 'away':
        open(FLAG, 'w').close(); time.sleep(1); spare = next(x for x in A.account()['Items'] if '%08x' % x['Code'] == N('01190700')); mag(0, int(N('01190700'), 16), spare['Id']); mag(1, int(docs()[0]['item'], 16), 0, n=1); time.sleep(4); os.remove(FLAG); time.sleep(8); mag(0x16, n=0); A.drain(.5)
    n = settled(before); lives = True
    try: A.g.close(); time.sleep(4); login(A, False); mag(0x16, n=0); A.drain(.5)
    except Exception as e: lives = repr(e)
    n = settled(n, 12); say = {'gone': 'no document of this mag', 'empty': 'the mags\' database empty', 'files': 'from files to MongoDB', 'due': 'changes MongoDB missed', 'dueodd': 'the same, with an entry nobody knows', 'away': 'MongoDB away and back, one put in and one taken out meanwhile'}[CASE]
    ok('%s: %d items before, %d after, %d entries in the document; the server lives' % (say, sum(before.values()), sum(n.values()), len(docs())), lives is True and n == before and len(docs()) >= len(L) - 1 and (CASE != 'dueodd' or any(x.get('mark') == 'mine' for x in docs())), (lives, more(before, n))); n.pop(ODD['item'], 0); json.dump(n, open(NOTE + '.count', 'w'))
