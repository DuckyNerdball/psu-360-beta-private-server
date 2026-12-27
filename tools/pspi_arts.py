"""Photon arts of Phantasy Star Portable 2 and its Infinity as real arts of the beta (added 2026-12-26: 'there are some exclusive PSPI photon arts for weapons, lets import those buddy'). Dev tool, never shipped.
Which ones, their numbers, texts and where each comes from: sheets/pspi_arts.json. on: 1 = the art is in this batch.

usage: python -X utf8 tools/pspi_arts.py numbers <scratch>             the sheet's numbers from Infinity's (rule below); writes sheets/pspi_arts.json
       python -X utf8 tools/pspi_arts.py make    <scratch> <folder>    <folder>/arts.json, effects/*.nbl, moves/*.ynm: what go writes
       python -X utf8 tools/pspi_arts.py release <folder> <version>    copied once to E:/PSU backups/pspiarts-release/<version>; the game is only ever filled from there
       python -X utf8 tools/pspi_arts.py check   <folder> [--data <DATA>]       what is in, what go would do; changes nothing
       python -X utf8 tools/pspi_arts.py go      <folder> [--data <DATA>]       adds what is missing to the game files as they are now
       python -X utf8 tools/pspi_arts.py undo    <folder> [--data <DATA>] [--held-checked]      takes out only what go put in
       python -X utf8 tools/pspi_arts.py patch                        the rows arts-turns-* of sheets/game_patch.json, and which arts have more than four parts (arts-parts6-code)
       python -X utf8 tools/pspi_arts.py sheets                       their rows in photon_arts, item_details, item_values, item_catalog, shops, shop_items (then tools/gen.py, build the server)
<scratch>/pspi/skill_FF_K holds an art's effect archive unpacked, <scratch>/anim/tex/skill_FF_K its pictures as .png, <scratch>/moves its .nom files, <scratch>/skills.json its numbers and events
(E:/psu-work/pspiarts/work/scratch.py and skills_json.py, read only on the disc).

What an art needs in the game's files (tools/aoti_arts.py found it; nothing new in the program is needed):
 - ga_ItemParam.nbl: 3 tier rows in itemSkillParam, events in itemSkillEffect, a row in itemTechList, the disk's rarity in itemCommonInfo; xf_ItemShopData.afs: its price;
 - xf_ItemTechAll.afs: the effect archive, a new entry at the end. The program names an effect's parts from a table of its own (821D88B8), but looks the name up only in the art's own archive (821A5B90):
   so our parts carry names that stand in that table already (PART_NAMES), and no game patch row is needed;
 - xf_PlyMotActDat.afs: the moves; ga_tbl.nbl and ga_PlyCommon.nbl: their rows in MotTbl (slot 23 + 3 x kind) with the hit timing;
 - ga_Text_AE/F/G and xf_ItemExplaneTex_AE/F/G: name and explanation.

Infinity's files hold the same tables in another packing. Checked on the 43 skills both games have (E:/psu-work/pspiarts/work/proof.py): 137 of 168 events and 163 of 214 timings come out as the game's own, byte for
byte; the others are changes Sega made. An event of Infinity's may name an extra turn (flag 0x40: a counted list of {combo step << 6 | number} into a list of angles, 08AB5030; 08AB5AF8 turns the effect's place
about its own x, y, z). The beta has none: the game patch rows arts-turns-* give it one, on its own turning functions (82607E30 x, 82607E70 y, 82607EB0 z). Without them an effect only comes out unturned.

The numbers (rule): Infinity gives each part of a combo its own attack percent, ours has one for the whole art. For every skill both games have, in each of its three level steps: ours / the mean of Infinity's
parts; the median of all of them is the weapon type's rate. A new art gets the mean of its parts x that rate; accuracy the same way; PP one number for the art, the same for every part, as most of ours. Targets: Infinity's are
relative to the weapon's own, so the line through the type's shared arts is used, never more than the type's most. Experience: what most arts of the type need."""
import collections, json, math, os, shutil, statistics, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl                      # noqa: E402
import pc_items as P            # noqa: E402
import item_explain as X        # noqa: E402
import pspi_clothes as C        # noqa: E402  (archives, writing all files at once)
import pspi_enemies as E        # noqa: E402  (models, pictures, particles and motions of the PSP)
import aoti_arts as A           # noqa: E402  (events, places)
import unused_weapons as U      # noqa: E402  (names, explanations, prices, rarity)

TAG, KEPT, RELEASES = 'tools/pspi_arts.py', 'PSPI arts backup', 'E:/PSU backups/pspiarts-release'
SHEET = os.path.join(P.SHEETS, 'pspi_arts.json')
TECH, MOVES, TBL, COMMON = A.TECH, A.MOVES, A.TBL, A.COMMON
FILES = [P.PARAM, P.SHOP, TECH, MOVES, TBL, COMMON] + list(U.TEXTS.values()) + list(U.EXPL.values())
PART_NAMES, FIRST_PART = ('eff_skill_sw_c_01', 'eff_skill_sw_c_02', 'eff_skill_sw_d_01', 'eff_skill_sw_d_03', 'eff_skill_sw_f_01', 'eff_skill_sw_f_02'), 155      # 827477D0 from place 155
WEAPONS = {1: '01_DK_SWORD', 2: '02_DK_KNUCKLE', 3: '03_DK_SPEAR', 4: '04_DK_DOUBLESABER', 5: '05_DK_AX', 6: '06_DK_2SABER', 7: '07_DK_2DAGGER', 8: '08_DK_2CLAW', 9: '09_MK_SABER', 10: '10_MK_DAGGER', 11: '11_MK_CLAW',
           12: '12_MK_WHIP', 13: '13_MK_SLICER'}
RARITY, PRICE, KEY = 9, 25000, 0x50535049       # as AOTI's ten skill disks


def sheet(): return json.load(open(SHEET, encoding='utf-8'))
def wanted_rows(): return [r for r in sheet()['rows'] if r['on']]
def name_of(r): return 'skill_%02d_%d' % (r['family'], r['kind'])
def slot_of(r, j): return 23 + 3 * r['kind'] + j


# ---------------------------------------------------------------- moves
def half(v, bias):
    if not v & 0x7FFF: return 0.
    x = (1 + (v & 0x3FF) / 1024) * 2. ** ((v >> 10 & 0x1F) - bias); return -x if v & 0x8000 else x


