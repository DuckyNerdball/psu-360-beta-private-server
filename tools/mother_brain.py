"""Mother Brain on Dulk Fakis's program: three files of her own beside the game's (added 2026-12-27; the user: 'for the mission im in where is motherbrain the boss?', 'Build her').

Sega made her the same way: in Infinity her class (row 14, 08CFDBA4) is Dulk Fakis's first form with another table of parts, and the 360's Ambition of the Illuminus has her files. This puts those files under the names his loader
asks for (82714660 rows 4, 5 and 6), so that sheets/boss_looks.json and its patch only change three file names and the table of parts:
  su_boss_motherbrain_body.nbl       her body (AOTI's su_boss_motherbrain.nbl)
  su_boss_motherbrain_arms.nbl       arms, motions, effects, numbers and think (AOTI's su_boss_motherbrain_arm.nbl). She has one arm for both sides, with the right one's bone names; the program asks the left one for L_ names
                                     (ctor 82143118 on, ParamLocal), so the left one is a copy with those, and her ParamLocal's points on part 1 (the left arm) name them. Her two flying machines (parts 5 and 6 of Infinity's table) need
                                     program code the beta lacks: their two hit points at the end of ParamLocal's list are left off
  su_boss_motherbrain_tentacle.nbl   her tentacle (AOTI's su_boss_motherbrain_tt.nbl)
Models, bones, pictures and motions are byte for byte AOTI's; only names change. Dulk Fakis's own files and every other boss's stay as they are.
usage: python -X utf8 tools/mother_brain.py build <folder holding AOTI's su_boss_motherbrain*.nbl> <new folder>
       python -X utf8 tools/mother_brain.py check | go | undo <that folder> --data <the game's DATA folder>"""
import hashlib, json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl, pspi_enemies as P                                           # noqa: E402
FILES = ('su_boss_motherbrain_body.nbl', 'su_boss_motherbrain_arms.nbl', 'su_boss_motherbrain_tentacle.nbl')
SOURCES, BESIDE, KEPT = ('su_boss_motherbrain.nbl', 'su_boss_motherbrain_arm.nbl', 'su_boss_motherbrain_tt.nbl'), 'su_boss_dulkfakis1_arm.nbl', 'Mother Brain backup'
ARM, HITS, BITS = 'en_xxx_1rmom_R_long_arm_b', 19, (5, 6)
u = lambda b, o: struct.unpack_from('>I', b, o)[0]
text = lambda b, o: bytes(b[o:b.index(0, o)]).decode('latin1')


def new_name(n):
    """The name his loader has for a file of hers."""
    for a, b in ((ARM + '.ynv', ARM + '.ynv'), (ARM, 'en_xxx_1udkf_R_long_arm_b'), ('en_xxx_1rmom', 'en_xxx_1udkf'), ('en_xxx_mtent', 'en_xxx_shokushu'), ('MotTblMotherBrain', 'MotTblDulkFakis1'), ('ParamLocalMotherBrain', 'ParamLocalDulkFakis_1'),
                 ('ParamServerMotherBrain', 'ParamServerDulkFakis_1'), ('ThinkMotherBrain', 'ThinkDulkFakis1')):
        if n.startswith(a): return b + n[len(a):]
    return n.replace('en_xxx_MM1', 'en_xxx_DF1').replace('_mtent.ynm', '_tent.ynm')


def motions(b, known):
    """A motion table with the renamed motions' hashes: rows of 24 bytes, the first word the name's (821F7958)."""
    o = bytearray(b); r = u(b, 8); rows, n = u(b, r), b[r + 4]
    for k in range(n):
        h = u(b, rows + 24 * k); struct.pack_into('>I', o, rows + 24 * k, known[h])
    return bytes(o)


def left_bones(b):
    """The arm's bone names for the left one: R_long_arm_b_01 -> L_long_arm_b_01 and so on, each as long as it was."""
    o = bytearray(b); r = u(b, 8); at = u(b, r + 8)
    for k in range(u(b, r + 4)):
        p = u(b, at + 8 * k + 4); n = text(b, p); m = n.replace('R_long_arm_b', 'L_long_arm_b').replace('Point_Larm_R_', 'Point_Larm_L_'); o[p:p + len(m)] = m.encode()
    return bytes(o)


