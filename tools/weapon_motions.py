"""Four weapons of the game move in the hand again as in AOTI (added 2026-12-30): Ryo-Sabed, Murasamera (a part turns once in 3.3 seconds), Rod (1.7 seconds) and Koltova Gun (it breathes, 0.8 seconds). Their models came
from AOTI with the weapon imports of 0.6.371, the motion for the rest among them, under AOTI's name (<model>_00.ynm); the beta asks for <model>.ynm only (821CBE40), so they stood still. AOTI's program plays that
motion over and over while the weapon is held (4F0E80, tools/aoti_weapon_motions.json); the other installed weapons with a motion of AOTI's stand still at rest there too (Van Brella, Holy Ray, Falclaw ...).
Only the motion's name in the pack's list of files changes, inside xf_ItemWeaponAll.afs: no byte moves. The first copy of the file and what was done lie in DATA/Weapon motions backup.

usage: python -X utf8 tools/weapon_motions.py release <folder>             the release: weapons.json with the names and the sums; the game is only filled from there
       python -X utf8 tools/weapon_motions.py check <folder> [--data <DATA>]
       python -X utf8 tools/weapon_motions.py go    <folder> [--data <DATA>] [--locked]
       python -X utf8 tools/weapon_motions.py undo  <folder> [--data <DATA>] [--locked]"""
import json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pc_items as P, pspi_clothes as C, unused_weapons as U      # noqa: E401, E402

KEPT, NOTE = 'Weapon motions backup', 'made.json'
WEAPONS = {'01060701': ('Ryo-Sabed', {'wp_xxx_sa_nw_07_37_l_00.ynm': 'wp_xxx_sa_nw_01_13_l.ynm', 'wp_xxx_sa_nw_07_37_r_00.ynm': 'wp_xxx_sa_nw_01_13_r.ynm'}),
           '01090701': ('Murasamera', {'wp_xxx_sa_nw_07_37_00.ynm': 'wp_xxx_sa_nw_02_14_r.ynm'}), '01180000': ('Rod', {'wp_xxx_ro_pl_01_21_r_00.ynm': 'wp_xxx_ro_nw_01_14_r.ynm'}),
           '01110703': ('Koltova Gun', {'wp_xxx_gr_un_03_19_r_00.ynm': 'wp_xxx_gr_un_02_08_r.ynm'})}
HEAD, ENTRY, NAME, ROOM = 0x30, 0x60, 0x10, 0x20      # a pack's list of files (825EBDD8)


def renamed(raw, names):
    """The pack with other names for some of its files; the list only."""
    out = bytearray(raw); n = nbl.part(raw)['n']; have = [bytes(raw[HEAD + ENTRY * i + NAME:HEAD + ENTRY * i + NAME + ROOM]).split(b'\0')[0].decode() for i in range(n)]
    for a, b in names.items():
        if have.count(a) != 1 or b in have or len(b) >= ROOM: raise SystemExit('%s cannot become %s' % (a, b))
        at = HEAD + ENTRY * have.index(a) + NAME; out[at:at + ROOM] = b.encode().ljust(ROOM, b'\0')
    back = nbl.part(bytes(out)); same = [names.get(x, x) for x in have]
    if [f['name'] for f in back['files']] != same or back['body'] != nbl.part(raw)['body'] or sum(x != y for x, y in zip(out, raw)) > ROOM * len(names): raise SystemExit('read back wrong')
    return bytes(out)


def release(to):
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    g = U.Game(P.DATA); datas = C.afs_read(g.raw[U.AFS])[0]; out = []
    for c, (name, names) in WEAPONS.items():
        slot = g.model(c[:4] + '%02x' % g.row(c)[2] + c[6:])[0]; new = renamed(datas[slot], names)
        if (g.text('AE', c) or '').strip() != name: raise SystemExit('%s is %r here' % (c, g.text('AE', c)))
        out.append({'code': c, 'name': name, 'slot': slot, 'names': names, 'before': C.sha(datas[slot]), 'after': C.sha(new)})
    os.makedirs(to); json.dump({'version': os.path.basename(to), 'weapons': out}, open(os.path.join(to, 'weapons.json'), 'w', encoding='utf-8'), indent=1); print(len(out), 'weapons in', to)