def move(d):
    """A PSP player move (.nom) as the game's .ynm, its pointer places: itemmanager/NomConvert.cs, the same bytes."""
    U16 = lambda o: struct.unpack_from('<H', d, o)[0]; I32 = lambda o: struct.unpack_from('<i', d, o)[0]; F32 = lambda v: struct.pack('>f', v)
    high, end, nodes = U16(2), U16(6), I32(0xC); tables = [I32(0x20 + 4 * t) for t in range(4)]; o, ptrs, tracks = bytearray(b'NYMO' + bytes(12)), [], []

    def rotations(s):
        keys, prev = [], None
        while True:
            fr, fl = d[s], d[s + 1]; s += 2
            if fl & 0x80: q = prev
            elif fl & 0x40: q = [0, 0, 0, half(U16(s + 2), 31)]; q[{0x20: 1, 0x30: 2}.get(fl & 0x30, 0)] = half(U16(s), 31); s += 4
            else: q = [half(U16(s + 2 * i), 31) for i in range(4)]; s += 8
            if q: keys.append((fr, q)); prev = q
            if fl & 8: return keys

    def places(s):
        keys, prev = [], None
        while True:
            fr, fl = d[s], d[s + 1]; s += 2
            if fl & 0x80: v = prev
            else: v = struct.unpack('<f', struct.pack('<f', half(U16(s), 16)))[0]; s += 6 if fl & 0x40 else 2
            if v is not None: keys.append((fr, v)); prev = v
            if fl & 0x20: return keys

    def at(keys, fr):
        if fr <= keys[0][0]: return keys[0][1]
        for a, b in zip(keys, keys[1:]):
            if fr <= b[0]: return a[1] + (b[1] - a[1]) * (fr - a[0]) / max(1, b[0] - a[0])
        return keys[-1][1]

    def angles(q):
        n = math.sqrt(sum(v * v for v in q)) or 1; x, y, z, w = (v / n for v in q)
        az = math.asin(max(-1, min(1, 2 * (x * y + z * w)))); ax = math.atan2(-2 * (y * z - x * w), 1 - 2 * (x * x + z * z)); ay = math.atan2(-2 * (x * z - y * w), 1 - 2 * (y * y + z * z))
        return [round(r / (2 * math.pi) * 65536) & 0xFFFF for r in (ax, ay, az)]
    for n in range(nodes):
        axes = [places(I32(tables[t] + 4 * n)) if I32(tables[t] + 4 * n) else None for t in (1, 2, 3)]
        if any(axes):
            frames = sorted({k[0] for a in axes if a for k in a}); tracks.append((0x701, 0x20002, n, frames[0], frames[-1], len(frames), 16, len(o)))
            for fr in frames: o += F32(fr) + b''.join(F32(at(a, fr) if a else 0) for a in axes)
        s = I32(tables[0] + 4 * n)
        if s:
            keys = rotations(s); tracks.append((0x3812, 0x20200, n, keys[0][0], keys[-1][0], len(keys), 8, len(o)))
            for fr, q in keys: o += struct.pack('>4H', fr, *angles(q))
    o += bytes(-len(o) % 4); first = len(o)
    for t, ip, n, a, b, c, size, p in sorted(tracks, key=lambda t: (t[2], t[0] != 0x701)):
        o += struct.pack('>3I4f2I', t, ip, n, 0, end, a, b, c, size); ptrs.append(len(o)); o += struct.pack('>I', p)
    root = len(o); o += struct.pack('>I2fI', high << 16 | 1, 0, end, len(tracks)); ptrs.append(len(o)); o += struct.pack('>I', first) + F32(struct.unpack_from('<f', d, 8)[0]) + bytes(8)
    struct.pack_into('<I', o, 4, len(o) - 8); struct.pack_into('>I', o, 8, root)
    return bytes(o), ptrs


# ---------------------------------------------------------------- effects
# Every turn an event of these arts asks for, (about x, about y, about z) in degrees; its place + 1 stands in the event's second byte, which the beta never reads (0 in all its events). New ones only at the end.
TURNS = [(-90, 0, 0), (90, 0, 0), (180, 0, 0), (0, 180, 0), (0, 0, -5), (0, 0, 110), (0, 0, 120), (0, 0, -120), (0, 0, 130), (0, 0, -30), (0, 0, 240), (0, 0, -60), (0, 0, 60), (0, 0, 180), (0, 0, -45), (0, 0, 160)]


def events_of(art):
    """[(own part or None, common part, the beta's 0x1E bytes with part 0)] of an art's events; more than four places in one combo step make a further event."""
    out = []
    for h in art['events']:
        ev = bytes.fromhex(h); turns = []
        if ev[1] & 0x40: n = ev[2]; turns = list(ev[3:3 + n]); ev = bytes([ev[0], ev[1] & ~0x40]) + ev[3 + n:]
        head, flags, block, tiers = A.decode(ev); by = collections.OrderedDict()
        for step, pairs in enumerate(tiers):
            mine = [t & 0x3F for t in turns if t >> 6 == step]
            for i, (c, frame, end) in enumerate(pairs):
                k = mine[i] if i < len(mine) else 0x3F; turn = (0, 0, 0) if k == 0x3F else tuple(art['turns'][k])
                slots = [(frame, A.attach(c))] + ([(end, 0)] if end else []); lot = by.setdefault(turn, [[], [], []])[step]
                if not lot or len(lot[-1]) + len(slots) > 4: lot.append([])
                lot[-1] += slots
        for turn, lots in by.items():
            for i in range(max(map(len, lots))):
                b = bytearray(A.EVENT); b[0] = flags & 0x1F
                if block is not None: b[1:6] = bytes.fromhex('000b0c0d0f')
                b[1] = TURNS.index(turn) + 1 if any(turn) else 0
                for step in range(3):
                    for k, (frame, a) in enumerate(lots[step][i] if i < len(lots[step]) else []): b[6 + step * 8 + k * 2], b[7 + step * 8 + k * 2] = frame, a
                out.append((None if head & 8 else head & 7, head & 3, bytes(b)))
    return out


def effect(scratch, r, art, data, said):
    """(archive, its events, how many own parts): the effect archive of an art, its parts under names the program knows."""
    name = name_of(r); files, pics = E.convert(scratch, name, r.get('take', {}), {}, 0, said, beta=E.shared_sizes(data)); ev = events_of(art)
    dats = art['parts']; used = sorted({p for p, _, _ in ev if p is not None}); parts = [p for p in range(len(dats)) if p in used]; most = 6 if r.get('six_parts') else 4      # six: the row in arts-parts6-code
    if used and used[-1] >= len(dats) or len(parts) > most or (most == 6 and any(p is None and c < 2 for p, c, _ in ev)): raise SystemExit('%s: parts %s, common %s do not fit' % (r['name'], used, [c for p, c, _ in ev if p is None]))
    by, new = {f[1]: f for f in files}, []
    for i, p in enumerate(parts):
        old, to = dats[p][:-4], PART_NAMES[i]; new.append(E.entry(to + '.dat', by[old + '.dat'][2], [])); q = by[old + '.ynt']; new.append(E.entry(to + '.ynt', q[2], q[3]))
    gone = {d[:-4] + e for d in dats for e in ('.dat', '.ynt')}; new += [f for f in files if f[1] not in gone]; out = []
    for p, common, b in ev: part = 4 + common if p is None else parts.index(p); out.append(bytes([part << 5 | b[0]]) + b[1:])
    return E.pack(new, pics, KEY ^ r['family'] << 8 ^ r['kind']), out, len(parts)


# ---------------------------------------------------------------- the program (sheets/game_patch.json)
TURN_AT, TURN_CODE_END = 0x82709E80, 0x8270A000      # CAVES.md / tools/patch_memory.py arts_code
AXIS = (0x82607E30, 0x82607E70, 0x82607EB0)


def turn_rows():
    """{address: (word or bytes, purpose)}. An effect of an art is placed by 821D3398(record, matrix, ...), when it starts (821D38B8) and every tick while it follows (821D39B0). The record's byte +0xB is free:
    now the event's second byte goes there with the flags (+0xA), and at 821D3398's only way out the matrix is turned by that number."""
    table = b''.join(struct.pack('>If', AXIS[[bool(v) for v in t].index(True)], math.radians(sum(t))) for t in TURNS); at = TURN_AT + len(table)
    d = lambda op, rt, ra, im: op << 26 | rt << 21 | ra << 16 | im & 0xFFFF
    w = [d(34, 11, 29, 0xB),                                              # lbz r11,0xB(r29)      the number
         d(10, 0, 11, 0),                                                 # cmplwi r11,0
         0x4182002C,                                                      # beq out
         d(10, 0, 11, len(TURNS)),                                        # cmplwi r11,<how many>
         0x41810024,                                                      # bgt out
         d(15, 10, 0, (TURN_AT - 8 + 0x8000) >> 16), d(14, 10, 10, TURN_AT - 8),      # lis, addi r10 = the table, one entry before
         0x556B1838, 0x7D6B5214,                                          # slwi r11,r11,3; add r11,r11,r10
         d(32, 12, 11, 0), d(48, 1, 11, 4),                               # lwz r12,0(r11); lfs f1,4(r11)
         0x7FE3FB78, 0x7D8903A6]                                          # mr r3,r31; mtctr r12
    w += [0x4E800421, d(14, 1, 1, 0xB0)]                                  # bctrl; out: addi r1,r1,0xb0
    out = 4 * (len(w) - 1); w[2] = 0x41820000 | out - 8; w[4] = 0x41810000 | out - 16; w.append(0x48000000 | (0x821D3528 - (at + 4 * len(w))) & 0x3FFFFFC)
    blob = table + b''.join(struct.pack('>I', x) for x in w)
    if TURN_AT + len(blob) > TURN_CODE_END: raise SystemExit('the turns need %d bytes' % len(blob))
    return {TURN_AT: (blob, 'Turns of art effects: %d entries {the turning function, angle}, then the code' % len(TURNS)), 0x821D38F0: (0xA15E0000, "lhz r10,0(r30) (was lbz): an event's flags and its turn's number"),
            0x821D3904: (0x554B04FE, 'clrlwi r11,r10,0x13 (was 0x1b): the five flags and the number'), 0x821D3908: (0xB17F000A, "sth r11,0xa(r31) (was stb): both into the effect's record (+0xB was free)"),
            0x821D3524: (0x48000000 | (at - 0x821D3524) & 0x3FFFFFC, 'b %08X (was addi r1,r1,0xb0): the place just made is turned by that number, 0 = as before' % at)}


