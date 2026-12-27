"""A learned photon art goes back into its disc, as in AOTI (added 2026-12-27; approved with "the disk keeps the art's level").

usage: python -X utf8 tools/art_to_disc.py patch                               the rows arts-disc-* of sheets/game_patch.json, then tools/gen.py
       python -X utf8 tools/art_to_disc.py check | go | undo [--data <DATA folder>]      AOTI's two lines at the end of WindowText group 1 in ga_Text_AE, F and G (close the game first)

The list of photon arts in the menu (82292310 -> 82291828) takes a function for a pick, which Sega leaves out there; the list for a disk that needs a place has one (8227AEB0 puts 8227ABC0 into it). Now the menu's list has one too,
built like that: is the art linked, it says so; else it asks (82299B20), and on yes it closes the list and sends C2S 0105 with action 12h, AOTI's number: +34 0, +35 12h, +36 the art's place, +38 its code (as 82246488 sends a
learned disk). The server does the rest (server/Servers/LobbyArtDiscs.cs). Without the new lines the game asks with its own "Remove this photon art?" (group 1, 62h)."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, pack_check, pc_items as P, unused_weapons as U      # noqa: E401, E402
CODE, CODE_END, HOOK, LIST, ACTION, ASK, LINKED, OLD_ASK = 0x82709610, 0x82709800, 0x82292378, 0x82291828, 0x12, 285, 286, 0x62
LINES = {'AE': ['Do you want to return this\nphoton art to the disc?', 'Linked photon arts cannot be returned to the disc.'], 'F': ['Remettre cet art du\nphoton sur son disque ?', 'Un art du photon lié ne peut pas redevenir un disque.'],
         'G': ['Diese Photon-Kunst\nwieder zur Disc machen?', 'Integrierte Photon-Künste können nicht zur Disc werden.']}
SRC = "coordinator 2026-12-26: 'An art back into its disc, as in AOTI: yes'; tools/art_to_disc.py; psu_demo.pe, AOTI PSUC.exe 005404C0, 005303B0"


def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def assemble(lab):
    a = mag_patch.Asm(CODE, lab); L = lambda n: lab.get(n, a.at()); call = lambda to: a.e(branch(a.at(), to, 1)); go = lambda to: a.e(branch(a.at(), to if isinstance(to, int) else L(to))); beq = lambda n, cr=0: a.e(0x41820000 | cr << 18 | L(n) - a.at() & 0xFFFC)
    def method(obj, off): a.mr(3, obj); a.li(11, off); call(L('method'))
    def text(n): a.li(5, n); a.li(4, 1); a.li(3, 0xD); call(0x8226CDA0)
    a.lab('method'); a.lwz(12, 0, 3); a.e(0x7D8C582E); a.e(0x7D8903A6); a.e(0x4E800420)      # lwzx r12,r12,r11; mtctr r12; bctr: the object's function at r11
    # the menu's list opens (r3 the window, r4 what it is to be): a function for a pick, as 8227AEB0 has it
    a.lab('open'); a.addr(11, L('pick')); a.stw(11, 0x20, 4); a.li(11, 2); a.stb(11, 0x1C, 4); go(LIST)
    # an art was picked (r3 the list's number): as 8227ABC0
    a.lab('pick'); a.e(0x7D8802A6); a.stw(12, -8, 1); a.std(31, -0x10, 1); a.stwu(1, -0x60, 1); call(0x8226BBB0); a.mr(31, 3); a.cmplwi(31, 0); beq('out'); method(31, 0xF8); a.mr(4, 3); method(31, 0xDC)
    a.cmplwi(3, 0); beq('out'); a.lhz(11, 0x2C, 3); a.cmplwi(11, 0x45C); beq('linked')
    text(ASK); a.cmplwi(3, 0); a.e(0x40820000 | L('ask') - a.at() & 0xFFFC); text(OLD_ASK)
    a.lab('ask'); a.mr(4, 3); a.addr(5, L('yes')); a.li(6, 0); a.li(7, 1); a.mr(3, 31); call(0x82299B20); go('out')
    a.lab('linked'); text(LINKED); a.mr(4, 3); a.lis(11, 0x8290); a.lwz(3, -0x6C40, 11); a.li(5, 0); call(0x82294530)      # shows nothing if the line is not there
    a.lab('out'); a.addi(1, 1, 0x60); a.lwz(12, -8, 1); a.e(0x7D8803A6); a.ld(31, -0x10, 1); a.e(0x4E800020)
    # yes (r3 the question's number): as 82279918, then as 82246488
    a.lab('yes'); a.e(0x7D8802A6); call(0x8263A584); a.stwu(1, -0xC0, 1); call(0x8226BBB0); a.cmplwi(3, 0); beq('end'); a.lwz(28, 0x14, 3); a.cmplwi(28, 0); beq('end'); a.lwz(29, 0x14, 28); a.cmplwi(29, 0); beq('end')
    method(29, 0xD0); a.stw(3, 0x50, 1); a.addi(3, 1, 0x50); call(0x8228AF28); a.mr(27, 3); a.lis(11, 0x8290); a.lwz(30, -0x6C40, 11); a.cmplwi(30, 0); beq('end')
    a.mr(4, 27); a.mr(3, 30); call(0x8222CF90); a.cmplwi(3, 0); beq('end'); a.lwz(31, 4, 3); method(28, 0x24); a.std(3, 0x50, 1); a.addi(3, 1, 0x50); call(0x8227BA10)
    a.addi(3, 1, 0x50); call(0x821CF748); a.lwz(11, 0x338, 30); a.stw(11, 0x7C, 1); method(30, 0x28); a.stw(3, 0x80, 1); a.li(11, ACTION); a.li(10, 0); a.stb(10, 0x84, 1); a.stb(11, 0x85, 1); a.stb(27, 0x86, 1); a.stw(31, 0x88, 1)
    a.addi(3, 1, 0x50); call(0x8220C148); a.li(4, 0x3C); a.mr(3, 30); call(0x82243650)
    a.lab('end'); a.addi(1, 1, 0xC0); go(0x8263A5D4)
    return a


def code():
    lab = {}
    for _ in range(3): a = assemble(lab)
    if a.at() > CODE_END: raise SystemExit('too long: %X' % a.at())
    return b''.join(struct.pack('>I', w) for w in a.w), lab


def rows():
    b, lab = code(); return [('code', CODE, b, bytes(len(b)), "the menu's list of photon arts: a pick asks whether the art goes back into its disc"), ('hook', HOOK, branch(HOOK, lab['open'], 1), branch(HOOK, LIST, 1), "82292310, the menu's list of photon arts opens")]


def patch():
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read(); js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + text[len(text.rstrip()):]
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    keep = [r for r in doc['rows'] if not r['id'].startswith('arts-disc-')]; at = max(i for i, r in enumerate(keep) if r['id'].startswith('technics-')) + 1; new = []
    for n, a, v, was, why in rows():
        b = isinstance(v, bytes); w = was if b else struct.pack('>I', was)
        if pe[a - 0x82000000:a - 0x82000000 + len(w)] != w: raise SystemExit('%08X is not what was read' % a)
        new.append({'id': 'arts-disc-' + n, 'type': 'bytes' if b else 'be32', 'address': '0x%08X' % a, 'value': v.hex().upper() if b else '0x%08X' % v, 'max_len': len(w), 'original': w.hex().upper(), 'purpose': why, 'source': SRC})
    doc['rows'] = keep[:at] + new + keep[at:]; open(path, 'w', encoding='utf-8', newline='').write(js()); print(len(new), 'rows arts-disc-*,', len(code()[0]), 'bytes of code')


def files(what, data):
    if what != 'check' and P.game_running(): raise SystemExit('the game is running: close it first')
    for l, lines in LINES.items():
        p = os.path.join(data, 'ga_Text_%s.nbl' % l); raw = open(p, 'rb').read(); fs = P.read_nbl(p); f = next(x for x in fs if x.name == 'WindowText_%s.bin' % l); gs = P.text_groups(bytes(f.d)); there = gs[1][ASK:ASK + 2] == lines
        if P.pack_nbl(fs) != raw: raise SystemExit(p + ' does not come out the same unchanged: not touched')
        if what == 'check' or there == (what == 'go'): print('ga_Text_%s: %s' % (l, 'the two lines are in' if there else 'without the two lines')); continue
        if what == 'go':
            if len(gs[1]) != ASK: raise SystemExit('ga_Text_%s: group 1 has %d lines, not %d; nothing changed there' % (l, len(gs[1]), ASK))
            gs[1] += lines; P.backup(os.path.basename(p)) if os.path.abspath(P.DATA) == os.path.abspath(data) else None
        else: del gs[1][ASK:ASK + 2]
        f.d = bytearray(P.text_write(bytes(f.d), gs)); new = P.pack_nbl(fs); bad = pack_check.problems(new)
        if bad: raise SystemExit('ga_Text_%s: %s' % (l, bad))
        open(p, 'wb').write(new); back = P.text_groups(bytes(next(x for x in P.read_nbl(p) if x.name == f.name).d)); print('ga_Text_%s: %s' % (l, ('in' if what == 'go' else 'out') if back == gs else 'READ BACK WRONG'))


if __name__ == '__main__':
    a = sys.argv[1:]; data = a[a.index('--data') + 1] if '--data' in a else P.DATA
    if a[:1] == ['patch']: patch()
    elif a and a[0] in ('check', 'go', 'undo'): files(a[0], data)
    else: raise SystemExit(__doc__)
