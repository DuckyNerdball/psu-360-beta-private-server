"""A server with types 1 and left_hand 1 on game folders that have only some of the parts (added 2026-12-26): old or new item files, game patch and mag table, one after the other on the same saves. It takes AOTI's
numbers only when all three have them, else plays with today's, and every mag is there each time under the number that counts (server/Data/MagTypes.cs Settle).
usage: python tools/magfolderbot.py <exe with types 1, left_hand 1> <account json> <first of 4 free ports> <work folder> <folder with old, right and left: each ga_ItemParam.nbl, the two patch files, Imported Items.json> [--mongo <PSUCopy...>]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); FS = sys.argv.pop(5); sys.argv.insert(1, sys.argv[1]); sys.argv.insert(6, FS + '/old/Imported Items.json'); sys.argv += ['--many', '2']; t_ = open(os.path.join(HERE, 'magtypesbot.py'), encoding='utf-8').read(); __file__ = os.path.join(HERE, 'magtypesbot.py')
exec(compile(t_.split('\ndef main():')[0], 'magtypesbot', 'exec')); PATCH, TABLE = '534507E9 - PSU Private Server.patch.toml', '534507E9 - Item Manager mags.patch.toml'
def folder(files, patch, table):
    g = WORK + '/game'; [os.makedirs(g + '/' + d, exist_ok=True) for d in ('DATA', 'patches', 'dev')]; open(g + '/DATA/xf_PlyMotActDat.afs', 'w').write('x')
    shutil.copy('%s/%s/ga_ItemParam.nbl' % (FS, files), g + '/DATA/'); shutil.copy('%s/%s/%s' % (FS, patch, PATCH), g + '/patches/'); shutil.copy('%s/%s/%s' % (FS, table, TABLE), g + '/patches/'); shutil.copy('%s/%s/Imported Items.json' % (FS, table), g + '/dev/')
def sold():
    """Which of the mags' numbers the shops, by the server's own list of all items, sell."""
    s = json.load(open(WORK + '/game/dev/All Items.json', encoding='utf-8-sig')); s = s if isinstance(s, list) else s.get('items', s); return {int(i['item'], 16) for i in s if int(i['item'], 16) in KNOWN and any('Shop' in str(u) for u in (i.get('usedIn') or i.get('where') or []))}
def hold_file(name, seconds):
    """Another program holds a file for so long, shared with nobody."""
    import ctypes; k = ctypes.WinDLL('kernel32', use_last_error=True); k.CreateFileW.restype = ctypes.c_void_p; h = k.CreateFileW(ctypes.c_wchar_p(os.path.abspath(name)), 0x80000000, 0, None, 3, 0x80, None)
    assert h not in (None, ctypes.c_void_p(-1).value), 'could not hold ' + name; threading.Timer(seconds, lambda: k.CloseHandle(ctypes.c_void_p(h))).start()
CASES = [('old', 'old', 'old', 0), ('old', 'left', 'old', 0), ('left', 'old', 'left', 0), ('left', 'left', 'old', 0), ('left', 'right', 'left', 0), ('left', 'left', 'left', 2), ('right', 'left', 'right', 1), ('old', 'left', 'left', 0), ('left', 'left', 'left', 2), ('old', 'old', 'old', 0)]
try:
    free(); seed_mags(); a = load(OWNER); c = a['Characters'][0]; c['MagStored'] = [dict(i, Id=0) for i in c['Items'][12:29]]; c['Items'] = c['Items'][:12] + c['Items'][29:]; store(OWNER, a); folder('old', 'old', 'old')
    if DB: warm()
    first = None
    for files, patch, table, want in CASES:
        folder(files, patch, table); server.start(); time.sleep(.5); o = Player(OWNER); bag, _ = o.wait('0A0A', 0); o.go(OWNER); stock, _ = o.lists(); o.close(); shops_ = sold(); time.sleep(settle); server.kill(); s = {k: v for k, v in kept().items() if not k.startswith('db offered')}
        flat = lambda st: {k: sorted(repr((BACK.get(e[0], e[0]), e[1])) for e in v) for k, v in st.items()}; first = first or flat(s); numbers = {e[0] for v in s.values() for e in v if e[0] in KNOWN}; good = BACK if want else TO; warn = [l[13:200] for l in open(WORK + '/server.log', encoding='utf-8', errors='replace').read().split('\n') if 'WARN mags' in l]
        check('files %s, patch %s, table %s: %s, %d mags' % (files, patch, table, ('today\'s numbers', 'AOTI\'s, right hand', 'AOTI\'s, left hand')[want], mags_in(s)), numbers <= set(good) and flat(s) == first and {e[0] for e in stock if e[0] in KNOWN} <= set(good) and shops_ and shops_ <= set(good) and all(struct.pack('>I', e[0]) in bag for e in s[('db %s bag' if DB else 'file %s bag') % OWNER] if e[0] in KNOWN) and bool(warn) == (want != 2),
              [hex(n) for n in numbers][:3], [hex(n) for n in shops_][:3], warn, {k: 1 for k in first if flat(s).get(k) != first[k]}); print('       ' + (warn[0] if warn else 'ready'))
    for name, seconds, want in (('DATA/ga_ItemParam.nbl', 5, 1), ('patches/' + PATCH, 5, 1), ('patches/' + TABLE, 5, 1), ('DATA/ga_ItemParam.nbl', 25, 0)):
        folder('left', 'left', 'left'); hold_file(WORK + '/game/' + name, seconds); server.start(); p = Player(OWNER); time.sleep(1); p.close(); time.sleep(max(settle, seconds - 12)); server.kill(); s = {k: v for k, v in kept().items() if not k.startswith('db offered')}; numbers = {e[0] for v in s.values() for e in v if e[0] in KNOWN}; warn = [l[13:220] for l in open(WORK + '/server.log', encoding='utf-8', errors='replace').read().split('\n') if 'WARN mags' in l]
        check('%s held for %d s at the start: %s, %d mags' % (name, seconds, ('today\'s numbers for this run', 'waited for, AOTI\'s numbers')[want], mags_in(s)), flat(s) == first and numbers <= set(BACK if want else TO) and bool(warn) == (not want), warn, [hex(n) for n in numbers][:2]); print('       ' + (warn[0] if warn else 'ready'))
    print('magfolderbot: all %d checks passed%s' % (checks, ' on MongoDB' if DB else ''))
finally:
    server.kill()
    if DB: drop()
    if 'KEEP_WORK' not in os.environ: shutil.rmtree(WORK, ignore_errors=True)