def patch():
    """The rows arts-turns-* and, in arts-parts6-code, a 6 for each art with five or six parts of its own."""
    path = os.path.join(P.SHEETS, 'game_patch.json'); text = open(path, encoding='utf-8', newline='').read(); doc = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'; pe = open(os.path.expanduser(U.PROGRAM), 'rb').read()
    js = lambda: json.dumps(doc, indent=1, ensure_ascii=False).replace('\n', nl) + text[len(text.rstrip()):]
    if js() != text: raise SystemExit('game_patch.json is written another way than this tool would')
    src = "request 2026-12-26 (the PSP games' photon arts); " + TAG + ': 821D3398, 821D38B8, 821D39B0 of psu_demo.pe, as 08AB5AF8 of Infinity; effect display only'
    rows = [r for r in doc['rows'] if not r['id'].startswith('arts-turns-')]; code = next(r for r in rows if r['id'] == 'arts-parts6-code'); b = bytearray(bytes.fromhex(code['value']))
    for r in sheet()['rows']: b[(r['family'] + 2) * 10 + r['kind']] = 6 if r.get('six_parts') else 0
    code['value'] = b.hex().upper(); at = max(i for i, r in enumerate(rows) if r['id'].startswith('arts-')) + 1; names = {0x821D38F0: 'read', 0x821D3904: 'keep', 0x821D3908: 'store', 0x821D3524: 'hook'}; new = []
    for a, (v, why) in turn_rows().items():
        o = a - 0x82000000
        if isinstance(v, bytes):
            if any(pe[o:o + len(v)]): raise SystemExit('the place at %08X is not free' % a)
            new.append({'id': 'arts-turns-code', 'type': 'bytes', 'address': '0x%08X' % a, 'value': v.hex().upper(), 'max_len': len(v), 'original': '00' * len(v), 'purpose': why + ' (tools/pspi_arts.py turn_rows)', 'source': src})
        else: new.append({'id': 'arts-turns-' + names[a], 'type': 'be32', 'address': '0x%08X' % a, 'value': '0x%08X' % v, 'max_len': 4, 'original': '%08X' % struct.unpack_from('>I', pe, o)[0], 'purpose': why, 'source': src})
    doc['rows'] = rows[:at] + new + rows[at:]
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(js())
    print(len(new), 'rows arts-turns-*;', sum(bool(r.get('six_parts')) for r in sheet()['rows']), 'arts with six parts')


# ---------------------------------------------------------------- the numbers
def numbers(scratch):
    """Fills in every art's own numbers by the rule at the top; hand-made texts and switches stay."""
    psp = {(a['family'], a['kind']): a for a in json.load(open(os.path.join(scratch, 'skills.json')))}; ours = {(r['family'], r['kind']): r for r in U.load('photon_arts.json') if r['category'] == 'skill' and TAG not in r['source']}
    s = sheet(); med = statistics.median; grow = lambda g, r: max(1, math.ceil(statistics.mean(g) * r - .5)) if statistics.mean(g) >= .5 else 0      # percent a level, 0 where Infinity has none
    mean = lambda t: statistics.mean(a for a, g in t['attack'][:t['stages']])
    low = lambda t, k: (t.get('wiki_' + k) or [t[k]])[0]
    for r in s['rows']:
        f = r['family']; a = psp[f, r['kind']]; both = [(ours[k], psp[k]) for k in ours if k[0] == f and k in psp]; steps = lambda t: [int(t['head'][8 + 2 * j:10 + 2 * j], 16) for j in range(3)]
        rate = med(low(o['tiers'][t], 'attack') / mean(p['tiers'][t]) for o, p in both for t in range(3)); aim = med(low(o['tiers'][t], 'accuracy') / p['tiers'][t]['accuracy'][0] for o, p in both for t in range(3))
        dear = lambda x: statistics.mean(statistics.mean(t['pp'][:t['stages']]) for t in x['tiers']); pp = med(statistics.mean(steps(t)[0] for t in o['tiers']) / dear(p) for o, p in both); cost = max(1, round(dear(a) * pp))
        dots = [(p['tiers'][t]['x'][j], int(o['tiers'][t]['head'][14 + 2 * j:16 + 2 * j], 16)) for o, p in both for t in range(3) for j in range(min(o['tiers'][t]['head'][20:22] and int(o['tiers'][t]['head'][20:22], 16), p['tiers'][t]['stages']))]
        mx, my = statistics.mean(d[0] for d in dots), statistics.mean(d[1] for d in dots); v = sum((d[0] - mx) ** 2 for d in dots); slope = max(0, sum((d[0] - mx) * (d[1] - my) for d in dots) / v) if v else 0; most = max(d[1] for d in dots)
        exps = collections.Counter(tuple((t['exp'], t['exp_step']) for t in o['tiers']) for o, _ in both).most_common(1)[0][0]; r['tiers'] = []
        for t, x in enumerate(a['tiers']):
            n = x['stages']; near = [o['tiers'][t]['head'] for o, _ in both]; hits = [max(1, min(most, round(my + slope * (x['x'][j] - mx)))) if j < n else 0 for j in range(3)]
            h = bytearray(bytes.fromhex(x['head'])); h[1] = collections.Counter(int(q[2:4], 16) for q in near).most_common(1)[0][0]      # its second byte is one of the type in our game, of the art in Infinity
            r['tiers'].append({'attack': round(x['attack'][0][0] * rate), 'attack_growth': grow([x['attack'][0][1]], rate), 'later': [[round(a * rate), grow([g], rate)] for a, g in x['attack'][1:n]], 'accuracy': round(x['accuracy'][0] * aim), 'accuracy_growth': grow([x['accuracy'][1]], aim), 'pp': cost, 'parts': n, 'targets': hits, 'exp': exps[t][0], 'exp_step': exps[t][1],
                               'head': (h.hex() + ''.join('%02x' % (cost if j < n else 0) for j in range(3)) + ''.join('%02x' % c for c in hits) + '%02x05' % n), 'pairs': ''.join(bytes.fromhex(p)[k:k + 2][::-1].hex() for p in x['pairs'] for k in (0, 2))})
        r['rate'] = {'attack': round(rate, 2), 'accuracy': round(aim, 2), 'pp': round(pp, 3)}; r['infinity'] = [{'attack': [q[0] for q in x['attack'][:x['stages']]], 'accuracy': x['accuracy'][0], 'pp': x['pp'][:x['stages']]} for x in a['tiers']]
        print(r['name'], [(t['attack'], t['accuracy'], t['pp'], t['targets']) for t in r['tiers']], r['rate'])
    write_sheet(s)


