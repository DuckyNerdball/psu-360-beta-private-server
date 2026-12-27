"""tools/pspi_arts.py beside the other tools that write the same files, in every order, on a practice copy (added 2026-12-26).
usage: python -X utf8 tools/pspi_arts_test.py <the arts' folder> <practice copy of DATA with all of them in, but not the arts> [tool,tool...]      each line: two ways to the same end must give the same bytes"""
import hashlib, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pspi_arts as G, unused_weapons as U      # noqa: E401, E402, E702
HERE = os.path.dirname(os.path.abspath(__file__)); ARTS, DATA = (os.path.abspath(a).replace('\\', '/') for a in sys.argv[1:3]); R = 'E:/PSU backups/'
last = lambda n: R + n + '-release/' + sorted(os.listdir(R + n + '-release'))[-1]
T = {'aoti': ('aoti_weapons.py', [last('aotiweapons'), '--held-checked']), 'arts': ('pspi_arts.py', [ARTS]), 'yak': ('yak_maga.py', []), 'weapons': ('unused_weapons.py', [last('unusedweapons'), '--held-checked']), 'braver': ('new_class.py', []),
     'boards': ('aoti_boards.py', [last('aotiboards')]), 'used': ('used_items.py', [last('useditems')])}


def run(steps, to):
    shutil.rmtree(to, ignore_errors=True); shutil.copytree(DATA, to)
    for s in steps:
        what, tool = s.split(); f, a = T[tool]; a = [x for x in a if x != '--held-checked' or what == 'undo']
        q = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, f), what, *a, '--data', to] + ([] if tool in ('yak', 'braver') else ['--all']), capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PSU_DATA': to})
        if q.returncode: raise SystemExit('%s of %s: %s' % (s, steps, (q.stdout + q.stderr)[-900:]))
    return {n: hashlib.sha256(open(os.path.join(to, n), 'rb').read()).hexdigest() for n in sorted(os.listdir(to)) if n.endswith(('.nbl', '.afs'))}


def means(folder):
    """Everything the files say, read whole, the arts' own places too."""
    g = G.Game(folder); WANT = G.wanted(ARTS); return {**G.others(g, WANT), 'arts': [repr(g.skill(o)) + repr([g.text(l, o['code']) for l in U.LANGS] + [g.explain(l, o['code']) for l in U.LANGS] + [g.common.get(o['code'])]) for o in WANT]}


bad = 0; first = sys.argv[3].split(',')[0] if len(sys.argv) > 3 else 'yak'
for x in sys.argv[3].split(',') if len(sys.argv) > 3 else ['yak', 'weapons', 'aoti', 'braver', 'boards', 'used']:
    for name, a, b in [('undo of the arts gives the bytes back', ['go arts', 'undo arts'], []), ('%s out while the arts are in' % x, ['go arts', 'undo ' + x, 'undo arts'], ['undo ' + x]),
                       ('%s in after the arts' % x, ['undo ' + x, 'go arts', 'go ' + x, 'undo arts'], ['undo ' + x, 'go ' + x]), ('%s out and in again, arts stay' % x, ['go arts', 'undo ' + x, 'go ' + x, 'check arts', 'check ' + x], None)][(x != first):]:
        p = run(a, DATA + '-a'); q = run(b, DATA + '-b') if b is not None else p; d = [n for n in p if p[n] != q.get(n)]; anew = []
        if d and not U.same(means(DATA + '-a'), means(DATA + '-b')) and not U.same(means(DATA + '-b'), means(DATA + '-a')): anew, d = d, []
        bad += bool(d)
        print('ok ' if not d else 'BAD', name, d, '(they say the same, written anew: %s)' % ', '.join(anew) if anew else '', flush=True)
for t in ('-a', '-b'): shutil.rmtree(DATA + t, ignore_errors=True)
print('ALL PASS' if not bad else '%d BAD' % bad)
