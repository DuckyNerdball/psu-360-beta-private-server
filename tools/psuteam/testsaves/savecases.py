"""The background saves in the moments that are not a plain kill (added 2026-12-27); savekill.py's server, database in between and twelve players. usage: savecases.py <exe folder> <account json> <first port> <threads> <case> [seconds]
stop: the launcher asks the server to stop while MongoDB is slow or away, and closes it after StopWaitSeconds.  delete: an account and a character are deleted while its last save still waits.  disk: a file that can't be written, with
MongoDB there and away.  order: no save number ever goes back, in the files and the database, and no file is behind the database.  twice: the same server started a second time; two servers with one database.  hour: MongoDB away for
<seconds> with twelve players: the server's memory, and everything there when it is back.  rush: everybody buys at once.  back: the old order, the new and an older server (OLDEXE=its folder) in turn on one save folder."""
import sys; ARGS = sys.argv[:]; CASE = ARGS[5]; SECONDS = float(ARGS[6]) if len(ARGS) > 6 else 40; sys.argv = ARGS[:5] + ['1']
import os; F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'savekill.py'); __file__ = F; HEAD = open(F, encoding='utf-8').read(); exec(compile(HEAD[:HEAD.index("bad, runs, late = 0, 0, []")], F, 'exec')); exec(compile(re.search(r'^def account\(b\):.*?(?=^everyone)', HEAD, re.S | re.M).group(0), F, 'exec'))
import urllib.request
bad = 0
def check(ok, what):
    global bad; bad += not ok; print(('ok   ' if ok else 'BAD  ') + what); sys.stdout.flush()
def post(path, body=None):
    q = urllib.request.Request('http://127.0.0.1:%d/%s' % (PORT, path), json.dumps(body or {}).encode(), {'Content-Type': 'application/json'}, method='POST'); return urllib.request.urlopen(q, timeout=200).read().decode()
def shop_on(some=None):
    ts = []
    for b in some or bots: b.told = [(time.time(), b.meseta)]; b.asked = 0; b.stop = False; b.error = None; ts.append(threading.Thread(target=b.shopping, daemon=True)); ts[-1].start()
    return ts
def shop_off(ts, some=None):
    for b in some or bots: b.stop = True
    [x.join(90) for x in ts]
def again(what, killed=0):
    """Everyone signs in again: nobody may be behind what their game was told of."""
    start(); everyone(go_in); everyone(colony); everyone(at_counter); got = [account(b) for b in bots]
    late = [(b.n, g, round(killed - b.told[-g][0], 3)) for b, g in zip(bots, got) if g and g > 0]      # killed: when, for a server that had no time to write; the answer of the last moment may be missing then
    check(None not in got and all((killed or CASE == 'back') and (x[2] < .25 or not killed and x[1] == 1) for x in late), '%s: at the next login nobody is behind%s (%s)' % (what, ' but by the last moment' if late else '', late or got))
LONGEST = [0, '']      # how long a file could not be read, and why (added 2026-12-27): under many test servers the disk stands still for a second at times
def file_of(b):
    t0 = time.time()
    for i in range(1000 if CASE == 'order' else 60):
        try:
            with open(D + '/accounts/%s.json' % b.xuid, encoding='utf-8-sig') as f: a = json.load(f); LONGEST[0] = max(LONGEST[0], time.time() - t0); return a['SaveNumber'], (a['Characters'] or [{'Meseta': None}])[0]['Meseta']
        except (OSError, ValueError) as e: LONGEST[1] = LONGEST[1] if time.time() - t0 < LONGEST[0] else repr(e)[:90]; time.sleep(.01)      # being swapped, or not there at all: None in the end
def in_db(b):
    x = mission_drops.Mongo('127.0.0.1', 49709).cmd(DB, {'find': 'PSU', 'filter': {'_id': b.xuid}})['cursor']['firstBatch']; return (x[0].get('saveNumber'), (x[0]['characters'] or [{'meseta': None}])[0]['meseta']) if x else None
def log(word): return [l.strip()[:230] for l in open(D + '/server.log', encoding='utf-8', errors='replace') if word in l and 'DBG' not in l]