def points(b, at):
    """ParamLocal: hit points (0x40 each) and attack shapes (0x58) name a part and a bone twice, at +0xC / +0x10 and +0x24 / +0x28. Those of part 1 get L_ names, the flying machines' points go (they stand last)."""
    o, at = bytearray(b), sorted(at); r = u(b, 8); hits, n, shapes, m = u(b, r + 4), u(b, r + 8), u(b, r + 12), u(b, r + 16); names = {}
    if n != HITS or [u(b, hits + 0x40 * k + 0xC) for k in (n - 2, n - 1)] != list(BITS): raise SystemExit('ParamLocal: not the list this was made for')
    struct.pack_into('>I', o, r + 8, n - 2); new = []
    for base, size, count in ((hits, 0x40, n - 2), (shapes, 0x58, m)):
        for k in range(count):
            for part, bone in ((0xC, 0x10), (0x24, 0x28)):
                q = base + size * k + bone
                if q in at and u(b, base + size * k + part) == 1:
                    old = text(b, u(b, q))
                    if not old.startswith('R_long_arm_b'): raise SystemExit('part 1 on ' + old)
                    new.append((q, 'L' + old[1:]))
    for q, name in new:
        if name not in names: names[name] = len(o); o += name.encode() + b'\0'; o += bytes(-len(o) % 4)
        struct.pack_into('>I', o, q, names[name])
    o += bytes(-len(o) % 16); struct.pack_into('<I', o, 4, len(o) - 8); return bytes(o), at


def convert(raw):
    """One archive of hers -> ours: the same files in the same order under the new names, the left arm behind the right one, the pictures as they are."""
    files, key = P.unpack(raw); hashes = {P.mhash(n): P.mhash(new_name(n)) for _, n, _, _, _ in files if n.endswith('.ynm')}; hashes.update({P.mhash(n): P.mhash(new_name(n)) for n in OTHER}); out = []
    for ident, n, b, at, sub in files:
        if n.startswith('MotTblMotherBrain') and 'Bit' not in n: b = motions(b, hashes)
        if n.startswith('ParamLocal'): b, at = points(b, at)
        out.append(P.entry(new_name(n), b, at) if n.startswith('ParamLocal') else (ident, new_name(n), b, list(at), sub))      # only this one changes its length
        if n.startswith(ARM) and n[len(ARM):] in ('.ynj', '.yna', '.ynt'): out.append((ident, 'en_xxx_1udkf_L_long_arm_b' + n[len(ARM):], left_bones(b) if n.endswith('.yna') else b, list(at), sub))
    n, _, _, c, p = struct.unpack_from('>5I', raw, 8); page = lambda x: P.up(x, 0x800); tail = raw[page(n) + page(c) + page(p):]
    o = bytearray(P.pack(out, [], key)); o[0x20:0x30] = raw[0x20:0x30]; return bytes(o) + tail


OTHER = ['en_xxx_%s_mtent.ynm' % x for x in ('stay', 'app', 'die', 'dmg_add', 'breath_pr_lp', 'breath_loop')]      # the tentacle's motions are in its own archive, their table in the arms'


def build(source, folder):
    made = {}; os.makedirs(os.path.join(folder, 'build'), exist_ok=True)
    for src, f in zip(SOURCES, FILES):
        raw = open(os.path.join(source, src), 'rb').read(); d = convert(raw); open(os.path.join(folder, 'build', f), 'wb').write(d)
        made[f] = {'sha256': hashlib.sha256(d).hexdigest(), 'size': len(d), 'from': src, 'from_sha256': hashlib.sha256(raw).hexdigest()}; print(f, len(d), 'bytes, sha256', made[f]['sha256'])
    json.dump(made, open(os.path.join(folder, 'build', 'made.json'), 'w'), indent=1)


def install(what, folder, data):
    made = json.load(open(os.path.join(folder, 'build', 'made.json'))); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None; kept = os.path.join(data, KEPT)
    if not os.path.isfile(os.path.join(data, BESIDE)): raise SystemExit(data + " is not the game's DATA folder")
    for f, m in made.items():
        if sha(os.path.join(folder, 'build', f)) != m['sha256']: raise SystemExit(f + ' is not what the build made: nothing done')
    state = {f: sha(os.path.join(data, f)) for f in made}
    if what == 'check':
        for f in made: print(f + (': in, as built' if state[f] == made[f]['sha256'] else ': another one is in' if state[f] else ': not in'))
        return
    import pc_items
    if pc_items.game_running(): raise SystemExit('the game is running: close it first')
    for f in made:
        to = os.path.join(data, f)
        if state[f] and state[f] != made[f]['sha256']: os.makedirs(kept, exist_ok=True); b = os.path.join(kept, state[f][:12] + ' ' + f); os.path.isfile(b) or shutil.copy2(to, b)      # one that isn't this build's
        if what == 'go' and state[f] != made[f]['sha256']: shutil.copyfile(os.path.join(folder, 'build', f), to + '.new'); assert sha(to + '.new') == made[f]['sha256']; os.replace(to + '.new', to)
        if what == 'undo' and state[f]: os.remove(to)
    print('in' if what == 'go' else 'out again: Dulk Fakis stands in her place')


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'build': build(*sys.argv[2:])
    elif len(sys.argv) == 5 and sys.argv[1] in ('check', 'go', 'undo') and sys.argv[3] == '--data': install(sys.argv[1], sys.argv[2], sys.argv[4])
    else: raise SystemExit(__doc__)
