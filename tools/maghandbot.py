"""A saved character's T-Mags when sheets/mag_types.json's left_hand moves (added 2026-12-26): technics, palette and what is in hand, there and back, twice, on servers of its own.
usage: python tools/maghandbot.py <exe with left_hand 0> <exe with left_hand 1> <account json holding a character> <first of 4 free ports> <work folder> <Imported Items.json with the mags under both numbers> [--mongo <database that starts with PSUCopy>] [--zero <exe with types 0>]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); a_ = list(sys.argv); t_ = open(os.path.join(HERE, 'magtypesbot.py'), encoding='utf-8').read().split('\ndef main():')[0]; __file__ = os.path.join(HERE, 'magtypesbot.py'); exec(compile(t_, 'magtypesbot', 'exec'))
RIGHT, LEFT = OFF, ON; RESTA, FOIE = 0x06050000 - 0x50000, 0x06010000; PIT, DORI, PEGI = 0x011A0000, 0x011A0900, 0x011A0600; NONE = 0xFFFFFFFF
seed(); os.makedirs(WORK + '/game/dev', exist_ok=True); shutil.copy(IMPORTED, WORK + '/game/dev/Imported Items.json'); free()
arts = {r['name']: int(r['code'], 16) & 0xFFFFFF00 for r in json.load(open(os.path.join(HERE, '..', 'sheets', 'photon_arts.json'), encoding='utf-8'))['rows']}; R_, F_ = arts['Resta'], arts['Foie']
def item(i, code, name, worn=0, technics=()): return {'Id': i, 'Code': code, 'Count': 1, 'Type': 1, 'Name': name, 'Equipped': worn, 'Technics': list(technics), 'PpUsed': 3, 'Grind': 2}
a = load(ANNA); c = a['Characters'][0]; c['Items'] = [item(0x2001, PIT, 'Pit', 1, (R_, F_)), item(0x2002, DORI, 'Dori', 0, (F_, 0)), item(0x2003, 0x01190100, 'Staff', 0, (F_, R_)), item(0x2004, 0x01140000, 'Handgun', 1), item(0x2005, PEGI, 'Pegi')]
c['Arts'] = [{'Code': x, 'Name': n, 'Level': 5, 'Exp': 0} for n, x in (('Resta', R_), ('Foie', F_))]
rows = [[0x2001, 0x2003, 0x2002, NONE, NONE, NONE], [NONE, NONE, 0x2004, NONE, NONE, NONE], [0] * 6]; c['Palette'] = base64.b64encode(struct.pack('<18I', *sum(rows, []))).decode(); store(ANNA, a)
def state():
    if DB: c = next(x for x in all_of('PSU', DB) if x['_id'] == ANNA)['characters'][0]; items = [(int(i['id']), int(i['code']), i['equipped'], [int(t) for t in i.get('technics') or []], i['ppUsed'], i['grind']) for i in c['items'] if int(i['code']) != GOGGLES]; p = c['palette']
    else: c = load(ANNA)['Characters'][0]; items = [(i['Id'], i['Code'], i['Equipped'], i['Technics'], i['PpUsed'], i['Grind']) for i in c['Items'] if i['Code'] != GOGGLES]; p = c['Palette']
    p = struct.unpack('<18I', base64.b64decode(p)); return {i[0]: i[1:] for i in items}, [list(p[k * 6:k * 6 + 6]) for k in (0, 1)]
def come(exe):
    global EXE
    EXE = exe; server.start(); p = Player(ANNA); time.sleep(1); p.close(); time.sleep(settle); server.kill(); return state()
try:
    if DB: EXE = RIGHT; warm()
    first = come(RIGHT); s, p = first; check('at the start, right hand: nothing touched', [s[0x2001][2], s[0x2002][2], s[0x2005][2], s[0x2001][1], s[0x2004][1]] == [[R_, F_], [F_, 0], [], 1, 1] and p[0][:3] == rows[0][:3] and p[1][2] == 0x2004, s, p)
    seen = []
    for lap in (1, 2):
        s, p = come(LEFT); seen.append((s, p))
        check('lap %d, left hand: technics on buttons 3 and 4, a wand\'s stay' % lap, (s[0x2001][2], s[0x2002][2], s[0x2005][2], s[0x2003][2]) == ([0, 0, R_, F_], [0, 0, F_, 0], [], [F_, R_]), s)
        free_ = next(k for k in range(6) if p[1][k] == 0x2002); check('   on the palette: Pit in its row of the left list, Dori in a free row, the handgun keeps its own', p[1][0] == 0x2001 and p[1][2] == 0x2004 and 0x2001 not in p[0] and 0x2002 not in p[0] and free_ not in (0, 1, 2) and p[0][1] == 0x2003, p)
        check('   Pit put away, the handgun was in that hand; nothing lost, PP and grind as before', (s[0x2001][1], s[0x2004][1]) == (0, 1) and set(s) == set(first[0]) and all(s[k][3:] == first[0][k][3:] for k in s), s)
        check('   again: nothing more changes', come(LEFT) == (s, p))
        s, p = come(RIGHT); want = {k: v if k != 0x2001 else (v[0], 0, *v[2:]) for k, v in first[0].items()}; check('lap %d, right hand again: as at the start, Pit only put away' % lap, s == want, s, want)
        check('   the palette too, Dori in its new row', p[0][0] == 0x2001 and p[0][1] == 0x2003 and p[0][free_] == 0x2002 and p[1] == first[1][1], p)
    # a full palette: no free row for a T-Mag whose place in the other list is taken
    def save(items, rows_): a = load(BERT); c = a['Characters'][0]; c['Items'] = items; c['Arts'] = []; c['Palette'] = base64.b64encode(struct.pack('<18I', *sum(rows_, []))).decode(); a['SaveNumber'] = a.get('SaveNumber', 0) + 50; store(BERT, a)
    def read(x): c = load(x)['Characters'][0]; p = struct.unpack('<18I', base64.b64decode(c['Palette'])); return {i['Id']: (i['Code'], i['Equipped'], tuple(i['Technics'])) for i in c['Items'] if i['Code'] != GOGGLES}, [list(p[k * 6:k * 6 + 6]) for k in (0, 1)]
    def visit(exe, who):
        global EXE
        EXE = exe; server.start()
        for x in who: q_ = Player(x); time.sleep(.7); q_.close()
        time.sleep(settle); server.kill(); return [read(x) for x in who]
    if not DB:
        full = [[0x3001] + [0x3010 + k for k in range(5)], [0x3002, NONE, NONE, NONE, NONE, NONE], [0] * 6]; save([item(0x3001, PIT, 'Pit', 0, (R_, 0)), item(0x3002, 0x01140000, 'Handgun')] + [item(0x3010 + k, 0x01090000 + (k << 8), 'Saber %d' % k) for k in range(5)], full)
        s, p = visit(LEFT, [BERT])[0]; check('a full palette: the T-Mag goes off it and stays in the bag, every other weapon keeps its place', 0x3001 in s and 0x3001 not in p[0] + p[1] and p[0][1:] == full[0][1:] and p[1] == full[1] and s[0x3001][2] == (0, 0, R_, 0), s, p); left_as = (s, p)
        s, p = visit(RIGHT, [BERT])[0]; check('   and back: still in the bag, its technic on button 1, the others where they were', s[0x3001][2] == (R_, 0) and p[0][1:] == full[0][1:] and p[1] == full[1] and p[0][0] in (NONE, 0x3001), s, p); print('       the T-Mag\'s old row now: %08x' % p[0][0])
        # ordinary saves on 0: bag and palette byte for byte, two weapons worn in one hand among them
        kinds = [([item(0x4001, PIT, 'Pit', 1, (R_, F_)), item(0x4002, 0x01190100, 'Staff', 1, (F_, 0))], [[0x4001, 0x4002] + [NONE] * 4, [NONE] * 6, [0] * 6]), ([item(0x4001, PIT, 'Pit', 1), item(0x4002, 0x01140000, 'Handgun', 1)], [[0x4001] + [NONE] * 5, [0x4002] + [NONE] * 5, [0] * 6]),
                 ([item(0x4001, DORI, 'Dori', 0, (0, F_)), item(0x4002, 0x01180000, 'Rod', 1, (F_, R_, F_, 0))], [[0x4002, NONE, 0x4001, NONE, NONE, NONE], [NONE] * 6, [0] * 6]), ([item(0x4001, PIT, 'Pit'), item(0x4002, PIT, 'Pit', 1, (R_, 0)), item(0x4003, 0x011B0000, 'Duke', 1)], [[0x4002, 0x4001, NONE, NONE, NONE, NONE], [0x4003] + [NONE] * 5, [0] * 6])]
        for n_, (items, rows_) in enumerate(kinds): save(items, rows_); visit(RIGHT, [BERT]); one = read(BERT); raw = load(BERT)['Characters'][0]; visit(RIGHT, [BERT]); again_ = load(BERT)['Characters'][0]; check('left_hand 0, ordinary save %d: bag as it was, palette as it was' % (n_ + 1), one[0] == {i['Id']: (i['Code'], i['Equipped'], tuple(i['Technics'])) for i in items} and all(one[1][l][r] == rows_[l][r] for l in (0, 1) for r in range(6) if rows_[l][r] != NONE) and raw['Items'] == again_['Items'] and raw['Palette'] == again_['Palette'], one)
    if '--zero' in a_:      # types 0 straight from the left hand, and back into it
        ZERO = a_[a_.index('--zero') + 1]; s, p = come(LEFT); z, q_ = come(ZERO); right = {k: v if k != 0x2001 else (v[0], 0, *v[2:]) for k, v in first[0].items()}
        check('types 0 straight from the left hand: today\'s numbers, technics on buttons 1 and 2, %d weapons before and after' % len(s), z == {k: (BACK.get(v[0], v[0]), *v[1:]) for k, v in right.items()} and len(z) == len(s), z)
        check('   the palette in the right list, the handgun untouched', 0x2001 in q_[0] and 0x2002 in q_[0] and q_[1] == first[1][1], q_); check('   and into the left hand again: as it was there', come(LEFT) == (s, p))
    check('the second lap ends as the first', seen[0][0] == seen[1][0])
    print('maghandbot: all %d checks passed%s' % (checks, ' on MongoDB' if DB else '')); print('\n'.join('    ' + l[13:200] for l in open(WORK + '/server.log', encoding='utf-8', errors='replace').read().split('\n') if 'buttons 1 and 2' in l or 'buttons 3' in l))
finally:
    server.kill()
    if DB: drop()
    shutil.rmtree(WORK, ignore_errors=True)