everyone(at_counter)
if CASE == 'stop':
    for m in ('fast', 'slow', 'away'):
        ts = shop_on(); time.sleep(2); mode = m; time.sleep(6); t0 = time.time(); print('asked to stop with MongoDB %s: %s' % (m, post('psu/stop')))
        try: server.wait(6); how = 'ended by itself after %.1f s' % (time.time() - t0)
        except subprocess.TimeoutExpired: kill(); how = 'closed by the launcher after 6 s'
        at = lambda w: next((int(l[:2]) * 3600 + int(l[3:5]) * 60 + float(l[6:12]) for l in reversed(log(w))), None); a_, b_ = at('asked the server to stop'), at('every file written before stopping') or at('everything written before stopping'); [x.join(5) for x in ts]; mode = 'fast'; print('   ', how, '| every file on the disk', 'never' if b_ is None else '%.2f s after it was asked' % (b_ - a_), '|', ' | '.join(x[13:] for x in log('before stopping') + log('has everything') + log('turned down'))); again('stopped, MongoDB ' + m)
elif CASE == 'delete':
    for m in ('fast', 'slow', 'away'):
        b, c = bots[1], bots[2]; ts = shop_on(); time.sleep(2); mode = m; time.sleep(3)
        for x in (b, c): x.stop = True
        ts[1].join(60); ts[2].join(60); b.g.close(); c.g.close(); b.g = c.g = None; end = time.time() + 60
        for x, slot in ((b, None), (c, 0)):
            while True:
                t0 = time.time(); said = post('psu/account-delete', dict(xuid=x.xuid, **({} if slot is None else {'slot': slot})))
                if 'playing' not in said or time.time() > end: break
                time.sleep(.05)
            print('   MongoDB %s: %s (%.1f s)' % (m, said, time.time() - t0))
        gone = 'deleted' in said or 'gone' in said or 'character' in said; time.sleep(8); mode = 'fast'; time.sleep(8); f1, d1, f2, d2 = file_of(b), in_db(b), file_of(c), in_db(c)
        if m != 'away' or gone: check(f1 is None and d1 is None, 'MongoDB %s: the deleted account stays away (file %s, database %s)' % (m, f1, d1)); check(f2 and f2[1] is None and d2 and d2[1] is None, 'the deleted character too (file %s, database %s)' % (f2, d2))
        else: check(f1[1] == b.told[-1][1] and f2[1] == c.told[-1][1], 'MongoDB away: the deletion was refused, and the files have the last of both; MongoDB gets it at their next login, as before (file %s, database %s)' % (f1, d1))
        shop_off(ts); time.sleep(1); check(all(file_of(x)[1] == x.told[-1][1] for x in bots if x not in (b, c)), 'and the others have all they were told of'); bots = [x for x in bots if x not in (b, c)]      # the next round deletes two others
elif CASE == 'disk':
    b = bots[3]; stem = D + '/accounts/%s.json' % b.xuid
    def block():      # the save's own .tmp can't be made: what a full disk, a missing right or a program holding the file comes to
        for i in range(500):
            try: os.mkdir(stem + '.tmp'); return
            except OSError: time.sleep(.003)
    for m, back in (('fast', False), ('away', False), ('away', True)):
        ts = shop_on(); time.sleep(1); block(); mode = m; time.sleep(9); others = [x for x in bots if x is not b]
        if m == 'fast': shop_off(ts); time.sleep(5); f, d = file_of(b), in_db(b); check(d[1] == b.told[-1][1] and f[1] != d[1], 'the disk refuses one file: MongoDB has the save (%s), the file is the old one (%s)' % (d, f)); check(all(file_of(x)[1] == x.told[-1][1] for x in others), 'the other eleven files are up to date'); kill(); os.rmdir(stem + '.tmp')
        elif not back: shop_off(ts); mode = 'fast'; time.sleep(14); d = in_db(b); check(d[1] == b.told[-1][1], 'the disk and MongoDB both refused it: MongoDB has it when it is back (%s)' % (d,)); kill(); os.rmdir(stem + '.tmp')
        else: shop_off(ts); os.rmdir(stem + '.tmp'); time.sleep(5); f = file_of(b); check(f[1] == b.told[-1][1], 'both refused it: the file has it when the disk is back (%s)' % (f,)); kill()
        print('   ', ' | '.join(x[13:] for x in (log("couldn't be written") + log('could not write'))[-2:])); mode = 'fast'; again('after that')
