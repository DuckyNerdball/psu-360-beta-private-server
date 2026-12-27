"""Which technic a hit is (added 2026-12-26, BagFile.HitTechnic): a hit names its weapon and button, so one that lands late is still the technic it was. A rod with four technics; each time the hit of one comes after something
else: another technic cast, another weapon in hand, the rod put away, seven seconds gone by. Experience must go to the technic named, its status come from it. A button with nothing on it, a technic not known any more and
a hit that names no weapon fall back to the last cast. MODE hit of run.sh."""
import os
HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/rodbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/rodbot.py'
s_ = s_.replace("NAMES = ['Resta', 'Foie', 'Diga', 'Giresta']", "NAMES = ['Foie', 'Barta', 'Zonde', 'Diga']").replace("(WAND, 0x01190100, 1, 'Staff')]", "(WAND, 0x01190100, 1, 'Staff'), (SWORD, 0x01010000, 1, 'Sword')]").replace('ROD, WAND = 0x7000, 0x7001', 'ROD, WAND, SWORD = 0x7000, 0x7001, 0x7002')
exec(compile(s_[:s_.index('def button(')], 'rodbot', 'exec')); wear = lambda i, on=1: (item_action(A, slot(A, i), 1 if on else 2, i), A.drain(.25))
def gains(f):
    """who learned while f ran, and what the log says of a hit that isn't the last cast"""
    time.sleep(3.2); a = exps(); n = len(lines()); f(); time.sleep(3.6); b = exps(); return sorted(k for k in b if b[k] > a[k]), [l.split('technic hit ')[1] for l in lines()[n:] if 'technic hit ' in l]
HITS = []
def strike(button, times=2):      # few: no technic misses (since 2026-12-26), and a Hunter's Foie is full at 24 experience
    HITS[:] = [blow(A, FOES_[k % len(FOES_)], A.id, ROD | button << 29) for k in range(times)]
wear(ROD); link(ROD, NAMES); link(WAND, ['Barta', 'Foie']); stance(False)
for b, name in enumerate(NAMES):
    stance(b > 1); got = gains(lambda: (cast(b), strike(b))); ok('%s, button %d, hit at once: it learns, nothing to say' % (name, b), got == ([name], []), got)
stance(False)
got = gains(lambda: (cast(0), cast(1), strike(0))); ok('Foie cast, then Barta, then Foie\'s hits: Foie learns', got[0] == ['Foie'] and got[1] and all(x.endswith('Foie, last cast Barta') for x in got[1]), got)
got = gains(lambda: (cast(0), wear(SWORD), strike(0))); ok('the rod changed for a sword before the hits: Foie learns', got[0] == ['Foie'], (got, HITS))
wear(ROD); got = gains(lambda: (cast(0), wear(WAND), cast(0), strike(0))); ok('changed for a wand, which casts Barta: Foie learns', got[0] == ['Foie'], (got, HITS))
wear(ROD); got = gains(lambda: (cast(0), wear(ROD, 0), strike(0))); ok('the rod put away before the hits: Foie learns', got[0] == ['Foie'], (got, HITS))
wear(ROD); got = gains(lambda: (cast(0), [A.drain(.5) for _ in range(15)], strike(0))); ok('the hits 7.5 seconds after the cast: Foie learns', got[0] == ['Foie'] and all(x.endswith('last cast none') for x in got[1]) and got[1], got)
stance(True); got = gains(lambda: (cast(3), stance(False), cast(0), strike(3))); ok('the second pair\'s Diga, then the first pair\'s Foie, then Diga\'s hits: Diga learns', got[0] == ['Diga'], got)
# the status: burning is Foie's alone here
def burns(button, first):
    for k in range(80):
        f = FOES_[k % len(FOES_)]; cast(first); d, st, w, left = blow(A, f, A.id, ROD | button << 29)
        if k >= 6 and w & BURN['Foie']: return True
    return False
wear(ROD); stance(False); ok('Foie\'s hits after Barta was cast set creatures on fire', burns(0, 1))
got = gains(lambda: (cast(1), [blow(A, FOES_[0], A.id, 0xFFFFFFFF) for _ in range(2)])); ok('a hit that names no weapon teaches nothing', got[0] == [], got)
got = gains(lambda: (cast(1), [blow(A, FOES_[k], A.id, ROD | 5 << 29) for k in range(2)])); ok('a number past the four buttons: the last cast, Barta', got[0] == ['Barta'] and not got[1], got)
print('PASS' if all(checks) else 'FAIL', len([x for x in checks if x]), 'of', len(checks))
