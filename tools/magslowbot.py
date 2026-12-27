"""MongoDB answers too late, or goes away, just while the server turns the mags' numbers (added 2026-12-27; server/Data/MagTypes.cs TurnMagDatabases): the server has to go on with MongoDB, every mag has to be there under
the number that counts, and the next start has to finish what is left. A small proxy stands between the server and the test database and holds back one answer.
usage: python tools/magslowbot.py <exe with types 0> <exe with types 1> <account json> <first of 5 free ports> <work folder> <Imported Items.json with both numbers> --mongo <PSUCopy...>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv += ['--many', '40']; t_ = open(os.path.join(HERE, 'magtypesbot.py'), encoding='utf-8').read(); __file__ = os.path.join(HERE, 'magtypesbot.py')
exec(compile(t_.split('\ndef main():')[0], 'magtypesbot', 'exec')); setup = t_[t_.index("    free(); seed_mags()"):t_.index("    old = kept(); new = turned(old, TO)")]
hold = {'word': None, 'after': 0, 'seen': 0, 'done': False}; LATE = 7
def pump(a, b, ask, wait):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            if ask and hold['word'] and not hold['done'] and hold['word'] in d:
                hold['seen'] += 1
                if hold['seen'] > hold['after']: hold['done'] = True; wait.set()
            if not ask and wait.is_set(): wait.clear(); time.sleep(LATE)
            b.sendall(d)
    except OSError: pass
    for s in (a, b):
        try: s.close()
        except OSError: pass
def proxy():
    l = socket.socket(); l.bind(('127.0.0.1', PORT + 4)); l.listen(64)
    while True:
        c, _ = l.accept(); m = socket.create_connection(('127.0.0.1', MONGO)); w = threading.Event()
        for x in ((c, m, True, w), (m, c, False, w)): threading.Thread(target=pump, args=x, daemon=True).start()
def start_through(exe):
    """The server up with the proxy as its database, and down again; the log of that start."""
    ini = open(WORK + '/server.ini').read(); open(WORK + '/server.ini', 'w').write(ini.replace(':%d\n' % MONGO, ':%d\n' % (PORT + 4), 1)); p = subprocess.Popen([exe, '--server'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, MELTY_NET_DIR=os.path.abspath(WORK)))
    for _ in range(600):
        try: socket.create_connection(('127.0.0.1', PORT + 3), 1).close(); break
        except OSError: time.sleep(.2)
    time.sleep(1); p.kill(); p.wait(60); return open(WORK + '/server.log', encoding='utf-8', errors='replace').read()
def main():
    exec(compile('def fill():\n    global EXE\n' + setup, 'setup', 'exec'), globals()); fill(); threading.Thread(target=proxy, daemon=True).start(); old = kept(); new = turned(old, TO); print('    %d mags in %d places' % (mags_in(old), len(old)))
    for what, word, after in (('the first question of all', b'Switches\0', 0), ('a write to a player\'s mag', b'COPY7\0', 1), ('a shop\'s list', b'-Shops\0', 5)):
        for exe, want, there in ((ON, new, TO), (OFF, old, BACK)):
            hold.update(word=word, after=after, seen=0, done=False); log = start_through(exe); s = kept(); left = sum(e[0] in there for v in s.values() for e in v); same = {k: sorted(map(str, [(there.get(e[0], e[0]),) + e[1:] for e in v])) for k, v in s.items()} == {k: sorted(map(str, v)) for k, v in want.items()}
            check('%s answered %d s late (types %d): the server stays with MongoDB, no mag lost, %d not turned yet' % (what, LATE, exe == ON, left), hold['done'] and 'player data: json files' not in log and same and 'the next start goes on' in log, hold, [l[13:200] for l in log.split('\n') if 'json files' in l or 'WARN' in l][:3], same)
            hold.update(word=None); run(exe); compare('   the next start finishes it', kept(), want)
    print('magslowbot: all %d checks passed' % checks)
try: main()
finally:
    server.kill(); drop()
    if 'KEEP_WORK' not in os.environ: shutil.rmtree(WORK, ignore_errors=True)