elif CASE == 'order':
    seen_f, seen_d, back, behind, n = {}, {}, [], [], 0; ts = shop_on(); end = time.time() + SECONDS; turn_at = 0; m = mission_drops.Mongo('127.0.0.1', 49709)
    while time.time() < end:
        if time.time() > turn_at: mode = R.choice(('fast', 'fast', 'slow', 'away')); turn_at = time.time() + R.uniform(1, 8)
        for b in bots:
            x = m.cmd(DB, {'find': 'PSU', 'filter': {'_id': b.xuid}, 'projection': {'saveNumber': 1}})['cursor']['firstBatch']; d = x[0]['saveNumber'] if x else 0; f = file_of(b)[0]; n += 1
            if f < seen_f.get(b.n, 0): back.append(('file', b.n, seen_f[b.n], f))
            if d < seen_d.get(b.n, 0): back.append(('database', b.n, seen_d[b.n], d))
            if f < d: behind.append((b.n, f, d))
            seen_f[b.n], seen_d[b.n] = f, d
    mode = 'fast'; shop_off(ts); time.sleep(10); check(not back, '%d looks at file and database while they were written: no save number went back (%s)' % (n, back[:3])); check(not behind, 'no file was behind the database (%d times %s)' % (len(behind), behind[:2]))
    check(all(file_of(b) == in_db(b) and in_db(b)[1] == b.told[-1][1] for b in bots), 'at rest the file, the database and what the game was told are the same'); print('    errors', [b.error for b in bots if b.error]); print('    longest a file could not be read: %.2f s %s | %s' % (LONGEST[0], LONGEST[1], ' | '.join(x[13:90] for x in log('the disk took')[-3:])))
elif CASE == 'twice':
    ts = shop_on(); time.sleep(3); second = subprocess.Popen([os.path.join(EXE, 'PSUPrivateServer.exe'), '--server'], env=ENV, cwd=D, stdout=open(D + '/second.txt', 'wb'), stderr=subprocess.STDOUT)
    try: second.wait(25); how = 'ended by itself'
    except subprocess.TimeoutExpired: how = 'still runs after 25 s'
    print('    the same server started once more:', how, '|', open(D + '/second.txt', errors='replace').read()[-300:].replace('\n', ' ')); check(not any(b.error for b in bots), 'the players of the first play on (%s)' % [b.error for b in bots if b.error][:2]); t0 = time.time(); kill(); second.poll() is None and second.kill(); [x.join(5) for x in ts]; again('the same server twice, both ended', t0)
    D2 = D + '-b'; shutil.rmtree(D2, ignore_errors=True); shutil.copytree(D + '/game', D2 + '/game'); s = open(D + '/server.ini').read().replace(D.replace('\\', '/') + '/game', D2.replace('\\', '/') + '/game')
    for i in (0, 1, 2, 3): s = s.replace('= %d\n' % (PORT + i), '= %d\n' % (PORT + 10 + i))
    open(D2 + '/server.ini', 'w').write(s); second = subprocess.Popen([os.path.join(EXE, 'PSUPrivateServer.exe'), '--server'], env=dict(ENV, MELTY_NET_DIR=D2), cwd=D2, stdout=open(D2 + '/o.txt', 'wb'), stderr=subprocess.STDOUT); atexit.register(second.kill)
    for i in range(300):
        try: socket.create_connection(('127.0.0.1', PORT + 13), 1).close(); break
        except OSError: time.sleep(.2)
    half = bots[6:]; [b.g.close() for b in half]; time.sleep(7); os.environ.update(PSU_LOGIN_PORT=str(PORT + 12), PSU_GAME_PORT=str(PORT + 13)); gave = {b.n: b.meseta for b in half}
    for b in half: go_in(b); colony(b); at_counter(b)
    check(all(gave[b.n] == b.gave for b in half), 'six change over to a second server with the same database and find what they had'); ts = shop_on(); time.sleep(12); mode = 'slow'; time.sleep(6); mode = 'fast'; shop_off(ts); time.sleep(12)
    check(all(in_db(b)[1] == b.told[-1][1] for b in bots), 'both play at once, six and six: the database has the last of everyone (%s)' % [b.error for b in bots if b.error]); [b.g.close() for b in half]; time.sleep(5); os.environ.update(PSU_LOGIN_PORT=str(PORT + 2), PSU_GAME_PORT=str(PORT + 3)); gave = {b.n: b.meseta for b in half}
    for b in half: go_in(b); colony(b); at_counter(b)
    check(all(gave[b.n] == b.gave for b in half), 'the six go back to the first server and find what they had there (%s)' % [gave[b.n] - b.gave for b in half]); second.kill(); second.wait(); shutil.rmtree(D2, ignore_errors=True)
