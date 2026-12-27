"""The PSP games' bullets in the unchanged program (added 2026-12-27; tools/ppc_emu.py). 1. One's own: 821E3428 takes the row of every kind below 16 from the bag. 2. Another player's, also in a game that has none of our files:
S2C 0A01 (82213198 -> 821D8148) brings the row's bytes and no number, 821E32B0 gives just these back to the shot. 3. The light (821C9610) goes by gun and element: the same as our own bullet without an element.
usage: python -X utf8 tools/pspi_bullets_test.py"""
import json, os, struct, sys, time
sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppc_emu, pc_items as P      # noqa: E401, E402
PE = open(os.path.expanduser('~/psu-work/xex/psu_demo.pe'), 'rb').read(); ROWS = json.load(open(os.path.join(P.SHEETS, 'pspi_bullets.json'), encoding='utf-8'))['rows']; OURS = [r for r in json.load(open(os.path.join(P.SHEETS, 'photon_arts.json'), encoding='utf-8'))['rows'] if r['category'] == 'bullet']
W, VT, PL, TAB, MSG, MGR, BAG, OUT, LINK = [0x50000000 + 0x4000 * i for i in range(9)]; bad = n = 0
def ok(what, good, x=''):
    global bad; bad += not good; print('ok  ' if good else 'BAD ', what, '' if good else x)


ONE = ppc_emu.Emu(None); ONE.wr(0x82000000, PE)
def emu(mine, code):
    E = ONE; E.hook.clear(); E.wr(W, bytes(0x20000)); c = bytes.fromhex(code); E.w(W, VT); E.w(W + 0x24, 0x77); E.w(W + 0x30, 0x1234); E.w(VT + 0x88, VT + 0x800); E.wr(LINK, c[1:4]); E.hook[VT + 0x800] = lambda e: LINK; E.w(0x828F878C, MGR); E.w(MGR + 0x714, TAB)
    E.hook[0x825EAB98] = lambda e: 0; E.hook[0x8222DC10] = lambda e: PL; E.hook[0x822334A8] = lambda e: mine; E.w(PL + 0x338, 0x9001); E.wr(BAG, c + bytes(4)); E.w(BAG + 8, 0)
    E.hook[0x821C7BD0] = lambda e: BAG; E.w(0x828F8744, BAG + 0x1000); E.w(BAG + 0x1090, BAG + 0x2000); E.w(BAG + 0x1098, BAG + 0x3000); return E


for r in OURS:
    t = r['tiers'][0]; data = bytes.fromhex(t['head'] + t['pairs']); row = struct.pack('>HHI', t['attack'], t['accuracy'], 0) + data + bytes(0x10)
    # the player's own: 823DCBE0 looks the art up in the list he was sent; its answer is the place, here 5
    E = emu(1, r['code']); asked = []; E.hook[0x823DCBE0] = lambda e: asked.append(E.rd(e.g[4] + 4, 4)) or 5; E.wr(BAG + 0x3000 + 5 * 0x30, row); got = E.call(0x821E3428, W, OUT) & 0xFFFFFFFF; one = asked and asked[0][:3] == bytes.fromhex(r['code'])[:3] and got and E.rd(got, 0x20) == row[:0x20]
    # another's: the packet, then what the shot asks for
    E = emu(0, r['code']); E.w(MSG + 0x10, 0x9001); E.w(MSG + 0x34, 0x1234); E.wr(MSG + 0x38, bytes([1, 3, 0, 0, 2, 0, 0, 0])); E.wr(MSG + 0x40, data + bytes(0x10)); E.call(0x82213198, MSG); q = E.call(0x821E32B0, W, OUT) & 0xFFFFFFFF; two = q and E.rd(q, 0x18) == data
    n += 1; ok('%s (kind %d): one\'s own from the bag, another\'s as it was sent' % (r['name'], r['kind']), one and two, (one, two, hex(got), hex(q))) if r['kind'] > 7 or not (one and two) else None
print(n, 'bullets, ours and new')
names = {}
for r in OURS:
    head = bytes.fromhex(r['tiers'][0]['head'])
    if head[6] not in (0, 7): continue
    E = ONE; E.hook.clear(); E.w(W + 0xA, head[6], 1); E.w(W + 0x2E, r['family'], 1); E.w(W + 0x31, 0, 1); E.hook[0x821DF548] = E.hook[0x821DF568] = lambda e: W; E.hook[0x821A5310] = lambda e: 0; E.hook[0x8239E120] = lambda e: W; E.hook[0x823DF1D0] = lambda e: 0; seen = []
    E.hook[0x8234DBB8] = lambda e: seen.append(E.rd(e.g[3] & 0xFFFFFFFF, 40).split(b'\0')[0].decode()) or 1
    for part in (0, 1, 2): E.call(0x821C9610, W, part, OUT)
    names[r['name']] = (r['family'], r['kind'], tuple(seen))
for f in range(14, 24):
    new = {v[2] for k, v in names.items() if v[0] == f and v[1] > 8}; ok('gun %d: the new ones fly with %s' % (f, ', '.join(sorted(next(iter(new)))) if new else 'nothing'), len(new) == 1 and next(iter(new)), new)
print('ALL PASS' if not bad else '%d BAD' % bad)