def holds(raw, w):
    """The release's sum the pack stands for, told by the names it is about: tools/second_motion.py names other motions in the same pack."""
    if nbl.part(raw, 0, None, False) is None: return None
    have = [bytes(raw[HEAD + ENTRY * i + NAME:HEAD + ENTRY * i + NAME + ROOM]).split(b'\0')[0].decode('latin1') for i in range(struct.unpack_from('>I', raw, 12)[0])]
    return w['after'] if all(b in have and a not in have for a, b in w['names'].items()) else w['before'] if all(a in have and b not in have for a, b in w['names'].items()) else None


def entries(b):
    n = struct.unpack_from('<I', b, 4)[0]; return [struct.unpack_from('<II', b, 8 + 8 * i) for i in range(n)]


def main():
    a = sys.argv[1:]; what = a[0] if a else ''
    if what not in ('release', 'check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    folder = os.path.abspath(a[1]).replace('\\', '/')
    if what == 'release': return release(folder)
    data = os.path.abspath(a[a.index('--data') + 1]).replace('\\', '/') if '--data' in a else P.DATA; P.DATA = data; W = json.load(open(os.path.join(folder, 'weapons.json'), encoding='utf-8'))['weapons']
    path, kept = os.path.join(data, U.AFS), os.path.join(data, KEPT); raw = open(path, 'rb').read(); E = entries(raw); have = [holds(raw[E[w['slot']][0]:sum(E[w['slot']])], w) for w in W]
    say = {w['name']: 'moves' if h == w['after'] else 'stands still' if h == w['before'] else 'IS ANOTHER MODEL' for w, h in zip(W, have)}
    if what == 'check': print('\n'.join('%s: %s' % x for x in say.items())); sys.exit(any(x != 'moves' for x in say.values()))
    if 'IS ANOTHER MODEL' in say.values(): raise SystemExit('nothing changed: ' + ', '.join('%s %s' % x for x in say.items()))
    if P.game_running() and C.is_game(data): raise SystemExit('close the game first (it reads these files when it starts)')
    note = P.read_json(os.path.join(kept, NOTE), {})
    with U.Locks(data, '--locked' not in a):
        raw = open(path, 'rb').read(); out = bytearray(raw)
        for w, h in zip(W, have):
            o, s = E[w['slot']]; names = w['names'] if what == 'go' else {b: x for x, b in w['names'].items()}
            if h == w['before' if what == 'go' else 'after']: out[o:o + s] = renamed(raw[o:o + s], names)
        out = bytes(out); first = os.path.join(kept, U.AFS)
        if [holds(out[E[w['slot']][0]:sum(E[w['slot']])], w) for w in W] != [w['after' if what == 'go' else 'before'] for w in W]: raise SystemExit('nothing changed: the result is not the release\'s')
        if out == raw: print('nothing to do'); return
        if what == 'go' and not note: os.makedirs(kept, exist_ok=True); shutil.copy(path, first); json.dump({'before': C.sha(raw), 'after': C.sha(out)}, open(os.path.join(kept, NOTE), 'w'))
        C.write(data, {U.AFS: out}, {U.AFS: raw}); back = open(path, 'rb').read()
        if back != out or sum(x != y for x, y in zip(back, raw)) > 5 * ROOM: raise SystemExit('read back wrong')
        if what == 'undo': print('the very bytes from before' if note.get('before') == C.sha(back) else 'the four names are as before; the file has other changes since'); shutil.rmtree(kept, ignore_errors=True)
        print('written: %s, read back: %d of %d weapons %s' % (U.AFS, len(W), len(W), 'move' if what == 'go' else 'stand still'))


if __name__ == '__main__': main()
