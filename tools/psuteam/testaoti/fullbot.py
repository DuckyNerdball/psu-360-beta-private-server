"""A finished synthesis the bag has no room for stays in its slot (added 2026-12-26: it was gone). MODE full of run.sh: a Monomate is made while the bag holds a full stack of them and has free places; taken out
twice; then with room. And a batch made at once, which must not take the materials."""
import os,sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/aotibot.py', encoding='utf-8').read(); __file__ = HERE_ + '/aotibot.py'; exec(compile(s_[:s_.index("if MODE == 'mags':")], 'aotibot', 'exec'))
B, PRODUCT, FULL = '0d050000', '03010000', int(os.environ.get('PSU_TEST_STACK', 30)); mats = RECIPE[B]['materials'][:2]
bag = [(0x7000, int(B, 16), 1, '[B] Monomate'), (0x7001, int(PRODUCT, 16), FULL, 'Monomate')] + [(0x7100 + i, int(m['item'], 16), 5, m['name']) for i, m in enumerate(mats)]
A = make(1, bag); A.g.close(); time.sleep(4); login(A, False); A.drain(.4)
def mag(kind, code=0, item_id=0, n=1, many=0): q = packet(0x13, 0x0F, 104); q[0x2C:0x34] = struct.pack('<IHH', A.gid, kind, n & 0xFFFF); q[0x38:0x3C] = struct.pack('<I', many); q[0x44:0x48] = struct.pack('<I', item_id); q[0x48:0x54] = struct.pack('<I', item_id) + struct.pack('>I', code) + struct.pack('<I', 1); A.send(q); A.drain(.4)
def edit(f):
    A.g.close(); time.sleep(4); path = os.path.join(DATA, 'accounts', A.xuid + '.json'); a = json.loads(read_save(path)); f(a['Characters'][0]); a['SaveNumber'] += 100; write_save(path, re.sub(r'"/Date\((-?\d+)\)/"', r'"\\/Date(\1)\\/"', json.dumps(a))); login(A, False); A.drain(.4)
def state(): time.sleep(3.8); a = A.account(); return sum(x['Count'] for x in a['Items'] if '%08x' % x['Code'] == PRODUCT), [j for j in a['MagBoardJobs'] if j], {('%08x' % x['Code']): x['Count'] for x in a['MagStored']}
held = state()[0]; print('Monomates in the bag:', held)
for i, m in enumerate(mats): mag(0, int(m['item'], 16), 0x7100 + i, n=5)
mag(2, int(B, 16), have(A, B)[0]['Id'], n=0xFFFF); mag(6, many=0, n=0); mag(3, int(mats[0]['item'], 16), 0, n=0); mag(11, n=0, many=1); n, jobs, _ = state(); ok('a Monomate is being made, the bag holds %d of them' % n, len(jobs) == 1 and n == held, (n, jobs))
def finish(c): c['MagBoardJobs'] = [' '.join(j.split()[:2] + ['638000000000000000'] + j.split()[3:]) if j else j for j in c['MagBoardJobs']]
edit(finish)
if os.environ.get('PSU_TEST_DB'):      # with MongoDB the mag's document says when it is done, not the save
    import mission_drops as DR; m_ = DR.Mongo('127.0.0.1', 49709); d_ = os.environ['PSU_TEST_DB'] + '-Mags'; A.g.close(); time.sleep(4)
    for c_ in m_.collections(d_):
        for x_ in m_.find(d_, c_):
            for k_, v_ in x_.items():
                if isinstance(v_, list) and any(isinstance(e, dict) and e.get('job') for e in v_): m_.set(d_, c_, x_['_id'], {k_: [dict(e, job=' '.join(e['job'].split()[:2] + ['638000000000000000'] + e['job'].split()[3:])) if e.get('job') else e for e in v_]})
    login(A, False); A.drain(.4)
for k in range(2): mag(7, many=0, n=0); mag(13, int(PRODUCT, 16), n=0, many=1)
n, jobs, _ = state(); ok('taken out twice with a full stack: it stays in its slot', n == held and len(jobs) == 1, (n, jobs))
def less(c):
    for x in c['Items']:
        if '%08x' % x['Code'] == PRODUCT: x['Count'] -= 1
edit(less); mag(7, many=0, n=0); mag(13, int(PRODUCT, 16), n=0, many=1); n, jobs, was = state(); ok('with room for one: it comes', n == held and not jobs, (n, jobs))
mag(6, many=0, n=0); mag(12, n=0, many=1); mag(13, int(PRODUCT, 16), n=0, many=1); n, jobs, now = state(); ok('made at once with a full stack: no material is taken', now == was and n == held, (was, now, n))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
