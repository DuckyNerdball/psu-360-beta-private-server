"""Things that go from hand to hand while the server is killed (added 2026-12-27): twelve players drop and pick up each other's sabers, store them, put them out for sale and buy them; the server is killed at a random moment
and started again, everybody signs in and off, and every saber is counted. None may exist twice. One that lay on the floor is gone with it, and what a player had let go of or got in the last moment may be missing.
usage: handkill.py <exe folder> <account json> <first port> <rows file> <rounds> <threads: 1 | 2> [json]; run.sh HAND=1 starts it. The players are testrush/rushbot.py's."""
import os, sys
ROUNDS, THREADS = int(sys.argv[5]), int(sys.argv[6]); sys.argv[5] = '5'; HERE_ = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE_, '..', 'testrush', 'rushbot.py'); __file__ = F; src = open(F, encoding='utf-8').read(); cut = src.index('# ---- the accounts'); exec(compile(src[:cut], F, 'exec'))
start = src.index("time.sleep(1); [g.sign_in()"); setup = src[cut:start].replace("PORT + 3))\n", "PORT + 3) + 'save_threads = %d\\n' % THREADS)\n", 1); assert 'save_threads' in setup; boot = setup[setup.index('env = dict('):]
def tally():
    found = collections.Counter(); where = collections.defaultdict(list)
    for g in games:
        c = json.load(open(D + '/accounts/%s.json' % g.xuid, encoding='utf-8-sig'))['Characters'][0]; lists = [('bag', c['Items']), ('aside', c.get('Aside') or [])]
        if not MONGO: lists += [('storage', c['MagStored']), ('shop', [x['Item'] for x in (c.get('Shop') or {'Out': []})['Out'] if x])]
        for w, l in lists:
            for x in l:
                if x['Code'] == SABER and x.get('CritAtp'): found[x['CritAtp']] += 1; where[x['CritAtp']].append((g.name, w))
        if MONGO:
            for d in mission_drops.Mongo('127.0.0.1', 49709).cmd(DB + '-Mags', {'find': g.name, 'batchSize': 100})['cursor']['firstBatch']:
                for w, l in (('storage', d.get('storage') or []), ('shop', (d.get('shop') or {}).get('items') or [])):
                    for x in l:
                        if x.get('critAtp'): found[x['critAtp']] += 1; where[x['critAtp']].append((g.name, w))
    return found, where
twice_all = gone_all = 0; kinds = collections.Counter()
for round_ in range(1, ROUNDS + 1):
    did.clear(); out.clear(); floor.clear(); exec(compile(setup, F, 'exec')); time.sleep(.5); [g.sign_in() for g in games]
    plan = lambda s: s.r.choice(('hands', 'hands', 'rooms')) if s.n not in OWNERS else s.r.choice(('rooms', 'rooms', 'hands'))
    def hands(s, end):
        s.go('/colony')
        while time.time() < end and s.on: s.r.choice((s.put_down, s.put_down, s.pick_up, s.pick_up, s.pick_up, s.wear))(); s.nap(.05, .3)
    Game.hands = hands; stop = time.time() + 60; ts = [threading.Thread(target=g.play, args=(stop, plan), daemon=True) for g in games]; [t.start() for t in ts]; time.sleep(R.uniform(6, 16)); moved = did['put down'] + did['stored'] + did['put out for sale']; server.kill(); server.wait()
    for g in games: g.on = False
    time.sleep(.3); exec(compile(boot, F, 'exec')); time.sleep(.5)
    for t in ts: t.join(30)
    [g.sign_in() for g in games]; time.sleep(1); [g.sign_off() for g in games]; time.sleep(5); server.kill(); server.wait(); found, where = tally(); twice = [k for k, n in found.items() if n > 1]; gone = marks - set(found); twice_all += len(twice); gone_all += len(gone)
    for k in twice: kinds[' and '.join(sorted(w for _, w in where[k]))] += 1
    print('%3d %3d put down, stored or put out; %d sabers twice %s; %d not there any more' % (round_, moved, len(twice), [where[k] for k in twice][:3] or '', len(gone))); sys.stdout.flush()
print('%s threads %d%s: %d kills; %d sabers twice (%s); %d gone, with the floor or in the last moment' % ('PASS' if not twice_all else 'FAIL', THREADS, '' if MONGO else ' without MongoDB', ROUNDS, twice_all, dict(kinds), gone_all)); shutil.rmtree(D, ignore_errors=True); drop(); os._exit(twice_all > 0)
