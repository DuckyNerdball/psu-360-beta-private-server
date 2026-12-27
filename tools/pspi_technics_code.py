"""The program's part of the PSP technics: the rows technics-* of sheets/game_patch.json (added 2026-12-26). tools/pspi_technics.py patch writes them; tools/pspi_technics_test.py runs them in the game's own code.
 - technics-again: a technic at a place that hits more than once (Sabarta, Sazonde, Samegid). Sega's update of that class (821EBEB8) hits once when its timer (+0xA8) ends and gives its hit area back (bl 8218D330 at
   821EBEF8). That one call goes to 82709E40 instead: row +4 (object +0x22) is how long, row +0xA (object +0x28) how often, both in 1/30 s; 0 and 0 in every technic of the class the game had, and then it is as before.
 - technics-place: a technic at a place whose reach (row +2) is 0 stands where its entry says, 'up' and 'forward' of the caster (Sabarta 60 ahead, Samegid 30 ahead and 10 up). Sega's class works the two out (821D6968)
   and then goes by the reach alone: on the target, or that far ahead (821EC158). Both calls look at the reach first; every technic of the class the game had has one.
 - technics-number: the program takes the numbers 1 to 56; Samegid is 57. Two more places with 0x39 (8231562C, 8231573C) are tables the computer partners choose by: they never cast it, as before.
 - technics-sound: the sound bank of a technic's number (82029EB0, a word of 16 bits each, FFFF for none): the one of the technic it borrows its sound from."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mag_patch, pc_items as P, unused_weapons as U      # noqa: E401, E402
SRC = "request 2026-12-26 ('there are some exclusive PSPI photon arts'); tools/pspi_technics_code.py; psu_demo.pe, as Infinity's 08A8E890"
HOOK, FREE, AGAIN, AGAIN_END, BANKS = 0x821EBEF8, 0x8218D330, 0x82709E40, 0x82709E80, 0x82029EB0
PLACE, PLACE_END, TARGET, TARGET_FOR, FAR, FAR_FOR = 0x82709F80, 0x8270A000, 0x821EC254, 0x821D5F88, 0x821EC2FC, 0x821D6278
NUMBER = {0x821D85EC: 0x2B0B0039, 0x821D8814: 0x2B0B0039, 0x821D95EC: 0x2B0A0039, 0x821D9EC0: 0x2B0B0039, 0x821DA3D8: 0x2B0B0039, 0x821E426C: 0x2B0A0039, 0x821E4580: 0x2B1E0039, 0x821E4810: 0x2B0B0039, 0x82242BBC: 0x2B0B0039, 0x82242C20: 0x2B0B0039,
          0x822C5228: 0x2B0B0039, 0x822C5488: 0x2B0B0039, 0x823E0B5C: 0x2B0B0039}


def branch(at, to, link=0): return 0x48000000 | (to - at) & 0x3FFFFFC | link


def again():
    """r3 the hit area, r31 the technic"""
    a = mag_patch.Asm(AGAIN, {}); a.d(42, 4, 31, 0x22); a.e(0x2C040000); a.e(0x41810008); a.e(branch(a.at(), FREE))      # lha r4: what is left; nothing asked for: Sega's way
    a.d(42, 5, 31, 0x28); a.e(0x7C852051); a.d(44, 4, 31, 0x22); a.e(0x40810010); a.e(0x54A5083C); a.stw(5, 0xA8, 31); a.e(0x4E800020)      # subf. r4,r5,r4: left; the timer again, 1/30 s -> ticks
    a.mr(3, 31); a.lwz(12, 0, 31); a.lwz(12, 0x24, 12); a.e(0x7D8903A6); a.e(0x4E800420)      # over: the technic's own end (821D6158 stops the effect and gives the area back)
    if a.at() > AGAIN_END: raise SystemExit('the code is too long')
    return b''.join(struct.pack('>I', w) for w in a.w)


def place():
    """two pieces: is there a target, how far ahead (r3 the technic; the second in the frame of 821EC158: +64 the height)"""
    lab = {}
    for _ in range(2):
        a = mag_patch.Asm(PLACE, lab); a.d(42, 11, 3, 0x20); a.e(0x2C0B0000); a.e(0x40820000 | a.L('there') - a.at() & 0xFFFC); a.li(3, 0); a.e(0x4E800020); a.lab('there'); a.e(branch(a.at(), TARGET_FOR))      # lha r11: the reach; bne
        a.lab('far'); a.d(42, 11, 3, 0x20); a.e(0x2C0B0000); a.e(0x40820000 | a.L('reach') - a.at() & 0xFFFC); a.lis(12, 0x8203); a.lfs(0, -0x3C60, 12); a.e(0xEC000032)      # f0 = .1 x .1
        for at in (8, 0xA): a.d(42, 11, 3, at); a.std(11, -8, 1); a.lfd(1, -8, 1); a.e(0xFC200E9C); a.e(0xFC200818); a.e(0xEC210032); a.d(52, 1, 1, 0x64) if at == 8 else a.e(0x4E800020)      # fcfid, frsp, fmuls f1,f1,f0; stfs
        a.lab('reach'); a.e(branch(a.at(), FAR_FOR))
    if a.at() > PLACE_END: raise SystemExit('the code is too long')
    return b''.join(struct.pack('>I', w) for w in a.w), lab['far']


def more():
    """[(name, address, value, as it is, why)] of the technics whose class the game hasn't got: files of their own beside this one, only while the technic is on"""
    out = []; on = {r['name'] for r in json.load(open(os.path.join(P.SHEETS, 'pspi_technics.json'), encoding='utf-8'))['rows'] if r['on']}
    for n, whose in (('ring_beams', ('Foverse', 'Nagrants')), ('diverse', ('Diverse',))):
        if on & set(whose): out += __import__('pspi_technic_' + n).rows()
    return out


