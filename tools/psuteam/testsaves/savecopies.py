"""Every account of a copy of the real saves signed in once and saved, by the old order and by the new (added 2026-12-27): what is saved must be the same, and nothing lost against the copy.
usage: savecopies.py <exe folder> <first port> <copy: folder with accounts/ and PSU.json, PSU-Mags.json>. The copy is only read; practice databases PSUCopySaveA<port>, dropped at the end; prints numbers, no names."""
import json, os, shutil, socket, struct, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); import mission_drops, inspect
exec(inspect.getsource(mission_drops.bson).replace("        elif isinstance(v, dict):", "        elif isinstance(v, dict) and list(v) == ['$date']: out += b'\\x09' + name + struct.pack('<q', v['$date'])\n        elif isinstance(v, dict):"), mission_drops.__dict__)      # the copy keeps dates as unbson gives them
EXE, PORT, COPY = sys.argv[1], int(sys.argv[2]), sys.argv[3]; RUN = os.environ['PSU_RUN_W']; DB = 'PSUCopySaveA%d' % PORT; M = mission_drops.Mongo('127.0.0.1', 49709)
def drop(): [M.cmd(x['name'], {'dropDatabase': 1}) for x in M.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == DB or x['name'].startswith(DB + '-')]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'sixbot.py'), encoding='utf-8').read(); exec(src[src.index('def recv_exact'):src.index('def log_since')])
def bare(x):      # what changes at every sign-in
    if isinstance(x, dict): return {k: bare(v) for k, v in x.items() if k not in ('SaveNumber', 'LastLogin', 'saveNumber', 'lastLogin')}
    return [bare(v) for v in x] if isinstance(x, list) else x
ids = sorted(f[:-5] for f in os.listdir(COPY + '/accounts') if f.endswith('.json')); before = {i: json.load(open(COPY + '/accounts/%s.json' % i, encoding='utf-8-sig')) for i in ids}; out = {}
for threads in (1, 2):
    D = RUN + '/savecopies%d' % PORT; shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/game/dev'); drop(); shutil.copytree(COPY + '/accounts', D + '/accounts'); shutil.copy(os.environ['ITEMS'], D + '/game/dev/Imported Items.json')
    if os.path.isdir(COPY + '/deleted-accounts'): shutil.copytree(COPY + '/deleted-accounts', D + '/deleted-accounts')
    for name, suffix in (('PSU.json', ''), ('PSU-Mags.json', '-Mags')):
        for coll, docs in json.load(open(COPY + '/' + name, encoding='utf-8')).items():
            if suffix or coll == 'PSU':
                for i in range(0, len(docs), 50): M.insert(DB + suffix, coll, docs[i:i + 50])
    open(D + '/server.ini', 'w').write('mongo_uri = mongodb://127.0.0.1:49709\nmongo_db = %s\nmax_players = 12\ngame_dir = %s/game\napi_port = %d\npatch_port = %d\nlogin_port = %d\ngame_port = %d\nsave_threads = %d\n' % (DB, D, PORT, PORT + 1, PORT + 2, PORT + 3, threads))
    env = dict(os.environ, MELTY_NET_DIR=D); env.pop('PSU_MONGO', None); P = subprocess.Popen([EXE + '/PSUPrivateServer.exe', '--server'], env=env, cwd=D, stdout=open(D + '/o.txt', 'wb'), stderr=subprocess.STDOUT)
    try:
        for i in range(900):
            try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); break
            except OSError: time.sleep(.2)
        t0 = time.time()
        for x in ids:
            s = socket.create_connection(('127.0.0.1', PORT + 2), 9); s.settimeout(20); recv_packet(s); q = packet(2, 0x19, 100); q[0x2C:0x2C + 17] = ('X' + x).encode(); s.sendall(q); gid, key = struct.unpack('<II', recv_packet(s)[0x2C:0x34]); s.close()
            g = socket.create_connection(('127.0.0.1', PORT + 3), 9); g.settimeout(20); recv_packet(g); q = packet(2, 0x0D, 60); q[0x2C:0x34] = struct.pack('<II', gid, key); g.sendall(q); recv_packet(g)
            if before[x]['Characters']:
                g.sendall(packet(2, 0x0B, 52))
                while True:
                    if cmd(recv_packet(g)) == '0A0A': break
            g.close()
        time.sleep(15); files = {i: json.load(open(D + '/accounts/%s.json' % i, encoding='utf-8-sig')) for i in ids}; d = {i: M.cmd(DB, {'find': 'PSU', 'filter': {'_id': i}})['cursor']['firstBatch'] for i in ids}; d = {i: v[0] for i, v in d.items() if v}
        saved = sum(files[i].get('SaveNumber', 0) > before[i].get('SaveNumber', 0) for i in ids); wrong = [i for i in ids if i in d and d[i].get('saveNumber') != files[i].get('SaveNumber', 0)]; out[threads] = files, d
        print('threads %d: %d accounts signed in in %.0f s, %d saved anew; file and database differ in their number: %d; not in the database: %d' % (threads, len(ids), time.time() - t0, saved, len(wrong), len(ids) - len(d)))
        print('   ', [l.strip()[13:170] for l in open(D + '/server.log', encoding='utf-8', errors='replace') if 'WARN' in l][:3]); sys.stdout.flush()
    finally: P.kill(); P.wait(); shutil.rmtree(D, ignore_errors=True)
drop(); a, b = out[1], out[2]; f = [i for i in ids if bare(a[0][i]) != bare(b[0][i])]; g = [i for i in ids if bare(a[1].get(i)) != bare(b[1].get(i))]
def lost(i, new): return [k for x, y in zip(before[i]['Characters'], new[i]['Characters']) for k in ('Name', 'Meseta', 'Level', 'Exp') if x.get(k) != y.get(k)] or (len(before[i]['Characters']) != len(new[i]['Characters'])) or [1 for x, y in zip(before[i]['Characters'], new[i]['Characters']) if sorted((z['Id'], z['Count']) for z in x['Items']) != sorted((z['Id'], z['Count']) for z in y['Items'] if z['Id'] in {w['Id'] for w in x['Items']})]
l = [i for i in ids if lost(i, b[0])]; print('old order against new: %d files differ, %d database records differ; against the copy: %d accounts with another name, level, Meseta or an item missing' % (len(f), len(g), len(l)))
def first(x, y, at=''):
    if isinstance(x, dict) and isinstance(y, dict): return next((r for k in sorted(set(x) | set(y)) for r in [first(x.get(k), y.get(k), at + '.' + k)] if r), None)
    if isinstance(x, list) and isinstance(y, list) and len(x) == len(y): return next((r for n, (v, w) in enumerate(zip(x, y)) for r in [first(v, w, at + '[]')] if r), None)
    return None if x == y else at
print('    where:', sorted({first(bare(a[0][i]), bare(b[0][i])) for i in f} | {first(bare(a[1].get(i)), bare(b[1].get(i))) for i in g})[:8]); print('PASS' if not (f or g or l) else 'LOOK')
