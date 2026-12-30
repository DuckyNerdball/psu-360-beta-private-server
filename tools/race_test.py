"""The race's words on the screen, in the beta's own code (added 2026-12-28; dev tool, reads only). The finished script of the zone file a practice server sent (tools/racebot.py, RACE_ZONE, RACE_QUEST) is run by the game's own interpreter (825A5C58);
its mes.telop (822F1838) puts the numbers into the text with the game's own routine (822ED348) and hands the band (8228A620) what the player will read. Every kind of news Races.Pack knows is asked for, with times that show every digit; a
script made wrong on purpose has to fail. Then the start: 0C09 phase 0 through the game's handler (82303560) and what its stopwatch is told (82303E38 -> 82302978). usage: python -X utf8 tools/race_test.py <zone file> <quest file> <psu_demo.pe>"""
import struct, sys
ZONE, QUEST, sys.argv = sys.argv[1], sys.argv[2], [sys.argv[0], '', sys.argv[3]]
import planet_select_test as S      # noqa: E402  (its Memory, Game and readers)
F, _ = S.body(ZONE); R = S.routines(F['script.bin']); say = S.text(F['text.bin']); name = 'EVENT.unit0800_flag250_on'; ok = S.ok
ok('the zone has the news routine and Sega\'s wait', name in R and 'wait.frame_sync' in R, list(R)); W, L = R[name]
TEXT, ALLOC = 0x41000000, [0x42000000]
class Race(S.Game):
    """the bench of planet_select_test.py; here the server is asked by name (0x60, which the game's loader makes 0x4D with a pointer to the native call) and the band is shown"""
    def __init__(s, words, links, news):
        super().__init__(words, {at: n for at, n in links.items() if n == 'wait.frame_sync'}); e = s.e; s.bands, s.asked, s.news, s.at_text = [], [], list(news), {}; at = TEXT
        for i, t in enumerate(say): b = (t + '\0').encode('utf-16-be'); e.wr(at, b); s.at_text[i] = at; at += len(b) + 15 & ~15
        for at_, n in links.items():
            if n == 'q.work.partyworknum_set': assert words[at_ - 1] == 0x60; e.w(S.CODE + 4 * (at_ - 1), 0x4D); e.w(S.CODE + 4 * at_, 0x43000000)
        e.wr(0x43000000, struct.pack('>4I', 0x7F000100, 0, 0, 0))
        def ask(E): value, number = s.pop(), s.pop(); s.asked.append((number, value)); return 0
        def alloc(E): a = ALLOC[0]; ALLOC[0] += (E.g[3] & 0xFFFFFF) + 31 & ~15; E.wr(a, bytes((E.g[3] & 0xFFFFFF) + 16)); return a
        def band(E):
            a, t = E.g[3] & 0xFFFFFFFF, b''
            while a and E.rd(a, 2) != b'\0\0': t += E.rd(a, 2); a += 2
            s.bands.append((t.decode('utf-16-be'), E.g[4])); return 1
        def copy(E): E.wr(E.g[3], E.rd(E.g[4], E.g[5] & 0xFFFFFFFF)); return E.g[3]
        e.hook.update({0x7F000100: ask, 0x822EC008: lambda E: s.at_text.get(E.g[4], 0), 0x825E96B8: alloc, 0x825E9740: alloc, 0x825E97C8: lambda E: 0, 0x8228A620: band, 0x82639F90: copy, 0x822ED7C0: lambda E: 0, 0x821B8320: lambda E: E.g[3] & 0xFFFF})      # 821B8320: a letter as a wide one, by a table the program fills as it starts
    def play(s):
        more = s.run()
        for n in range(40):
            if not more: return s
            more = s.run(s.news.pop(0) if s.news else 0)
        raise AssertionError('it never ends')