def rows():
    s = json.load(open(os.path.join(P.SHEETS, 'pspi_technics.json'), encoding='utf-8')); on = [r for r in s['rows'] if r['on']]; old = {r['name']: (r['family'] - 1) * 10 + r['kind'] + 1 for r in U.load('photon_arts.json') if r['category'] == 'technic'}; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    b = again(); out = [('again-code', AGAIN, b, bytes(len(b)), 'a technic at a place that hits more than once: again after row +0xA, for row +4, both in 1/30 s; 0 in every technic the game had')]
    out.append(('again-hook', HOOK, branch(HOOK, AGAIN, 1), branch(HOOK, FREE, 1), 'called where the class gives its hit area back after one hit'))
    b, far = place(); out += [('place-code', PLACE, b, bytes(len(b)), "a technic at a place with reach 0 stands where its entry says, up and forward of the caster"), ('place-target', TARGET, branch(TARGET, PLACE, 1), branch(TARGET, TARGET_FOR, 1), 'with reach 0 no target draws it'),
                              ('place-far', FAR, branch(FAR, far, 1), branch(FAR, FAR_FOR, 1), 'with reach 0 its place ahead and its height')]
    if any(r['number'] > 56 for r in on): out += [('number-%d' % (i + 1), at, w + 1, w, 'the number 57 (dark, kind 6: Samegid) is a technic too') for i, (at, w) in enumerate(NUMBER.items())]
    bank = lambda n: pe[BANKS - 0x82000000 + 2 * (n - 1):][:2]
    out += [('sound-%d' % r['number'], BANKS + 2 * (r['number'] - 1), bank(old[r['bank_of']]), bank(r['number']), "%s: the sounds of %s" % (r['name'], r['bank_of'])) for r in on]
    return out + more()


def patch():
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + text[len(text.rstrip()):]
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    keep = [r for r in doc['rows'] if not r['id'].startswith('technics-')]; at = max(i for i, r in enumerate(keep) if r['id'].startswith('arts-')) + 1; new, taken = [], {int(r['address'], 16) for r in keep}
    for name, a, v, was, why in rows():
        o = a - 0x82000000; b = isinstance(v, bytes); now = pe[o:o + (len(v) if b else 4)]
        if now != (was if b else struct.pack('>I', was)): raise SystemExit('%08X is not what was read' % a)
        if a in taken: raise SystemExit('%08X: another row writes there' % a)
        new.append({'id': 'technics-' + name, 'type': 'bytes' if b else 'be32', 'address': '0x%08X' % a, 'value': v.hex().upper() if b else '0x%08X' % v, 'max_len': len(now), 'original': now.hex().upper(), 'purpose': why, 'source': SRC})
    doc['rows'] = keep[:at] + new + keep[at:]
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(js())
    print(len(new), 'rows technics-*')