def write_sheet(s):
    head = {k: v for k, v in s.items() if k != 'rows'}
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in s['rows']) + '\n ]\n}\n')


# ---------------------------------------------------------------- made from the sheet and the scratch folder
def part_bytes(parts):
    """The end of a tier row, from +18: three pair numbers (P.skill_kind_add fills them in), then the second and third part's attack and growth (823DFBC0), 0 where the art has no such part (added 2026-12-26)."""
    a, g = ([p[i] for p in parts] + [0, 0] for i in (0, 1)); return bytes(4) + struct.pack('>hhBB', a[0], a[1], g[0], g[1]) + bytes(2)


def make(scratch, folder):
    psp = {(a['family'], a['kind']): a for a in json.load(open(os.path.join(scratch, 'skills.json')))}; out = []
    for d in ('effects', 'moves'): shutil.rmtree(os.path.join(folder, d), ignore_errors=True); os.makedirs(os.path.join(folder, d))
    for r in wanted_rows():
        a, said = psp[r['family'], r['kind']], []; raw, ev, parts = effect(scratch, r, a, P.DATA, said); eff = 'eff_psp_%s.nbl' % name_of(r); path = os.path.join(folder, 'effects', eff); open(path, 'wb').write(raw)
        sizes = E.shared_sizes(P.DATA); lack = set()
        while True:                                                       # what lies in Infinity's shared archive and the beta's lacks comes along in the art's own
            bad = E.picture_problems([path], set(sizes)); more = {b.split('names the picture ')[1].split(',')[0] for b in bad if 'names the picture ' in b} - lack
            if not more: break
            lack |= more; said.clear(); raw, ev, parts = effect(scratch, dict(r, take={'shared_pictures': sorted(lack)}), a, P.DATA, said); open(path, 'wb').write(raw)
        if lack: said.append('with ' + ', '.join(sorted(lack)))
        bad += E.cell_problems([path], sizes)
        if bad: raise SystemExit(r['name'] + ':\n  ' + '\n  '.join(bad))
        moves = {}
        for g in 'MW':
            rows = []
            for j, m in enumerate(a['moves'][g]):
                if m is None: continue
                b, ptrs = move(open(os.path.join(scratch, 'moves', m['name'] + '.nom'), 'rb').read()); n = m['name'] + '.ynm'; open(os.path.join(folder, 'moves', n), 'wb').write(b)
                if E.mhash(n) != m['hash']: raise SystemExit(n + ': another name hash')
                row = struct.pack('>I4f', m['hash'], *m['f']) + bytes.fromhex(m['flags'])[:2] + bytes.fromhex(m['flags'])[2:][::-1] + m['name'].encode().ljust(0x20, b'\0') + bytes(8)
                rows.append({'slot': slot_of(r, j), 'file': n, 'ptrs': ptrs, 'row': row.hex(), 'timing': struct.pack('>15I', *m['timing']).hex()})
            moves[g] = rows
        param = b''.join(struct.pack('>12sIHhhBB', bytes.fromhex(t['head']), t['exp'], t['exp_step'], t['attack'], t['accuracy'], t['attack_growth'], t['accuracy_growth']) + part_bytes(t['later']) for t in r['tiers'])
        out.append({'code': r['code'], 'name': r['name'], 'family': r['family'], 'kind': r['kind'], 'effect': eff, 'effect_sum': C.sha(raw), 'param': param.hex(), 'pairs': [[t['pairs'][8 * k:8 * k + 8] for k in range(3)] for t in r['tiers']],
                    'events': b''.join(ev).hex(), 'count': len(ev), 'moves': moves, 'texts': {l: [r['names'].get(l, r['name']), r['explain'][l]] for l in U.LANGS}, 'price': PRICE, 'rarity': RARITY, 'sheet': r})
        print(r['code'], r['name'], len(raw), 'bytes,', parts, 'own parts,', len(ev), 'events,', sum(map(len, moves.values())), 'moves', '; '.join(said))
    json.dump(out, open(os.path.join(folder, 'arts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    pc, mended = X.Pc(), {}
    for c in sheet().get('mended', []):
        n, g, i = P.text_place(c); mended[c] = {l: pc.text(l, P.EXPLAIN_LISTS.index(n), g, i) for l in U.LANGS}
        if any(X.blank(t) for t in mended[c].values()): raise SystemExit('the PC version has no text for ' + c)
    json.dump(mended, open(os.path.join(folder, 'mended.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('texts mended:', ', '.join(mended))


def wanted(folder):
    w = json.load(open(os.path.join(folder, 'arts.json'), encoding='utf-8'))
    for o in w:
        o['raw'] = open(os.path.join(folder, 'effects', o['effect']), 'rb').read()
        if C.sha(o['raw']) != o['effect_sum']: raise SystemExit(o['effect'] + ' is not the one make wrote')
        for rows in o['moves'].values():
            for m in rows: m['bytes'] = open(os.path.join(folder, 'moves', m['file']), 'rb').read()
    return w


def mends(folder): return P.read_json(os.path.join(folder, 'mended.json'), {})


def mend(g, texts, st, rep):
    """The finished game's text where Sega's filler stands; nothing else is written over."""
    own = st.setdefault('own', {})
    for c, by in texts.items():
        for l, text in by.items():
            e, have = g.entry(c), g.explain(l, c)
            if have == text or not (X.blank(have) or own.get('mend %s %s' % (l, c), ['', None])[1] == have): continue
            a, n = P.read_afs(g.raw[U.EXPL[l]])[0][e]; own['mend %s %s' % (l, c)] = [own.get('mend %s %s' % (l, c), [g.raw[U.EXPL[l]][a:a + n].hex()])[0], text]; g.entries[l][e] = X.entry_bytes(text); rep.append('%s: a real explanation (%s)' % (c, l))


def release(folder, version):
    to = os.path.join(RELEASES, version)
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    want = wanted(folder)
    if [o['sheet'] for o in want] != wanted_rows(): raise SystemExit('the folder is not what sheets/pspi_arts.json says now: run make again')
    shutil.copytree(folder, to); json.dump({'version': version, 'arts': [o['name'] for o in want]}, open(os.path.join(to, 'release.json'), 'w'), indent=1); print(len(want), 'arts in', to)


# ---------------------------------------------------------------- the game's files
class Game(U.Game):
    """The files as they are now; new[...] what they will be."""
    def __init__(self, data):
        self.data, self.new = data, {}; self.raw = {n: open(os.path.join(data, n), 'rb').read() for n in FILES}
        self.param = P.read_nbl(os.path.join(data, P.PARAM)); self.common = P.Common(P.by_name(self.param, 'itemCommonInfo')); self.index = X.Index(P.by_name(self.param, 'itemExplaneIndex'), U.Game.orig(data))
        self.at, self.values = P.value_file(self.raw[P.SHOP]); self.texts = {l: P.read_nbl(os.path.join(data, n)) for l, n in U.TEXTS.items()}; self.entries = {l: {} for l in U.LANGS}
        self.tech, self.tech_names = C.afs_read(self.raw[TECH]); self.acts, self.act_names = C.afs_read(self.raw[MOVES]); self.packs, self.moves = {}, {}

    def f(self, stem, fam): return P.by_name(self.param, '%s_%s' % (stem, A.FAMILIES[fam]))
    def skill(self, o):
        """(tier rows with their pairs by value, events, tech list row) of an art's place"""
        k = o['kind']; f = self.f('itemSkillParam', o['family']); r = f.root(); at = f.u32(r + 8 + 4 * k); t = f.u32(r + 4)
        rows = [bytes(f.d[at + 0x24 * i:at + 0x24 * i + 0x24]) for i in range(3)] if at else None; pairs = [[bytes(f.d[t + 4 * x[0x18 + j]:][:4]).hex() for j in range(3)] for x in rows] if rows else None
        g = self.f('itemSkillEffect', o['family']); q = g.root(); p, n = g.u32(q + 0x1C + 4 * k), g.d[q + 0x38 + k]; ev = bytes(g.d[p:p + 0x1E * n]) if p else None
        return rows and b''.join(x[:0x18] + x[0x1C:0x22] for x in rows), pairs, ev, self.tech_row(o)

    def tech_row(self, o): f = P.by_name(self.param, 'itemTechList'); a = f.u32(f.root() + 4) + ((o['family'] + 2) * 10 + o['kind']) * 4; return bytes(f.d[a:a + 4])
    def tbl(self, pack, name):
        if pack not in self.packs: self.packs[pack] = {f[1]: f for f in E.unpack(self.raw[pack])[0]}
        return self.packs[pack][name]
    def mot(self, pack, o, g):
        """[(row of 0x38 bytes, timing)] at the art's three slots"""
        b = self.tbl(pack, 'MotTbl_%s_%s.ynr' % (WEAPONS[o['family']], g))[2]; _, n, first = A.mot_rows(b); out = []
        for j in range(3):
            a = first + (slot_of(o, j)) * 0x40; q = A.u32(b, a + 0x38); out.append((b[a:a + 0x38], b[q:q + 0x3C] if q else b''))
        return out
    def act(self, o, g): return A.move_entry([C.afs_name(n) for n in self.act_names], WEAPONS[o['family']], g)
    def files_of(self, e):
        if e not in self.moves: self.moves[e] = {f[1]: f for f in E.unpack(self.acts[e])[0]}
        return self.moves[e]

    def finish(self):
        was = Game(self.data)
        for n, now, then in [(P.PARAM, self.param, was.param)] + [(U.TEXTS[l], self.texts[l], was.texts[l]) for l in U.LANGS]:
            if P.pack_nbl(now) != P.pack_nbl(then): self.new[n] = P.pack_nbl(now)
        if bytes(self.values.d) != bytes(was.values.d):
            a, s = P.read_afs(self.raw[P.SHOP])[0][self.at]; fs = nbl.part(self.raw[P.SHOP][a:a + s])['files']; self.new[P.SHOP] = P.write_afs(self.raw[P.SHOP], {self.at: P.pack_nbl([P.File(fs[0]['name'], self.values.d, self.values.ptrs)])})
        for l, new in self.entries.items():
            if new: self.new[U.EXPL[l]] = P.write_afs(self.raw[U.EXPL[l]], new)
        if self.tech != was.tech: self.new[TECH] = C.afs_write(self.raw[TECH], self.tech, self.tech_names)
        if self.acts != was.acts: self.new[MOVES] = C.afs_write(self.raw[MOVES], self.acts, self.act_names)


def with_rows(b, ptrs, rows, first_of=A.mot_rows):
    """A MotTbl with the art's rows: {slot: (0x38 bytes, timing)}; a slot whose bytes are the beta's own filler only."""
    f = P.File('MotTbl', b, ptrs)
    for s, (row, timing) in rows.items():
        _, n, first = first_of(bytes(f.d)); at = first + 0x40 * s
        if s >= n: raise SystemExit('the move table has only %d rows; nothing changed' % n)
        if f.d[at + 0x18]: raise SystemExit('slot %d of the move table holds a move already; nothing changed' % s)
        f.insert(first, timing); at += len(timing); f.d[at:at + 0x40] = row + struct.pack('>I', first) + bytes(4); f.add_ptr(at + 0x38)
    return bytes(f.d), f.ptrs


def without_rows(b, ptrs, slots):
    """The same table with these slots as they were ({slot: the filler's 0x40 bytes}) and their timing cut out."""
    f = P.File('MotTbl', b, ptrs)
    for s, old in slots.items():
        _, _, first = A.mot_rows(bytes(f.d)); at = first + 0x40 * s; q = f.u32(at + 0x38); f.ptrs.remove(at + 0x38); f.d[at:at + 0x40] = old; C.cut(f, q, 0x3C)
    return bytes(f.d), f.ptrs


def pair_count(f):
    """How many angle pairs an itemSkillParam file lists."""
    r = f.root(); t = f.u32(r + 4); return (min([x for x in (f.u32(r + 8 + 4 * i) for i in range(7)) if x > t] + [r]) - t) // 4


def pairs_back(f, n):
    """Takes the pairs out again that were put behind the first n and that no art of the file names any more."""
    while pair_count(f) > n:
        r = f.root(); used = {f.d[k + 0x24 * i + 0x18 + j] for k in (f.u32(r + 8 + 4 * q) for q in range(7)) if k for i in range(3) for j in range(3)}; last = pair_count(f) - 1
        if last in used: return
        C.cut(f, f.u32(r + 4) + 4 * last, 4)


def numbers_of(param): return b''.join(param[0x24 * i:0x24 * i + 0x18] + param[0x24 * i + 0x1C:0x24 * i + 0x22] for i in range(3))


def released(code):
    """[(numbers, pairs)] of an art in every release made so far"""
    out = []
    for v in sorted(os.listdir(RELEASES)) if os.path.isdir(RELEASES) else []:
        for o in P.read_json(os.path.join(RELEASES, v, 'arts.json'), []):
            if o['code'] == code: out.append((numbers_of(bytes.fromhex(o['param'])), o['pairs']))
    return out


def state(data): return P.read_json(os.path.join(data, KEPT, 'made.json'), {})


def put(g, want, st, texts={}):
    """What is missing, into g; the report. Stops before anything is written when something else stands in the way."""
    rep, own = [], st.setdefault('own', {}); entries = [C.afs_name(n) for n in g.tech_names]; tables = {TBL: {}, COMMON: {}}
    for o in want:
        c, k, n0 = o['code'], o['kind'], len(rep); param, ev = bytes.fromhex(o['param']), bytes.fromhex(o['events'])
        # the effect, at the end of the archive
        if o['effect'] not in entries:
            if len(g.tech) >= A.TECH_COUNT: raise SystemExit('%s is full (%d); nothing changed' % (TECH, A.TECH_COUNT))
            row = bytearray(g.tech_names[-1]); row[:32] = o['effect'].encode().ljust(32, b'\0'); row[0x2C:0x30] = struct.pack('<I', len(o['raw'])); entries.append(o['effect']); g.tech.append(o['raw']); g.tech_names.append(bytes(row)); rep.append('%s %s: effect, entry %d' % (c, o['name'], len(g.tech) - 1))
        elif g.tech[entries.index(o['effect'])] != o['raw']:
            if own.get('effect ' + c) != C.sha(g.tech[entries.index(o['effect'])]): raise SystemExit(o['effect'] + ' is there and is another file; nothing changed')
            g.tech[entries.index(o['effect'])] = o['raw']; i = entries.index(o['effect']); row = bytearray(g.tech_names[i]); row[0x2C:0x30] = struct.pack('<I', len(o['raw'])); g.tech_names[i] = bytes(row); rep.append('%s: effect renewed' % c)
        own['effect ' + c] = o['effect_sum']; tech = struct.pack('>HH', entries.index(o['effect']), FIRST_PART)
        # its rows
        rows, pairs, have, now = g.skill(o); full = numbers_of(param)
        if rows is None: f = g.f('itemSkillParam', o['family']); own.setdefault('pairs %d' % o['family'], pair_count(f)); P.skill_kind_add(g.f('itemSkillParam', o['family']), k, param, o['pairs']); rep.append('%s: 3 rows of numbers' % c)
        elif (rows, pairs) != (full, o['pairs']):
            if (rows, pairs) not in released(c): raise SystemExit('%s has other numbers in itemSkillParam: undo first; nothing changed' % c)
            f = g.f('itemSkillParam', o['family']); r = f.root(); at = f.u32(r + 8 + 4 * k)      # the numbers of an earlier release of this tool: the new ones in their place, the pair numbers stay (added 2026-12-26)
            for i in range(3): f.d[at + 0x24 * i:at + 0x24 * i + 0x18] = param[0x24 * i:0x24 * i + 0x18]; f.d[at + 0x24 * i + 0x1C:at + 0x24 * i + 0x24] = param[0x24 * i + 0x1C:0x24 * i + 0x24]
            if g.skill(o)[:2] != (full, o['pairs']): raise SystemExit('%s: other angle pairs than its first release; undo first; nothing changed' % c)
            rep.append('%s: numbers renewed' % c)
        if have is None:
            f = g.f('itemSkillEffect', o['family']); r = f.root(); value = next(v for v in (f.u32(r + 4 * i) for i in range(7)) if v not in (0, 0xFFFFFFFF)); own['value ' + c] = f.u32(r + 4 * k); P.skill_effect_add(f, k, ev, value, o['count']); rep.append('%s: %d effect events' % (c, o['count']))
        elif have != ev: raise SystemExit('%s has other events in itemSkillEffect: undo first; nothing changed' % c)
        if now != tech:
            if now != b'\xff' * 4: raise SystemExit('itemTechList holds %s for %s; nothing changed' % (now.hex(), c))
            P.tech_list_set(P.by_name(g.param, 'itemTechList'), (o['family'] + 2) * 10 + k, tech); rep.append('%s: itemTechList %s' % (c, tech.hex()))
        # moves and hit timing
        for s, rows in o['moves'].items():
            e = g.act(o, s); files = g.files_of(e)
            for m in rows:
                if m['file'] in files:
                    if files[m['file']][2] != m['bytes']: raise SystemExit(m['file'] + ' is there and is another move; nothing changed')
                    continue
                files[m['file']] = E.entry(m['file'], m['bytes'], m['ptrs']); own.setdefault('moves', {}).setdefault(str(e), []).append(m['file']); rep.append('%s: move %s' % (c, m['file']))
            for pack in tables:
                have = g.mot(pack, o, s); new = {m['slot']: (bytes.fromhex(m['row'])[:0x38], bytes.fromhex(m['timing'])) for m in rows if have[m['slot'] - slot_of(o, 0)] != (bytes.fromhex(m['row'])[:0x38], bytes.fromhex(m['timing']))}
                if new:
                    t = 'MotTbl_%s_%s.ynr' % (WEAPONS[o['family']], s); x = g.tbl(pack, t); _, _, first = A.mot_rows(x[2])
                    for q in new: own['slot %s %s %d' % (pack, t, q)] = x[2][first + 0x40 * q:first + 0x40 * q + 0x40].hex()
                    b, ptrs = with_rows(x[2], x[3], new); g.packs[pack][t] = (x[0], x[1], b, ptrs, x[4]); tables[pack][t] = (b, ptrs); rep.append('%s: %s rows %s' % (c, pack, sorted(new)))
        U.rarity(g, c, o['rarity'], own, rep); U.price(g, c, o['price'], own, rep)
        for l, (name, text) in o['texts'].items():
            have, said = g.text(l, c), g.explain(l, c)
            if have is None or said is None: raise SystemExit('%s has no place for its name or explanation (%s); nothing changed' % (c, l))
            if have != name:
                if have and own.get('name %s %s' % (l, c), [0, 0])[1] != have: raise SystemExit('%s is called %r (%s); nothing changed' % (c, have, l))
                own['name %s %s' % (l, c)] = [own.get('name %s %s' % (l, c), [have])[0], name]; g.set_text(l, c, name)
            if said != text:
                if not X.blank(said) and 'Text.xls' not in said and own.get('explain %s %s' % (l, c), [0, 0])[1] != said: raise SystemExit('%s has a text already (%s): %r; nothing changed' % (c, l, said))
                at, size = P.read_afs(g.raw[U.EXPL[l]])[0][g.entry(c)]; own['explain %s %s' % (l, c)] = own.get('explain %s %s' % (l, c), [said, '', g.raw[U.EXPL[l]][at:at + size].hex()]); own['explain %s %s' % (l, c)][1] = text; g.entries[l][g.entry(c)] = X.entry_bytes(text); rep.append('%s: name and explanation (%s)' % (c, l))
    for e, files in g.moves.items():
        if len(files) != len(E.unpack(g.acts[e])[0]): g.acts[e] = E.pack(list(files.values()), [], E.unpack(g.acts[e])[1]); row = bytearray(g.act_names[e]); row[0x2C:0x30] = struct.pack('<I', len(g.acts[e])); g.act_names[e] = bytes(row)
    for pack, new in tables.items():
        if new: g.new[pack] = E.replace_in(g.raw[pack], new)
    mend(g, texts, st, rep); g.finish(); return rep


def problems(g, want, texts={}):
    """What of the arts is not as it should be in the files read now."""
    bad, entries = [], [C.afs_name(n) for n in g.tech_names]
    for o in want:
        c, param = o['code'], bytes.fromhex(o['param']); rows, pairs, ev, row = g.skill(o); say = lambda t: bad.append('%s %s: %s' % (c, o['name'], t))
        if o['effect'] not in entries or g.tech[entries.index(o['effect'])] != o['raw']: say('no effect')
        elif row != struct.pack('>HH', entries.index(o['effect']), FIRST_PART): say('itemTechList')
        if rows != numbers_of(param) or pairs != o['pairs']: say('numbers')
        if ev != bytes.fromhex(o['events']): say('events')
        for s, ms in o['moves'].items():
            files = g.files_of(g.act(o, s))
            for m in ms:
                if m['file'] not in files or files[m['file']][2] != m['bytes'] or files[m['file']][3] != m['ptrs']: say('no move ' + m['file'])
                for pack in (TBL, COMMON):
                    if g.mot(pack, o, s)[m['slot'] - slot_of(o, 0)] != (bytes.fromhex(m['row'])[:0x38], bytes.fromhex(m['timing'])): say('%s slot %d' % (pack, m['slot']))
        if g.common.get(c) != o['rarity'] or P.value_get(g.values, c)[0] != o['price']: say('rarity or price')
        for l, (name, text) in o['texts'].items():
            if g.text(l, c) != name or g.explain(l, c) != text: say('name or explanation (%s)' % l)
    return bad + ['%s: still the filler text (%s)' % (c, l) for c, by in texts.items() for l in by if X.blank(g.explain(l, c))]


def others(g, want, texts={}):
    """Everything the files say about all the rest: must be the same before and after."""
    mine = {o['code'] for o in want}; at = {(o['family'], o['kind']) for o in want}; out = {}; moves = {m['file'] for o in want for ms in o['moves'].values() for m in ms}
    out['effects'] = {C.afs_name(n): C.sha(d) for n, d in zip(g.tech_names, g.tech) if C.afs_name(n) not in {o['effect'] for o in want}}
    for e in range(len(g.acts)):
        fam = [o for o in want for s in 'MW' if g.act(o, s) == e]; out['moves %d' % e] = {n: C.sha(f[2] + repr(f[3]).encode() + f[4]) for n, f in g.files_of(e).items() if n not in moves} if fam else C.sha(g.acts[e])
    for pack in (TBL, COMMON):
        d = g.raw[pack] if pack not in g.new else g.new[pack]; fs = {f[1]: f for f in E.unpack(d)[0]}; out[pack + ' files'] = {n: C.sha(f[2]) for n, f in fs.items() if not n.startswith('MotTbl_')}; h = struct.unpack_from('>5I', d, 8); page = lambda x: E.up(x, 0x800)
        out[pack + ' pictures'] = C.sha(d[page(h[0]) + page(h[3]) + page(h[4]):])
        for n, f in fs.items():
            if n.startswith('MotTbl_'):
                b = f[2]; _, c, first = A.mot_rows(b); fam = int(n[7:9]); q = lambda s: A.u32(b, first + 0x40 * s + 0x38)
                out['%s %s' % (pack, n)] = {s: (b[first + 0x40 * s:first + 0x40 * s + 0x38] + (b[q(s):q(s) + 0x3C] if q(s) else b'')).hex() for s in range(c) if not any(fam == o['family'] and s in {m['slot'] for ms in o['moves'].values() for m in ms} for o in want)}
    for fam in A.FAMILIES:
        for k in range(7):
            if (fam, k) not in at: x = g.skill({'family': fam, 'kind': k}); out['skill %d %d' % (fam, k)] = repr(x)
    f = P.by_name(g.param, 'itemTechList'); r = f.root(); out['tech list'] = [bytes(f.d[a:a + 4]).hex() if (a - f.u32(r + 4)) // 4 not in {(p + 2) * 10 + k for p, k in at} else '' for a in range(f.u32(r), r, 4)]
    out['tables'] = {f.name: C.sha(bytes(f.d)) for f in g.param if not f.name.startswith(('itemSkillParam_', 'itemSkillEffect_', 'itemTechList', 'itemCommonInfo'))}
    c = g.common; out['stars'] = {(t, v, k + 1, i): c.f.d[c.groups(e)[0] + s + i] for t, v, e in c.all_entries() for k, (s, n) in enumerate(zip(c.groups(e)[3], c.groups(e)[4])) for i in range(n) if '%02x%02x%02x%02x' % (t, k + 1, i, v) not in mine and c.groups(e)[0] + s + i < len(c.f.d) and c.f.d[c.groups(e)[0] + s + i] != 0xC0}
    v, r = g.values, g.values.root(); keys = {int(x, 16) for x in mine}; out['prices'] = {}
    for t in range(1, 0x10):
        for var in range(v.u32(r + (t - 1) * 8)):
            s = v.u32(r + (t - 1) * 8 + 4) + var * 8
            for i in range(v.u16(s)):
                a = v.u32(s + 4) + 8 * i
                if v.u32(a) not in keys: out['prices'][t, var, v.u32(a)] = (v.u32(a + 4), v.u16(s + 2))
    where = {P.text_place(x) for x in mine}; own = {g.entry(x) for x in [*mine, *texts]}
    for l in U.LANGS:
        out['names ' + l] = {(f.name, a, i): s for f in g.texts[l] for a, ls in enumerate(P.text_groups(bytes(f.d))) for i, s in enumerate(ls) if (f.name.replace('_%s.' % l, '_AE.'), a, i) not in where}
        d = g.raw[U.EXPL[l]]; out['texts ' + l] = [C.sha(d[a:a + s]) if i not in own else '' for i, (a, s) in enumerate(P.read_afs(d)[0])]
    return out


def take_out(g, st, want):
    """What put wrote, out of files others have written since. What others put in stays."""
    own, rep = st.get('own', {}), []; entries = [C.afs_name(n) for n in g.tech_names]
    n = len(entries)
    while n and any(entries[n - 1] == o['effect'] for o in want): n -= 1
    for o in want:
        c, k = o['code'], o['kind']; f = g.f('itemSkillParam', o['family']); r = f.root(); at = f.u32(r + 8 + 4 * k)
        if 'effect ' + c not in own: continue
        if at: f.ptrs.remove(r + 8 + 4 * k); f.set32(r + 8 + 4 * k, 0); C.cut(f, at, 0x6C)
        f = g.f('itemSkillEffect', o['family']); r = f.root(); at = f.u32(r + 0x1C + 4 * k)
        if at: size = P.up(0x1E * f.d[r + 0x38 + k], 4); f.ptrs.remove(r + 0x1C + 4 * k); f.set32(r + 0x1C + 4 * k, 0); f.set32(r + 4 * k, own.get('value ' + c, 0xFFFFFFFF)); f.d[r + 0x38 + k] = 0; C.cut(f, at, size)
        if o['effect'] in entries and g.tech_row(o)[:2] == struct.pack('>H', entries.index(o['effect'])): f = P.by_name(g.param, 'itemTechList'); a = f.u32(f.root() + 4) + ((o['family'] + 2) * 10 + k) * 4; f.d[a:a + 4] = b'\xff' * 4
        if g.common.get(c) == own.get('stars ' + c): g.common.set(c, 0xC0)
        slot, key = P.value_slot(g.values, c); m, a = g.values.u16(slot), g.values.u32(slot + 4); ks = [g.values.u32(a + 8 * i) for i in range(m)]
        if key in ks and g.values.u32(a + 8 * ks.index(key) + 4) == own.get('price ' + c): C.cut(g.values, a + 8 * ks.index(key), 8); slot, _ = P.value_slot(g.values, c); g.values.set16(slot, m - 1)
        for l in U.LANGS:
            x, y = own.get('name %s %s' % (l, c)), own.get('explain %s %s' % (l, c))
            if x and g.text(l, c) == x[1]: g.set_text(l, c, x[0])
            if y and g.explain(l, c) == y[1]: g.entries[l][g.entry(c)] = bytes.fromhex(y[2])
        rep.append('%s %s: out' % (c, o['name']))
    for q, v in own.items():
        if q.startswith('pairs '): pairs_back(g.f('itemSkillParam', int(q[6:])), v)
    for q, v in own.items():
        w = q.split()
        if w[0] == 'mend' and g.explain(w[1], w[2]) == v[1]: g.entries[w[1]][g.entry(w[2])] = bytes.fromhex(v[0])
    if n < len(entries): g.tech, g.tech_names = g.tech[:n], g.tech_names[:n]; rep.append('%d effects out' % (len(entries) - n))
    left = [e for e in entries[:n] if any(e == o['effect'] for o in want)]
    if left: rep.append('effects that stay, since another tool put entries behind them: ' + ', '.join(left))
    for e, names in own.get('moves', {}).items():
        e = int(e); files, key = E.unpack(g.acts[e]); keep = [f for f in files if f[1] not in names]
        if len(keep) < len(files): g.acts[e] = E.pack(keep, [], key); row = bytearray(g.act_names[e]); row[0x2C:0x30] = struct.pack('<I', len(g.acts[e])); g.act_names[e] = bytes(row); rep.append('%d moves out of entry %d' % (len(files) - len(keep), e))
    for pack in (TBL, COMMON):
        by = collections.defaultdict(dict)
        for q, v in own.items():
            w = q.split()
            if w[0] == 'slot' and w[1] == pack: by[w[2]][int(w[3])] = bytes.fromhex(v)
        new = {t: without_rows(*g.tbl(pack, t)[2:4], s) for t, s in by.items()}
        if new: g.new[pack] = E.replace_in(g.raw[pack], new)
    g.finish(); return rep


def main():
    a = sys.argv[1:]; what = a[0] if a else ''; opt = lambda k, d: os.path.abspath(a[a.index(k) + 1]).replace('\\', '/') if k in a else d
    if what == 'numbers' and len(a) == 2: return numbers(a[1])
    if what == 'make' and len(a) == 3: return make(a[1], os.path.abspath(a[2]))
    if what == 'release' and len(a) == 3: return release(os.path.abspath(a[1]), a[2])
    if what == 'sheets': return sheets()
    if what == 'patch': return patch()
    if what not in ('check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    folder, data = os.path.abspath(a[1]), opt('--data', P.DATA); P.DATA = data; want, texts = wanted(folder), mends(folder); brief = lambda L: C.brief(L, '--all' in a); real = C.is_game(data)
    if what == 'check':
        bad = problems(Game(data), want, texts)
        if not bad: print('all %d arts are in, as they should be' % len(want)); return
        print('%d thing(s) not in:' % len(bad)); print('\n'.join('  ' + b for b in brief(bad))); print('go would:'); print('\n'.join('  ' + r for r in brief(put(Game(data), want, state(data), texts)))); return
    if P.game_running() and real: raise SystemExit('close the game first (it reads these files when it starts)')
    if real and not os.path.exists(os.path.join(folder, 'release.json')): raise SystemExit('these files are not a release (%s/<version>): the game is not filled from here' % RELEASES)
    with C.Locks(data, '--locked' not in a):
        g, st, kept = Game(data), state(data), os.path.join(data, KEPT)
        if what == 'go':
            before = others(g, want, texts); rep = put(g, want, st, texts)
            if g.new:
                os.makedirs(kept, exist_ok=True); sums = st.setdefault('files', {})
                for n in g.new:
                    P.backup(n) if real else None
                    if n in sums: sums[n] = {'before': sums[n]['before'], 'after': C.sha(g.new[n])} if sums[n]['after'] == C.sha(g.raw[n]) else {'before': '', 'after': ''}; continue
                    with open(os.path.join(kept, n), 'wb') as f: f.write(g.raw[n])
                    sums[n] = {'before': C.sha(g.raw[n]), 'after': C.sha(g.new[n])}
                with open(os.path.join(kept, 'made.json'), 'w') as f: json.dump(st, f, indent=1)
                C.write(data, g.new, g.raw)
            back = Game(data); bad = problems(back, want, texts) + U.same(before, others(back, want, texts))
            if bad: raise SystemExit('read back wrong, run undo: ' + '; '.join(bad[:20]))
            print('\n'.join(brief(rep)) or 'everything is in already'); print('written:', ', '.join(g.new) or 'nothing'); print('read back: they are in, everything else is as it was')
        else:
            if not st: print('nothing of this tool is in the game files'); return
            if real and '--held-checked' not in a: raise SystemExit('a character who knows one of these arts would name an art the game no longer has. Sure that nobody does: undo with --held-checked')
            before = others(g, want, texts); rep = take_out(g, st, want)
            for n, s in st.get('files', {}).items():
                p = os.path.join(kept, n)
                if s['after'] and s['after'] == C.sha(g.raw[n]) and os.path.exists(p):
                    b = open(p, 'rb').read()
                    if C.sha(b) == s['before']: g.new[n] = b; rep.append(n + ': the very bytes from before')
            g.new = {n: b for n, b in g.new.items() if b != g.raw[n]}; C.write(data, g.new, g.raw); shutil.rmtree(kept, ignore_errors=True)
            bad = U.same(before, others(Game(data), want, texts)); print('\n'.join(brief(rep))); print('written:', ', '.join(g.new) or 'nothing')
            if bad: raise SystemExit('something else changed: ' + '; '.join(bad[:20]))


COUNTER = 'clad-6-photon-arts'


def rows_into(name, new, key):
    """Our rows of a sheet made anew; nobody else's row is touched, the file's way of writing stays."""
    path = os.path.join(P.SHEETS, name); text = open(path, encoding='utf-8', newline='').read(); d = json.loads(text); nl = '\r\n' if '\r\n' in text else '\n'
    js = lambda: json.dumps(d, indent=1, ensure_ascii=False).replace('\n', nl) + text[len(text.rstrip()):]
    if js() != text: raise SystemExit(name + ' is written another way than this tool would')
    keep = [r for r in d['rows'] if TAG not in str(r.get('source', ''))]; clash = {r[key] for r in keep} & {r[key] for r in new}
    if clash: raise SystemExit('%s has rows of others for %s' % (name, sorted(clash)))
    by = {r[key]: r for r in new}; d['rows'] = [by.pop(r[key], r) if TAG in str(r.get('source', '')) else r for r in d['rows'] if TAG not in str(r.get('source', '')) or r[key] in by]; d['rows'] += [r for r in new if r[key] in by]      # each in the place it had (added 2026-12-26)
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(js())
    print('%s: %d row(s)' % (name, len(new)))


def sheets():
    """What the server needs to know of the arts that are on: what they are (photon_arts), what their disks are (item_details, item_values, item_catalog), who sells them (shops, shop_items)."""
    s = sheet(); rows = [r for r in s['rows'] if r['on']]; arts, det, val, cat, shop = [], [], [], [], []
    for i, r in enumerate(rows):
        c, t = r['code'], r['tiers']; src = 'pspi_arts.json; ' + TAG
        arts.append({'id': 'art-%02x%02x' % (r['family'], r['kind']), 'code': c, 'disk': c, 'category': 'skill', 'name': r['name'], 'family': r['family'], 'kind': r['kind'], 'starter': False, 'max_level': 10 * len(t),
                     'attack_percent': t[0]['attack'], 'accuracy_percent': t[0]['accuracy'], 'pp_cost': t[0]['pp'], 'exp': t[0]['exp'], 'tiers': [{k: x[k] for k in ('head', 'exp', 'exp_step', 'attack', 'attack_growth', 'accuracy', 'accuracy_growth', 'pairs')} for x in t],
                     'wiki': 'none: first in %s, numbers from Infinity brought to our scale' % r['first_in'], 'source': src})
        det.append({'id': 'item-' + c, 'item': c, 'detail': '0' * 48, 'tail': '63' + '0' * 38, 'equip': '0' * 32, 'pp_seconds': 0, 'grind_pp': '0' * 20, 'grind_atp': '0' * 20, 'source': src})
        sell = P.sell_of(1000, PRICE); val.append({'id': 'value-' + c, 'item': c, 'price': PRICE, 'sell': sell, 'source': src}); cat.append({'id': 'item-' + c, 'item': c, 'name': r['name'], 'folder': 'Disks - Skills', 'price': PRICE, 'sell': sell, 'source': src})
        shop.append({'id': '%s-%s' % (COUNTER, c), 'counter': COUNTER, 'order': i, 'item': c, 'name': r['name'], 'price': PRICE, 'source': src})
    folder = next((x['folder'] for x in U.load('item_catalog.json') if x['item'].startswith('04') and TAG not in x['source']), None)
    if folder: [x.update(folder=folder) for x in cat]
    for name, new, key in (('photon_arts.json', arts, 'code'), ('item_details.json', det, 'item'), ('item_values.json', val, 'item'), ('item_catalog.json', cat, 'item'), ('shop_items.json', shop, 'id'), ('shops.json', [dict(s['counter'], source=s['counter']['source'] + '; ' + TAG)], 'id')): rows_into(name, new, key)
    # the later parts (added 2026-12-26): the sheet's own way of writing, a row a line; tools/art_parts.py reads the same numbers from the game's files
    path = os.path.join(P.SHEETS, 'art_parts.json'); text = open(path, encoding='utf-8', newline='').read(); d = json.loads(text); mine = {r['code'] for r in rows}; nl = '\r\n' if '\r\n' in text else '\n'
    line = lambda t: [dict(zip(('attack', 'growth'), p)) for p in t['later']] + [None] * (2 - len(t['later'])); order = [r['code'] for r in U.load('photon_arts.json')]
    d['rows'] = sorted([r for r in d['rows'] if r['code'] not in mine] + [{'code': r['code'], 'name': r['name'], 'parts': [line(t) for t in r['tiers']]} for r in rows if any(t['later'] for t in r['tiers'])], key=lambda r: order.index(r['code']))
    head = {k: v for k, v in d.items() if k not in ('rows', 'strong')}; put_ = lambda L: ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in L)
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write((json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + put_(d['rows']) + '\n ],\n "strong": [\n' + put_(d['strong']) + '\n ]\n}\n').replace('\n', nl))
    print('art_parts.json:', sum(r['code'] in mine for r in d['rows']), 'row(s)')


if __name__ == '__main__': main()
