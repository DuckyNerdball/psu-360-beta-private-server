# rushbot.py's twelve players do everything at once while gifts are given, deleted and put back all the time (added 2026-12-29): every gift there as often as it should be, no saber doubled or lost, nobody thrown out
whole = open(HERE + '/../testrush/rushbot.py', encoding='utf-8').read(); whole = whole[whole.index('# ---- the accounts'):]; SECONDS = RUSH; Game = Hears; count = collections.Counter(); GIFT = RAPIER; undone = []; talk = []; busy = threading.Event(); why = collections.Counter()
def desk_work(n):
    r = random.Random(n)
    while not busy.is_set():
        g = r.choice(games); k = r.random(); t = time.time()
        try:
            if k < .5:
                a = give(g, GIFT, grind=r.randrange(11), element=r.randrange(1, 7), percent=r.randrange(1, 81)); a['ok'] and count.update(given=1); a['ok'] or why.update([a['text'][:90]])
            elif k < .9:
                l = [x for x in look(g).get('rows', []) if int(x['code'], 16) == GIFT]
                if l: a = delete(g, pick(r.choice(l))); a['ok'] and count.update(deleted=1); a['ok'] or why.update([a['text'].split('. ', 1)[-1][:90]])
            else:
                l = [x for x in changes(g) if x['kind'] == 'deleted' and not x['undone']]
                if l: a = undo(r.choice(l)['no']); a['ok'] and count.update({'put back': 1}); a['ok'] or why.update([a['text'][:90]])
        except Exception as e: out.append(('desk', repr(e)))
        talk.append(time.time() - t); time.sleep(r.uniform(.05, .4))
def cut(a, b):
    global whole; assert whole.count(a) == 1, (a, whole.count(a)); whole = whole.replace(a, b)
cut("ts = [threading.Thread(target=g.play", "desks = [threading.Thread(target=desk_work, args=(n,), daemon=True) for n in range(3)]; [t.start() for t in desks]; ts = [threading.Thread(target=g.play")
cut("json.dump(misses + slow", "busy.set(); [t.join(60) for t in desks]; json.dump(misses + slow")
cut("            if x['Code'] == SABER and x.get('CritAtp')", "            gifts[x['Code'] == GIFT and w] += 1\n            if x['Code'] == SABER and x.get('CritAtp')")
cut("found = collections.Counter();", "gifts = collections.Counter(); numbers = [[x['Id'] for x in raw(g)['Items']] for g in games]; found = collections.Counter();")
cut("                    if x.get('critAtp')", "                    gifts[x.get('item') == '%08x' % GIFT and w] += 1\n                    if x.get('critAtp')")
cut("print('PASS' if not bad", """gifts.pop(False, None); there = sum(gifts.values()); want = count['given'] - count['deleted'] + count['put back']; print('     the window: %s; refused: %s; an answer took %.1f s on average, %.1f at most' % (dict(count), dict(why), sum(talk) / max(1, len(talk)), max(talk)))
check(count['given'] > 30 and count['deleted'] > 10, 'the window had enough to do'); check(there == want, 'every gift is there once: %d of %d, %s' % (there, want, dict(gifts))); check(all(len(n) == len(set(n)) for n in numbers), 'no number twice in a bag')
print('PASS' if not bad""")
cut("bad = 0\ndef check", "bad = 0\ndef check"); exec(whole)
