"""tools/mag_types.py go and undo stopped at every file they change (added 2026-12-26): until the last one is in, the game folder counts as one without the types (server/Data/MagTypes.cs Settle looks for the two
type files in ga_ItemParam.nbl), go again finishes it, and undo gives every byte back. usage: python -X utf8 tools/mag_types_stop_test.py <game folder of a test, its patch and server knowing the types> <DATA folder in it> <release folder>"""
import hashlib, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mag_types as T, pc_items as P, unused_weapons as U      # noqa: E401, E402
GAME, DATA, REL = [os.path.abspath(a).replace('\\', '/') for a in sys.argv[1:4]]; real = os.replace; bad = 0
files = lambda: {os.path.join(d, f): hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest() for d in (DATA, GAME + '/dev', GAME + '/patches') for f in sorted(os.listdir(d)) if os.path.isfile(os.path.join(d, f)) and not f.endswith('.new')}
class Stopped(BaseException): pass
def ready(): b = open(DATA + '/ga_ItemParam.nbl', 'rb').read(); return all(n.encode() in b for n in T.STEMS.values())
def run(what, stop=None):
    """One call of the tool, stopped before its stop-th file gets its name; how many it changed."""
    n = [0]
    def replace(a, b):
        if stop is not None and n[0] == stop: raise Stopped()
        n[0] += 1; real(a, b)
    os.replace = replace; U.Game.first.clear(); sys.argv = ['mag_types.py', what, REL, '--data', DATA, '--game', GAME, '--held-checked']
    keep = sys.stdout; sys.stdout = open(os.devnull, 'w')
    try: T.main()
    except Stopped: pass
    finally: sys.stdout.close(); sys.stdout = keep; os.replace = real
    return n[0]
def check(what, ok):
    global bad
    bad += not ok; print(('ok   ' if ok else 'BAD  ') + what)
start = files(); all_ = run('go'); done = files(); check('go changes %d files; ready' % all_, ready() and done != start); back = run('undo'); check('undo: every byte as before', files() == start and not ready())
for k in range(all_):
    run('go', k); half = ready(); run('go'); whole = files() == done and ready()
    if k % 3 == 1: run('undo', k); inner = ready(); run('undo'); again = files() == start
    else: run('undo'); inner, again = False, files() == start
    check('go stopped after %d file(s): not counted as ready, go again finishes it, undo gives every byte back%s' % (k, ', also when it is stopped itself' if k % 3 == 1 else ''), not half and whole and again)
for k in range(1, back):
    run('go'); run('undo', k); r = ready(); run('undo'); check('undo stopped after %d file(s): not counted as ready, undo again finishes it' % k, not r and files() == start)
print('mag_types_stop_test:', 'all as they should be' if not bad else '%d wrong' % bad); sys.exit(bool(bad))
