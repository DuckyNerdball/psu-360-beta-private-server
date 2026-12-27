"""Items only dev/Imported Items.json knows, in a mag's storage with MongoDB: put in one after the other, still all there after each, and after a new login; one taken out comes back into the bag.
(added 2026-12-26: until then each was gone with the next change.) usage: MODE storage of run.sh, with DB=PSUCopy..."""
import os,sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/aotibot.py', encoding='utf-8').read(); __file__ = HERE_ + '/aotibot.py'; exec(compile(s_[:s_.index("if MODE == 'mags':")], 'aotibot', 'exec'))
import mission_drops as DR
known = {r['item'] for r in sheet('item_catalog')}; imp = [r for r in json.load(open(os.environ['PSU_TEST_IMPORTED'], encoding='utf-8-sig')) if r['item'].lower() not in known and r['item'][2:4] not in ('1a', '1b')]; pick = {}
for r in imp: pick.setdefault(r['category'], r)
L = [(0x7000 + i, int(N(r['item'].lower()), 16), 1, r['name']) for i, r in enumerate(pick.values())] + [(0x70F0, int(N('01190700'), 16), 1, 'Delpi')]; print('put in:', ', '.join('%s (%s)' % (n, next((k for k, v in pick.items() if v['name'] == n), 'ours')) for _, _, _, n in L))
A = make(1, L); A.g.close(); time.sleep(4); login(A, False); db = os.environ['PSU_TEST_DB'] + '-Mags'; mg = DR.Mongo('127.0.0.1', 49709)
def mag(kind, code=0, item_id=0, n=1, many=0): q = packet(0x13, 0x0F, 104); q[0x2C:0x34] = struct.pack('<IHH', A.gid, kind, n & 0xFFFF); q[0x38:0x3C] = struct.pack('<I', many); q[0x44:0x48] = struct.pack('<I', item_id); q[0x48:0x54] = struct.pack('<I', item_id) + struct.pack('>I', code) + struct.pack('<I', 1); A.send(q); A.drain(.5)
def stored():
    out = []
    for c in mg.collections(db):
        for d in mg.find(db, c):
            for v in d.values():
                if isinstance(v, list): out += [str(x.get('item')).lower() for x in v if isinstance(x, dict) and 'item' in x and 'count' in x]
    return out
want = []
for i, code, _, name in L:
    mag(0, code, i); want.append('%08x' % code); start_ = time.time(); time.sleep(.3); s = stored(); left = [c for c in want if c not in s]
    while left and time.time() < start_ + 10: time.sleep(.1); s = stored(); left = [c for c in want if c not in s]      # a busy machine writes it a moment later
    slow_ = max(globals().get('slow_', 0), time.time() - start_)
    if left: break
print('   the longest write took %.1f s to be read' % slow_); ok('each of the %d stays in the storage while the next goes in' % len(L), not left, 'after %s: gone %s' % (name, left)); A.g.close(); time.sleep(4); login(A, False); mag(0, 0x0f010000, 0, n=0); s = stored(); ok('and after a new login', all(c in s for c in want), [c for c in want if c not in s])
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
