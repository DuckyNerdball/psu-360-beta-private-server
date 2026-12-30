"""An element of an item's own in its details, as the game's code reads them (added 2026-12-29): 82211E90 turns the server's bytes round, 823E24E0 says whether a type may put the item on, 823E2128 (shield) and 823E1928 (weapon)
fill the item window. Run in tools/ppc_emu.py on what the server really sends (tools/psuteam/testelement/Details.cs, compiled against the exe). With an element an item must be worn by the same types, and show the same rank
and numbers, as without; and the window must show that element and percent.
usage: python -X utf8 tools/item_element_test.py <PSUPrivateServer.exe> [<work folder>]"""
import collections, os, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppc_emu, unused_weapons as U      # noqa: E401, E402
from importlib import import_module      # noqa: E402

CSC = 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe'; D = tempfile.mkdtemp(dir=sys.argv[2] if len(sys.argv) > 2 else None)
try:
    shutil.copy(sys.argv[1], D + '/PSUPrivateServer.exe'); open(D + '/Details.exe.config', 'w').write('<configuration><runtime><gcServer enabled="false"/></runtime></configuration>')
    subprocess.run([CSC, '-nologo', '-out:' + D + '/Details.exe', '-r:' + D + '/PSUPrivateServer.exe', os.path.join(HERE, 'psuteam', 'testelement', 'Details.cs')], check=True, stdout=subprocess.DEVNULL)
    lines = [l.split() for l in subprocess.run([D + '/Details.exe'], check=True, capture_output=True, text=True).stdout.splitlines()]
finally: shutil.rmtree(D, ignore_errors=True)
E = ppc_emu.Emu(None); E.wr(0x82000000, open(os.path.expanduser(U.PROGRAM), 'rb').read())
DB, ITEM, BLOCK, STATS, DET, ARGS, WIN = (0x50A00000 + 0x1000 * i for i in range(7)); E.w(DB + 0x78, DB + 0x800); E.wr(STATS, b'\x7f\xff' * 16)
JOBS = ['Hunter', 'Ranger', 'Force', 'Fighgunner', 'Guntecher', 'Wartecher', 'Fortefighter', 'Fortegunner', 'Fortetecher', 'Protranser', 'Acrofighter', 'Acrotecher', 'Fighmaster', 'Gunmaster', 'Masterforce', 'Braver']


def item(code, element, percent):
    """The bag slot's own entry: the element at +0x14, its percent at +0x15 (823DF380, 823DF438)"""
    E.wr(ITEM, struct.pack('>I', 0x100) + bytes.fromhex(code) + bytes(0x18)); E.w(ITEM + 0x14, element, 1); E.w(ITEM + 0x15, percent, 1)


def read(code, element, percent, detail):
    item(code, element, percent); E.wr(DET, bytes.fromhex(detail)); E.call(0x82211E90, DET, int(code[:2], 16)); worn = []
    if code[:2] == '02':
        for job in range(16):
            E.wr(BLOCK + 0x40, bytes([0, 0, job])); E.w(ARGS, ITEM + 4); E.w(ARGS + 4, BLOCK); E.w(ARGS + 8, STATS); E.w(ARGS + 12, DET); E.w(ARGS + 16, 0); E.w(ARGS + 20, 0)
            worn.append(E.call(0x823E24E0, DB, ARGS) & 0xFFFFFFFF == 0)
    E.wr(WIN, bytes(0x40)); E.call(0x823E2128 if code[:2] == '02' else 0x823E1928, WIN, DET + 4, ITEM); w = bytearray(E.rd(WIN, 0x20)); at = (9, 10) if code[:2] == '02' else (0x13, 0x14)
    seen = (w[at[0]] & (0xF if code[:2] == '02' else 0xFF), w[at[1]]); w[at[0]] &= 0xF0 if code[:2] == '02' else 0; w[at[1]] = 0
    return tuple(worn), bytes(w), seen


base, bad, n, shut, opened = {}, collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
for code, e, p, full, slot in lines:
    e, p = int(e), int(p); kind = 'shield' if code[:2] == '02' else 'gun' if 14 <= int(code[2:4], 16) <= 23 else 'other weapon'
    if e == 0: base[code] = read(code, 0, 0, full); own = None; continue
    n[kind] += 1; got = read(code, e, p, full); wrong = []
    if full[8:] != slot[8:]: wrong.append('window and floor differ')
    if got[0] != base[code][0]:
        wrong.append('may wear')
        for j in range(16): shut[JOBS[j]] += base[code][0][j] and not got[0][j]; opened[JOBS[j]] += got[0][j] and not base[code][0][j]
    if got[1] != base[code][1]: wrong.append('window' + (': rank' if kind == 'shield' and got[1][9] != base[code][1][9] else ''))
    if got[2] != (e, p): wrong.append('element shown %s' % (got[2],))
    for w in wrong: bad[kind + ', ' + w] += 1
print('%s: %s, each with six elements at eight percents; %s' % ('PASS' if not bad else 'FAIL', ', '.join('%d %s%s' % (len({l[0] for l in lines if l[1] == '0' and k == ('shield' if l[0][:2] == '02' else 'gun' if 14 <= int(l[0][2:4], 16) <= 23 else 'other weapon')}), k, 's') for k in n),
      'worn by the same types, same rank and numbers, own element and percent in the window' if not bad else dict(bad)))
if shut or opened: print('  of %d shield cases, refused to: %s; let in by mistake: %s' % (n['shield'], {k: v for k, v in shut.items() if v}, {k: v for k, v in opened.items() if v}))
sys.exit(bool(bad))
