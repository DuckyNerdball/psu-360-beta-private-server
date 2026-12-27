"""tools/pspi_technics.py (or tools/pspi_bullets.py, by the folder given) beside the other tools that write the same files, in every order, on a practice copy (added 2026-12-26).
usage: python -X utf8 tools/pspi_technics_order_test.py <the technics' folder> <practice copy of DATA, all the others in, the technics not> <tool,tool...>
For each other tool: out while the technics are in, and in after them; then the technics out must leave the bytes, or at least the same said, as without them."""
import json, os, shutil, sys
ME, DATA, WHICH = os.path.abspath(sys.argv[1]).replace('\\', '/'), os.path.abspath(sys.argv[2]).replace('\\', '/'), sys.argv[3].split(',')
FLAGS = sys.argv[4:]; sys.argv = [sys.argv[0], ME, DATA, 'nothing']; HERE = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(HERE, 'pspi_arts_test.py'), encoding='utf-8').read(); exec(compile(s[:s.index('def means(')], 'pspi_arts_test', 'exec'))
BULLETS = os.path.exists(os.path.join(ME, 'bullets.json'))
import pspi_technics as Z0      # noqa: E402
Z = __import__('pspi_bullets') if BULLETS else Z0
U_LANGS = U.LANGS; T['arts'] = ('pspi_arts.py', [last('pspiarts')]); T['mags'] = ('mag_types.py', [last('aotimags'), '--held-checked']); T['technics'] = ('pspi_bullets.py' if BULLETS else 'pspi_technics.py', [ME]); T['their-technics'] = ('pspi_technics.py', [last('pspitechnics')]); bad = 0
arts_ = json.load(open(os.path.join(T['arts'][1][0], 'arts.json'), encoding='utf-8'))
def means(folder):
    """all the files say; the effect archives in itemTechList by name, since their numbers depend on who came first"""
    g = Z0.Game(folder); o = Z.others(g, Z.wanted(ME)); names = [Z0.C.afs_name(n) for n in g.tech_names]; w = lambda x: (names[int(x[:4], 16)] + x[4:] if int(x[:4], 16) < len(names) else x) if isinstance(x, str) and len(x) == 8 else x
    o['tech list'] = [w(x.hex() if isinstance(x, (bytes, bytearray)) else x) for x in o['tech list']]; return o
for x in WHICH:
    tag = '-' + x; DATA_ = DATA + tag
    for name, a, b in (('%s out while the technics are in' % x, ['go technics', 'undo ' + x, 'check technics', 'undo technics'], ['undo ' + x]), ('%s in after the technics' % x, ['undo ' + x, 'go technics', 'go ' + x, 'check technics', 'check ' + x, 'undo technics', 'check ' + x], ['undo ' + x, 'go ' + x])):
        p, q = run(a, DATA_ + 'a'), run(b, DATA_ + 'b'); d = [n for n in p if p[n] != q.get(n)]; anew = []
        if d:      # U.same tells what differs; rows of filler may be new on one side
            m, n = means(DATA_ + 'a'), means(DATA_ + 'b'); one, two = U.same(m, n), U.same(n, m)
            stay = [k for k in set(m['effects']) - set(n['effects']) if k.startswith('eff_psp_skill_')]      # the arts' undo leaves an effect archive in its place, unused, when the technics' stand behind it, and says so
            if x == 'used':      # its undo leaves its three groups of board texts (list 2, 37 on) when others' stand behind them
                own = [(l, q) for l in U_LANGS for q in set(m['texts ' + l]) - set(n['texts ' + l]) if q[0] == 2 and q[1] >= 37]; [m['texts ' + l].pop(q) for l, q in own]; print('     board texts that stay:', len(own)); one, two = U.same(m, n), U.same(n, m)
            if x == 'arts' and len(a) > 5:      # put in behind the technics their effect archives have other numbers in the list, and so the skills' rows that name them; the last 'check arts' has read all of it
                for o in arts_: [d_.pop('skill %d %d' % (o['family'], o['kind']), None) for d_ in (m, n)]
                one, two = U.same(m, n), U.same(n, m)
            if stay: print('     stay in place, unused:', len(stay)); [m['effects'].pop(k) for k in stay]; one, two = U.same(m, n), U.same(n, m)
            if not one or not two: anew, d = d, []
            else: print('    ', one[:6], '|', two[:6])
        bad += bool(d); print('ok ' if not d else 'BAD', name, d, '(they say the same, written anew: %s)' % ', '.join(anew) if anew else '', flush=True)
        if d and '--keep' in FLAGS: raise SystemExit('kept')
    for t in 'ab': shutil.rmtree(DATA_ + t, ignore_errors=True)
print('ALL PASS' if not bad else '%d BAD' % bad)