elif CASE == 'back':      # the way back: the same save folder and database under the new order, the old, the new, an older server (OLDEXE), the new
    NEW, ini = EXE, D + '/server.ini'; kill()
    for exe, threads, m, name in ((NEW, 2, 'away', 'the new order, killed with MongoDB away'), (NEW, 1, 'fast', 'save_threads = 1, stopped'), (NEW, 2, 'slow', 'the new order again, killed with MongoDB slow'), (os.environ['OLDEXE'], 0, 'fast', 'an older server, stopped'), (NEW, 2, 'slow', 'the new order after it, killed with MongoDB slow')):
        t = re.sub(r'save_threads = \d\n', '', open(ini).read()); open(ini, 'w').write(t + ('save_threads = %d\n' % threads if threads else '')); EXE = exe; again('started for "%s" on what was there' % name) if bots[0].told else (start(), everyone(go_in), everyone(colony), everyone(at_counter)); said = log('saves: ')[:1]
        ts = shop_on(); time.sleep(3); mode = m; time.sleep(5); kill_at = time.time()
        if threads == 2: kill(); [x.join(5) for x in ts]
        else: shop_off(ts); post('psu/stop'); server.wait(30)
        mode = 'fast'; print('     %s: %d answers | %s' % (name, sum(len(b.told) - 1 for b in bots), ' '.join(x[13:] for x in said)))
    again('at the end', kill_at)
elif CASE == 'rush':
    for b in bots: b.rand = type('NoPause', (), {'uniform': lambda *a: 0})()
    ts = shop_on(); time.sleep(SECONDS); shop_off(ts); check(not any(b.error for b in bots), '%d purchases and sales without a pause between them: nobody is thrown out (%s)' % (sum(len(b.told) for b in bots), [(b.name, b.error) for b in bots if b.error]))
elif CASE == 'hour':
    def memory():
        o = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-Process -Id %d).PrivateMemorySize64' % server.pid], capture_output=True, text=True).stdout.strip(); return int(o) / 1048576 if o else 0
    ts = shop_on(); time.sleep(60); base = memory(); mode = 'away'; end = time.time() + SECONDS; rows = []
    while time.time() < end: time.sleep(min(60, max(1, end - time.time()))); rows.append(memory())
    n = sum(len(b.told) for b in bots); print('    MongoDB away for %.0f minutes, %d actions of twelve players; the server\'s memory in MB: before %.0f; then %s' % (SECONDS / 60, n, base, ' '.join('%.0f' % x for x in rows[::max(1, len(rows) // 15)]))); check(not any(b.error for b in bots), 'everybody plays on (%s)' % [b.error for b in bots if b.error][:2])
    files = [file_of(b)[1] == b.told[-1][1] for b in bots]; shop_off(ts); t0 = time.time(); mode = 'fast'
    while time.time() < t0 + 60 and not all(in_db(b)[1] == b.told[-1][1] for b in bots): time.sleep(.2)
    check(all(in_db(b)[1] == b.told[-1][1] for b in bots), 'MongoDB back: it has everyone\'s last state after %.1f s' % (time.time() - t0)); time.sleep(4); check(all(file_of(b) == in_db(b) for b in bots), 'and the files the same')
    half = len(rows) // 2; rows and check(max(rows[half:]) < max(rows[:half] or [0]) * 1.25 + 20, 'the memory does not grow with the time')
kill(); print('%s %s threads %d' % ('PASS' if not bad else 'FAIL', CASE, THREADS)); sys.stdout.flush(); os.environ.get('KEEP') or shutil.rmtree(D, ignore_errors=True); drop(); os._exit(bad > 0)