pack = lambda what, a=0, b=0: what | a << 4 | b << 17      # Races.Pack
if __name__ == '__main__':
    clock = lambda t: '%02d:%02d' % (t // 60, t % 60); plain = lambda t: ''.join(c for c in t if not 0xF800 <= ord(c) <= 0xF8FF); T = (0, 7, 42, 67, 203, 599, 754, 3661, 5999); bad = []; colours = set()
    want = [('%s[00:00]', 1), ('%s[-%s]', 2), ('%s[+%s]', 3), ('Time difference from 1st place |%s', 4), ('FINAL LAP!', 5), ('FINISH!', 6), ('The race is now over.', 7), ('Awaiting arrival of all party', 8), ('#%d %s', 9)]
    for text_, kind in want:
        for a in T:
            for b in ((1, 10, 83) if kind in (2, 3) else (1, 2, 6) if kind == 9 else (0,)):
                g = Race(W, L, [pack(kind, a, b)]).play(); line = text_ % ((clock(a), clock(b)) if kind in (2, 3) else (b, clock(a)) if kind == 9 else (clock(a),) if '%s' in text_ else ())
                if [plain(t) for t, _ in g.bands] != [line] or g.asked != [(0xE1, 0)] * 2 or g.waits != [90] or g.e.u(S.OBJ + 8) != 0: bad.append((line, g.bands, g.asked, g.waits, g.log[-2:]))
                colours |= {c for t, _ in g.bands for c in t if 0xF800 <= ord(c) <= 0xF8FF}
    ok('every kind of news, with every digit, in the game\'s own band (colour marks %s)' % sorted(hex(ord(c)) for c in colours), not bad, bad[:3])
    g = Race(W, L, [pack(5), pack(4, 19), pack(2, 32, 10)]).play(); ok('three in a row, one after the other: %s' % [plain(t) for t, _ in g.bands], len(g.bands) == 3 and g.waits == [90] * 3 and len(g.asked) == 4, g.bands)
    g = Race(W, L, []).play(); ok('no news, nothing shown', not g.bands and g.e.u(S.OBJ + 8) == 0, g.bands); g = Race(W, L, [0xFFFFFFFF]).play(); ok('a refusal shows nothing either', not g.bands, g.bands)
    k = W.index(130); w = list(W); w[k - 4] += 1; broken = False
    try: broken = [plain(t) for t, _ in Race(w, L, [pack(1, 42)]).play().bands] != ['00:42[00:00]']
    except Exception: broken = True
    ok('the wrong text number is noticed', broken); 
    # the start: 0C09 phase 0 as our server sends it, turned round (8221A240) and heard (82303560) by the game; its manager's step (82303E38) with our mission file, and the stopwatch's own (822D7B68)
    q, a = S.body(QUEST); f = next(x for x in a['files'] if x['name'] == 'quest.ynr'); y = bytearray(q['quest.ynr']); E = S.Memory(None); M_, ST, SW, FILE = 0x44000000, 0x44001000, 0x44002000, 0x45000000
    root = struct.unpack('>I', y[8:12])[0]; root -= f['pos'] if root >= len(y) else 0; E.wr(FILE, bytes(y)); now, shown = [1000], []
    class Engine(dict):      # the manager's, the clock's and the byte turning's own code runs, the engine around them answers 0
        OWN = [(0x8263A550, 0x8263A600), (0x8263AB20, 0x8263ABC0), (0x82302900, 0x82304720), (0x822D7900, 0x822D7D40), (0x8221A000, 0x8221A300), (0x82170F80, 0x82171100), (0x823E4870, 0x823E4900)]
        def __contains__(s, pc): return dict.__contains__(s, pc) or not any(lo <= pc < hi for lo, hi in s.OWN)
        def __getitem__(s, pc): return dict.__getitem__(s, pc) if dict.__contains__(s, pc) else lambda e: 0
    E.hook = H = Engine(); H.update({0x823E4870: lambda e: now[0], 0x825EFA30: lambda e: now[0], 0x825EFAE8: lambda e: ((e.g[3] & 0xFFFFFFFF)) * 1000 & 0xFFFFFFFF, 0x825EE2A8: lambda e: shown.append((e.g[6] & 0xFFFFFFFF, e.g[7] & 0xFFFFFFFF, e.g[8] & 0xFFFFFFFF)) or 0, 0x821F29F8: lambda e: 0, 0x8226CDA0: lambda e: e.g[3] << 16 | e.g[4] << 8 | e.g[5], 0x8228A620: lambda e: band.append((e.g[3] >> 16, e.g[3] >> 8 & 255, e.g[3] & 255)) or 1}); E.w(M_ + 0x24, 1); band = []
    E.w(0x828FA458, M_); E.w(M_, 0x8202F17C); E.w(M_ + 0x174, FILE + root); E.w(M_ + 0x1C0, ST); E.wr(M_ + 0x1C8, b'\xff' * 8); E.w(0x828FA1EC, SW); E.w(SW, 0x82029B0C); E.wr(SW + 0x38, b'\xff' * 8); E.wr(0x82714400, struct.pack('>fI', 60., 60))
    msg = lambda phase, t: struct.pack('<I', 1628) + bytes([0xC, 9, 3, 0]) + bytes(0x24) + bytes([phase, 0, 0, 0]) + struct.pack('<I', t) + bytes(1628 - 0x34)
    def hear(p): E.wr(0x46000000, p); E.call(0x8221A240, 0x46000000); E.call(0x82303560, 0x46000000)
    def look(t):
        now[0] = t; shown.clear(); E.call(0x82303E38, M_)
        for _ in range(16): E.call(0x822D7B68, SW)
        return shown[-1:]
    before = look(1000); hear(msg(0, 0)); state = E.u(ST + 0x10, 1), E.u(M_ + 0x1C5, 1); a_ = look(1014); said = band[:]; E.wr(M_ + 0x1C8, b'\xff' * 8); b_ = look(1067); hear(msg(1, 67)); after = E.u(ST + 0x10, 1), E.u(SW + 0x20, 1), look(1100); said2 = band[len(said):]
    ok('no stopwatch before the start', before == [], before); ok('our start: the trial runs, the band says "Trial start" (QuestText 0, 0), at the result "Trial cleared" (0, 1)', state == (1, 1) and said == [(0xC, 0, 0)] and said2 == [(0xC, 0, 1)], (state, said, said2)); ok('its stopwatch: 00:00:14 after 14 s, 00:01:07 after 67 s', a_ == [(0, 0, 14)] and b_ == [(0, 1, 7)], (a_, b_)); ok('the result stops it', after[0] == 2 and after[2] == [], after)
    hear(msg(0, 40)); ok('who comes 40 s late sees 40 s more', look(1110) in ([(0, 0, 50)], [(0, 0, 40)]), shown[-1:])
    root_ = FILE + root + 0x34; E.w(root_, E.u(root_) & ~0x800); hear(msg(0, 0)); ok('without the bit in the mission file: none', look(1114) == [], shown)
    print('PASS' if all(S.checks) else 'FAIL'); sys.exit(not all(S.checks))
