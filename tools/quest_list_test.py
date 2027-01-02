"""The list of active quests and the announcement (tools/quest_list_patch.py), run by the game's own code on a saved memory of the real game (added 2026-12-30).
usage: python -X utf8 tools/quest_list_test.py ["E:/PSU backups/live-board-1230/"]"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import quest_list_patch as Q, ppc_emu, ppc_vmx
FOLDER = sys.argv[1] if len(sys.argv) > 1 else 'E:/PSU backups/live-board-1230/'
E = ppc_emu.Emu(FOLDER); ppc_vmx.fit(E); E.stub = (0x826FF5F0, 0x82700240, lambda E, pc: 0); d = Q.sheet(); v = Q.values(d); bad = 0
def ok(what, good):
    global bad; bad += not good; print(('ok   ' if good else 'FAIL ') + what)
for r in json.load(open(os.path.join(Q.P.SHEETS, 'game_patch.json'), encoding='utf-8'))['rows']:      # the casino's display stands before ours
    if r['id'].startswith(('coin-', 'quest-list-')): E.wr(int(r['address'], 16), bytes.fromhex(r['value']) if r['type'] == 'bytes' else int(r['value'], 16).to_bytes(4, 'big'))
state = int(v['state_address'], 16); E.wr(state, bytes(1024)); news = E.u(0x828F9F00); ICONS = E.u(0x828FA1D8); P = 0x7018A000
def send(body, kind=None):
    E.wr(P, bytes(0x500)); E.wr(P + 0x3C, bytes([v['kind'] if kind is None else kind])); E.wr(P + 0x48, body[:0x4B0]); E.call(0x82216FD0, P)
texts, rects, regs = [], [], []
def text(e): p = e.g[3] & 0xFFFFFFFF; texts.append((e.text(e.u(p + 8), 80), e.flt(p), e.flt(p + 4), e.flt(p + 0xC), '%08X' % e.u(p + 0x10))); return 0
def frame():
    texts.clear(); E.w(ICONS + 0x24, 0); E.g[1] = 0x7018D000; E.hook[0x8227F428] = text
    for r in range(14, 32): E.g[r] = 0x1111111100000000 + r
    keep = list(E.g); E.call(E.u(E.u(news) + 8), news); regs.append(E.g[1] == keep[1])
    del E.hook[0x8227F428]
    rects[:] = [struct.unpack('>IIffff', E.rd(E.u(ICONS + 0x28) + 0x30 * k, 0x18)) + struct.unpack('>f', E.rd(E.u(ICONS + 0x28) + 0x30 * k + 0x28, 4)) for k in range(E.u(ICONS + 0x24))]
ok('the game draws through our code', E.u(E.u(news) + 8) == int(v['draw_address'], 16) and E.u(Q.HOOK) == Q.branch(Q.HOOK, int(v['take_address'], 16)))
frame(); ok('nothing sent: nothing drawn', not texts and not rects)
L = [('Emun Ohka: rocks', '37/100', False)]
send(Q.message(L)); frame(); [print('    ', x) for x in rects + texts]
right, top, wide = v['right'], v['top'], v['wide']
ok('panel and line under the heading', len(rects) == 2 and rects[0][:4] == (331, int(v['panel_colour'], 16), right - wide, top) and all(r[2] >= right - wide and r[2] + 8 * r[4] <= right + .01 for r in rects))
ok('heading, words, numbers, each in its colour', [(t[0], t[4]) for t in texts] == [(v['heading'], v['heading_colour']), ('Emun Ohka: rocks', v['text_colour']), ('37/100', v['number_colour'])])
ok('the texts lie before the panel', rects[0][6] < texts[0][3])
E.hook[0x8227F428] = lambda e: 0
def really(s):      # how wide the game itself takes it to be
    a = 0x7018B000; E.wr(a, s.encode('utf-16-be') + b'\0\0'); E.call(0x821BC9F0, 0x7018B800, a, 0, 0xFFFF, fargs=(18.0,)); return E.flt(0x7018B800)
del E.hook[0x8227F428]
for s in [v['heading'], '37/100', '100/100'] + [q[k] for q in d['quests'] for k in ('words', 'done', 'next')]: ok('width of %r: %.1f, ours %d' % (s, really(s), Q.width(s)), abs(really(s) - Q.width(s)) < 3)
for q in d['quests']:
    ok('the longest line fits: ' + q['words'], max(really(q['words']) + 12 + really('100/100'), really(q['done']), really(q['next'])) <= wide - 16)
send(Q.message(L, True)); where = []
for _ in range(60): frame(); where.append(rects[0][2])
ok('it comes in from the right and stands: %s ... %.2f' % ([round(x) for x in where[:12:3]], where[-1]), where[0] > right - wide + 200 and all(a >= b for a, b in zip(where, where[1:])) and abs(where[-1] - (right - wide)) < .1)
send(Q.message(L, True)); frame(); frame(); half = rects[0][2]; send(Q.message([('Emun Ohka: rocks', '38/100', False)])); frame()
ok('a rock counted while it comes in does not make it jump', right - wide < rects[0][2] < half and texts[2][0] == '38/100')
five = [('Quest number %d' % i, '%d/100' % i, i == 5) for i in range(1, 6)]; send(Q.message(five)); [frame() for _ in range(60)]; low = max(r[3] + 8 * r[5] for r in rects)
ok('five lines, all shown, above SEGA\'s lines of news (464): ends at %.0f' % low, len(texts) == 11 and low <= 464)
E.wr(E.u(0x828F9680) + 0x27, b'\0'); frame(); ok("the screen's signs hidden: nothing", not texts and not rects); E.wr(E.u(0x828F9680) + 0x27, b'\1')
was = E.u(0x82716BA0); E.w(0x82716BA0, 0); frame(); ok('not online (title, story alone): nothing', not texts and not rects); E.w(0x82716BA0, was)
E.w(ICONS + 0x24, 0xFF); full = E.u(ICONS + 0x24); E.g[1] = 0x7018D000; E.hook[0x8227F428] = lambda e: 0; E.call(E.u(E.u(news) + 8), news); del E.hook[0x8227F428]; ok('a full list of icons stays as it is', E.u(ICONS + 0x24) == full)
send(struct.pack('>I', 5000) + bytes(600)); frame(); ok('a message too long is left alone', len(texts) == 11)
keep = E.rd(state, 1024); send(Q.message(L), 3); ok("a script's own answer (kind 3) goes SEGA's way and touches nothing", E.rd(state, 1024) == keep)
send(b'', 197); ok("the casino's display takes its own", E.rd(state, 1024) == keep)
send(Q.message([])); frame(); ok('no quest: nothing drawn', not texts and not rects)
ok('the stack as before', all(regs))
E.w(Q.HOOK, Q.HOOK_WORD); was = {k: bytes(p) for k, p in E.pg.items()}; send(Q.message(L)); other = sorted(k for k, p in E.pg.items() if bytes(p) != was.get(k) and k not in (P >> 12, 0x7018C, 0x7018D))
ok('a game without the patch: the message changes nothing in it %s' % [hex(k << 12) for k in other], not other)
print('FAILED' if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
