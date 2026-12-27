"""What the server can't name is kept (added 2026-12-26). keep.sh starts the same practice server three times: with dev/Imported Items.json, without it, with it again; this bot plays each part.
usage: keepbot.py <account> <host> <rows file> 1|2|3"""
import os,sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/storagebot.py', encoding='utf-8').read(); STEP = sys.argv[-1]; __file__ = HERE_ + '/storagebot.py'
body = s_[:s_.index("A = make(1, L);")]; body = body.replace("imp = [r for r in json.load(open(os.environ['PSU_TEST_IMPORTED'], encoding='utf-8-sig'))", "imp = [r for r in json.load(open(os.environ['PSU_TEST_LIST'], encoding='utf-8-sig'))"); src_ = s_[s_.index("def mag(kind"):s_.index("want = []")]; exec(compile(body, 'storagebot', 'exec'))
L.sort(key=lambda x: (x[3] == 'Delpi', x[3] not in ('Phantom Line', 'Lunga Egg')))      # these two no shop or drop list names: they must be in the bag
DB = os.environ.get('PSU_TEST_DB', ''); NOTE = os.environ['PSU_TEST_NOTE']; mg = DR.Mongo('127.0.0.1', 49709) if DB else None; db = DB + '-Mags'
exec(compile(src_, 'storagebot', 'exec'))
def rows(): return [(c, d) for c in mg.collections(db) for d in mg.find(db, c) if any(isinstance(v, list) for v in d.values())]
held = lambda a: {'%08x' % x['Code'] for x in a['Items']}; IMP = ['%08x' % x[1] for x in L if x[3] != 'Delpi']; half = len(IMP) // 2; BAG, PUT = IMP[:half], IMP[half:]
def go(P): P.say('/colony'); P.until('021B'); P.arrive(); time.sleep(3.8)
if STEP == '1':
    A = make(1, L); json.dump(A.xuid, open(NOTE, 'w')); A.g.close(); time.sleep(4); login(A, False)
    if DB:
        for i, code, _, name in L[half:-1]: mag(0, code, i); time.sleep(.2)
        c, d = next((c, d) for c, d in rows()); k = next(k for k, v in d.items() if isinstance(v, list) and v and isinstance(v[0], dict) and 'count' in v[0]); mg.set(db, c, d['_id'], {k: list(d[k]) + [{'name': 'A Thing Nobody Knows', 'item': '0109ff00', 'count': 3, 'mark': 'mine'}]})
        ok('with the list: %d in the bag, %d in the storage, and one thing nobody knows' % (half, len(PUT)), set(BAG) <= held(A.account()) and set(PUT) <= set(stored()) and '0109ff00' in stored())
    else: ok('with the list: %d imported items in the bag' % len(IMP), set(IMP) <= held(A.account()))
else:
    A = Player(1); A.xuid = json.load(open(NOTE)); login(A, False); a = A.account(); mine = BAG if DB else IMP
    if STEP == '2':
        aside = {'%08x' % x['Code'] for x in a.get('Aside', [])}
        if DB: mag(0, int(N('01190700'), 16), 0x70F0); time.sleep(.4); mag(1, int(N('01190700'), 16), 0, n=1); time.sleep(.4)
        go(A); a = A.account(); aside = {'%08x' % x['Code'] for x in a.get('Aside', [])}
        ok('without the list: %d still in the bag (shops and drops name them), %d set aside in the save, none lost' % (len(set(mine) & held(a)), len(aside)), set(mine) <= held(a) | aside, [c for c in mine if c not in held(a) | aside])
        if DB: s = stored(); ok('   the storage was changed twice, and still has what the server cannot name', set(PUT) <= set(s) and '0109ff00' in s, [c for c in PUT + ['0109ff00'] if c not in s])
    else:
        go(A); a = A.account(); ok('with the list again: everything is back in the bag, nothing twice', set(mine) <= held(a) and not a.get('Aside') and len([x for x in a['Items'] if '%08x' % x['Code'] in mine]) == len(mine), (len(held(a) & set(mine)), len(a.get('Aside', []))))
        if DB:
            mag(0, 0x0f010000, 0, n=0); s = stored(); ok('   and in the storage; the unknown thing as it was, its own mark too', set(PUT) <= set(s) and s.count('0109ff00') == 1 and any(x.get('mark') == 'mine' for _, d in rows() for v in d.values() if isinstance(v, list) for x in v if isinstance(x, dict)), [c for c in PUT if c not in s])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
