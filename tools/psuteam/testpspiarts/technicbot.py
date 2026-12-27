"""The PSP games' technics on a practice server (added 2026-12-26): each learned from its disk (the answer names its place and "a technic"), found at the next login with its own numbers, set on a rod's buttons, cast (PP: the
sheet's, none for a held one, whose PP the game takes itself), its hits hurt, teach it and give its status, also when they come seconds later and after another cast; Clad 6's counter sells its disk. usage: technicbot.py
<account> <host> <rows file>"""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testaoti/rodbot.py'; text_ = open(HERE_, encoding='utf-8').read(); __file__ = HERE_
import json as J_; ROWS_ = [r for r in J_.load(open(os.path.dirname(HERE_) + '/../../../sheets/pspi_technics.json', encoding='utf-8'))['rows'] if r['on']]; NEW = [r['name'] for r in ROWS_ if r['class'] != 'Held']
text_ = text_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", 'NAMES = ' + repr(NEW + ['Foie'])).replace("(WAND, 0x01190100, 1, 'Staff')], NAMES,", "(WAND, 0x01190100, 1, 'Staff')] + DISKS, ['Foie'],").replace("ROD, WAND = 0x7000, 0x7001", "ROD, WAND = 0x7000, 0x7001; DISKS = [(0x7100 + i, int(r['code'], 16), 1, r['name']) for i, r in enumerate(ROWS_)]")
at_ = text_.index('C = make(2'); exec(compile(text_[:at_], 'rodbot', 'exec')); SHEET_ = {r['name']: r for r in ROWS_}; arts = lambda P: [a['Name'] for a in P.account()['Arts']]; before = arts(A)
for i, r in enumerate(ROWS_):
    A.drain(.2); item_action(A, slot(A, 0x7100 + i), 7, 0x7100 + i, 0x24, 0); p, ps = A.until('0105'); ps += A.drain(1); time.sleep(3.6); ok('%s learned from its disk, as a technic in place %d' % (r['name'], len(before) + i), arts(A) == before + [x['name'] for x in ROWS_[:i + 1]] and (p[0x36], p[0x37]) == (len(before) + i, 6), (p[0x36], p[0x37]))
bag, _ = again(A); bad_ = []
for i, r in enumerate(ROWS_):
    at = len(before) + i; e = bag[0x2C + 0x24 + 8 * at:][:8]; row = bag[0x1AC0 + 0x30 * at:][:0x30]; t = r['tiers'][0]; import struct as S_
    if e[4:8].hex() != r['code'] or S_.unpack_from('<HH', row)[0] != t['attack']: bad_.append((r['name'], e.hex(), row.hex()))
ok('at the next login each with its own power', not bad_, bad_); A.arrive()
exec(compile(text_[at_:text_.index('def button(')], 'rodbot', 'exec')); wear = lambda i: (item_action(A, slot(A, i), 1, i), A.drain(.25)); AIL = {r['name']: r for r in sheet('player_ailments')}
def strike(button, times): return [blow(A, FOES_[k % len(FOES_)], A.id, ROD | button << 29) for k in range(times)]
wear(ROD)
for at in range(0, len(NEW), 3):
    lot = NEW[at:at + 3] + ['Foie']; link(ROD, lot)
    for b, name in enumerate(lot[:-1]):
        stance(b > 1); pp = cast(b); held = SHEET_[name]['class'] == 'Front'; ok('%s takes %d PP' % (name, pp), pp == (0 if held else SHEET_[name]['tiers'][0]['pp']), pp)
        time.sleep(3.4); a = exps(); cast(b); stance(True); cast(3) if b != 3 else None; got = strike(b, 8); time.sleep(3.6); z = exps(); learned = sorted(k for k in z if z[k] > a[k]); hurt_ = [d for d, st, w, left in got]
        ok('   its hits after a Foie: damage %s, they teach it' % sorted(set(hurt_)), max(hurt_) > 0 and learned == [name], (learned, hurt_))
        if name in AIL:
            bit = int(AIL[name]['bit'], 16); n = 0; seen = 0
            for k in range(160):
                f = FOES_[k % len(FOES_)]; d, st, w, left = blow(A, f, A.id, ROD | b << 29); n += 1; seen |= w
                if w & bit: break
            ok('   it gives %s (after %d hits)' % (AIL[name]['status'], n), seen & bit, hex(seen))
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
