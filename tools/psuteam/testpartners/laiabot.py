"""How long a story partner stands (added 2026-12-29, creatures' own elements): every creature of every block strikes the partner with each of its attacks in turn, ROUNDS times (20), as Sega's rows have them; who falls is asked up,
as their brain does, and it goes on. fallrun.sh with BOT=laiabot FOE_DAMAGE=own FOE_LEVEL=own RANK=A LEVEL=<the creatures'>. usage: laiabot.py <account> <rows> <mission> <rank>. Prints a line of json a block and partner:
blows, misses in them, the damage of all, falls."""
import collections, json, os, struct
_h = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hurtbot.py'), encoding='utf-8').read(); _a = _h.index('def blows('); exec(compile(_h[:_a], 'hurtbot', 'exec'))
SH = lambda n: json.load(open(T + '../sheets/%s.json' % n, encoding='utf-8')); ATT = {r['kind']: r['attacks'] for r in SH('enemy_attacks')['rows']}; FORM = collections.defaultdict(list); [FORM[f['row']].append(f) for f in SH('enemy_forms')['rows']]
FOELEVEL = {x['rank']: x['enemyLevel'] for m in json.load(open(sys.argv[2], encoding='utf-8'))['lists']['Missions'] if m['_id'] == NAME for x in m['ranks']}[RANK]; ROUNDS = int(os.environ.get('ROUNDS', 20))
def strikes(who):      # the attacks of a kind that hurt: hits, no healing
    kind = next(f['kind'] for f in FORM[who] if f['from'] <= FOELEVEL <= f['to']); return [i for i, a in enumerate(ATT.get(kind, [])) if int(a.split()[0], 16) & 0x1600 == 0x1200]
def blows(L, t):
    del seen[:]; k = len(L); q = bytearray(HA + HS * k); struct.pack_into('<I', q, 0, len(q)); q[4] = 0x0E; q[6] = 2; struct.pack_into('<I', q, 0x2C, k)
    for i, (a, n) in enumerate(L): struct.pack_into('<III', q, HA + i * HS + 0xC, a, t, n)
    g.sendall(q); quiet(.06); return [(struct.unpack_from('<I', p, 0x30 + i * 0x68 + 4)[0], struct.unpack_from('<I', p, 0x30 + i * 0x68 + 0x3C)[0]) for p in seen if cmd(p) == '0E07' for i in range(struct.unpack_from('<I', p, 0x2C)[0]) if struct.unpack_from('<I', p, 0x30 + i * 0x68 + 0x18)[0] == t]
def up(npc, lid): q = packet(1, 0x10, 0x3C); struct.pack_into('<II', q, 0x2C, npc + 1, lid); q[0x34] = 4; g.sendall(q); quiet(.05)
exec(compile(_h[_h.index('for n in range(1,len(blocks)+1):'):_h.index('        lid=struct.unpack_from')].replace('    for npc in team:', '    for npc in team:', 1) + """        lid = struct.unpack_from('<I', p, 0x30)[0]; up(npc, lid); at = 0; ALL_ = []
        for waves in got:
            count = sum(c for w in waves for _, c in w); most = max(sum(c for _, c in w) for w in waves); k = 0
            for w in waves:
                for who, c in w:
                    ALL_ += [(0x401 + at + k + i, a) for i in range(c) for a in strikes(who)]; k += c
            at += 30 if (count if len(waves) > 1 else most) > 9 else 10
        hits = []; falls = 0; left = None
        for r_ in range(ROUNDS):
            for i in range(0, len(ALL_), 8):
                r = blows(ALL_[i:i + 8], lid); hits += [d for d, l in r]
                if r and r[-1][1] == 0: falls += 1; up(npc, lid)
        print('HURT', json.dumps({'mission': NAME, 'rank': RANK, 'block': n, 'npc': npc, 'blows': len(hits), 'missed': sum(d == 0 for d in hits), 'damage': sum(hits), 'mean': round(sum(hits) / max(1, len(hits)), 1), 'falls': falls}), flush=True)
print('PASS')
""", 'laiabot', 'exec'))
