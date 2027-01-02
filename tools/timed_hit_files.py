"""AOTI's sign and sound for a timed hit in the beta's data files (added 2026-12-29). Dev tool, never shipped.

usage: python -I tools/timed_hit_files.py check --data <DATA folder>     is AOTI's sign and sound in there, whole? (changes nothing)
       python -I tools/timed_hit_files.py write --data <DATA folder>     puts them in; a second run changes nothing
       python -I tools/timed_hit_files.py undo  --data <DATA folder>     puts the first copies back
       --aoti <folder>: AOTI's su_ParticleCommonSu.nbl and PLAYER.csb (default E:/psu-work/aotiweapons/timed_hits)

There is no default for --data on purpose: the tool never picks the live game by itself.

The sign: su_ParticleCommonSu.nbl gets AOTI's eff_com_critical.ynt and .dat as its last two files. 110 of 110 .dat and 119 of 120 .ynt files both
games have are the same byte for byte, so nothing is converted. Its two pictures (eff_soft_light, eff_slicer) are in ga_ParticleCommonGa.nbl, where
ef_pl_levelup and attack_extra get them too. The game finds an effect by its name in a table of 110 names (8274CAC0): a patch has to give one of
them this name (821A5B90 then loads <name>.dat and <name>.ynt from the pack; without the files it plays nothing).

The sound: xa_SoundData.afs, third pack (SoundData1.nbl), PLAYER.csb = sound bank 40FB gets cue 100, CRTSUCCESS (id 40FB0064). The bank is not
replaced by AOTI's: 11 of the first 100 sounds and 18 loudness or pitch values differ there. Only three rows are added (cue, synth, sound).
AOTI's PC program plays 701A9 for a timed hit = group 1, entry 7 of its PLAYER.dat (93 + 8 cues), the same recording as CRTSUCCESS."""
import argparse, hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nbl, pack_check
import pc_items as P
sys.path.insert(0, os.path.expanduser('~/psu-work/items/clothes').replace('\\', '/'))

AOTI = 'E:/psu-work/aotiweapons/timed_hits'
AOTI_MD5 = {'su_ParticleCommonSu.nbl': '3b825d0eee0e34bf5133abd4068f7276', 'PLAYER.csb': 'd374a3127d2fc542ae9becd1bb726f47'}
SIGN, SOUND = 'su_ParticleCommonSu.nbl', 'xa_SoundData.afs'
KEPT = 'Timed hits backup'
SIGN_FILES = ['eff_com_critical.ynt', 'eff_com_critical.dat']      # AOTI's order: the texture list, then the effect
PACK, BANK, CUE, CUE_ID = 'SoundData1.nbl', 'PLAYER.csb', 'CRTSUCCESS', 100

md5 = lambda b: hashlib.md5(b).hexdigest()


class Wrong(Exception):
    pass


def need(ok, what):
    if not ok:
        raise Wrong(what)


# ---- CRI's @UTF tables

SIZES = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'Q', 7: 'q', 8: 'f'}


def utf(b):
    """{'name', 'cols': [(name, kind, constant)], 'rows': [{column: value}]} of a @UTF table."""
    need(b[:4] == b'@UTF', 'not a @UTF table')
    t = b[8:8 + struct.unpack('>I', b[4:8])[0]]
    rows, strs, data, name, nc, width, nr = struct.unpack('>IIIIHHI', t[:24])

    def text(o): return t[strs + o:t.index(b'\0', strs + o)].decode('latin1')

    def value(kind, o):
        if kind == 0xA:
            return text(struct.unpack('>I', t[o:o + 4])[0]), o + 4
        if kind == 0xB:
            a, n = struct.unpack('>II', t[o:o + 8])
            return t[data + a:data + a + n], o + 8
        n = struct.calcsize(SIZES[kind])
        return struct.unpack('>' + SIZES[kind], t[o:o + n])[0], o + n
    o, cols, out = 24, [], []
    for _ in range(nc):
        kind, nm, const = t[o], text(struct.unpack('>I', t[o + 1:o + 5])[0]), None
        o += 5
        if kind >> 4 == 3:
            const, o = value(kind & 15, o)
        cols.append((nm, kind, const))
    for r in range(nr):
        o, row = rows + r * width, {}
        for nm, kind, const in cols:
            if kind >> 4 == 5:
                row[nm], o = value(kind & 15, o)
            elif kind >> 4 == 3:
                row[nm] = const
        out.append(row)
    return {'name': text(name), 'cols': cols, 'rows': out}


def utf_write(u):
    """The table's bytes as Sega's tool wrote them: every text once, in the order it turns up; the data one after the other."""
    strs, at, data = bytearray(b'<NULL>\0'), {'<NULL>': 0}, bytearray()

    def text(x):
        if x not in at:
            at[x] = len(strs)
            strs.extend(x.encode('latin1') + b'\0')
        return at[x]

    def value(kind, v):
        if kind == 0xA:
            return struct.pack('>I', text(v))
        if kind == 0xB:
            data.extend(v)
            return struct.pack('>II', len(data) - len(v), len(v))
        return struct.pack('>' + SIZES[kind], v)
    name = text(u['name'])
    names = [text(c[0]) for c in u['cols']]
    head = b''.join(bytes([k]) + struct.pack('>I', n) + (value(k & 15, c) if k >> 4 == 3 else b'') for (_, k, c), n in zip(u['cols'], names))
    rows = [b''.join(value(k & 15, r[nm]) for nm, k, _ in u['cols'] if k >> 4 == 5) for r in u['rows']]
    width = len(rows[0]) if rows else 0
    ro = 24 + len(head)
    so = ro + width * len(rows)
    t = struct.pack('>IIIIHHI', ro, so, so + len(strs), name, len(u['cols']), width, len(rows)) + head + b''.join(rows) + strs + data
    return b'@UTF' + struct.pack('>I', len(t)) + t


def bank(b):
    """(the outer table, {'CUE', 'SYNTH', 'SOUND_ELEMENT', ...: table}) of a .csb."""
    u = utf(b)
    return u, {r['name']: utf(r['utf']) for r in u['rows']}


def cue_rows(b):
    """The cue's three rows {table: row}, or None when the bank has no cue 100."""
    _, t = bank(b)
    cue = [r for r in t['CUE']['rows'] if r['id'] == CUE_ID]
    if not cue:
        return None
    need(len(cue) == 1 and cue[0]['name'] == CUE, 'cue %d is %s, not %s' % (CUE_ID, cue[0]['name'], CUE))
    syn = [r for r in t['SYNTH']['rows'] if r['synname'] == cue[0]['synth']]
    need(len(syn) == 1 and syn[0]['syntype'] == 0 and not syn[0]['issetname'], 'the cue\'s synth is not a plain sound')
    snd = [r for r in t['SOUND_ELEMENT']['rows'] if r['name'] == syn[0]['lnkname']]
    need(len(snd) == 1, 'the cue has no sound data')
    return {'CUE': cue[0], 'SYNTH': syn[0], 'SOUND_ELEMENT': snd[0]}


def bank_with(b, rows):
    """The bank with the three rows behind its own ones."""
    u, t = bank(b)
    need(utf_write(u) == b and all(utf_write(t[r['name']]) == r['utf'] for r in u['rows']), 'this tool can\'t write the bank back as it was')
    need(sorted(r['id'] for r in t['CUE']['rows']) == list(range(CUE_ID)), 'the bank\'s cues are not 0-%d' % (CUE_ID - 1))
    for nm, row in rows.items():
        need(set(row) == {c[0] for c in t[nm]['cols'] if c[1] >> 4 != 1}, nm + ': other columns')      # kind 1x: a column without values
        t[nm]['rows'].append(row)
    for r in u['rows']:
        r['utf'] = utf_write(t[r['name']])
    new = utf_write(u)
    # read back: everything the bank had is still there, in the same place, plus one row in three tables
    was, now = bank(b)[1], bank(new)[1]
    need(list(was) == list(now), 'the bank\'s tables changed')
    for nm in was:
        k = len(was[nm]['rows'])
        need(now[nm]['cols'] == was[nm]['cols'] and now[nm]['rows'][:k] == was[nm]['rows'], nm + ': an existing sound changed')
        need(now[nm]['rows'][k:] == ([rows[nm]] if nm in rows else []), nm + ': the new row is wrong')
    return new


# ---- packs

def pack(d):
    """(nblio's part, {name: (bytes, pointer offsets, lead without the step, sub)})."""
    import nblio
    p = nblio.read(d)
    return p, {nblio.name(e): (b, tuple(o), bytes(e['lead'][:4] + e['lead'][8:]), bytes(e['sub'])) for e, (n, b, o) in zip(p['entries'], nblio.files(p))}


def walkable(d, what):
    bad = pack_check.problems(d)
    need(not bad, '%s: %s' % (what, '; '.join(bad)))


def sign_with(d, aoti):
    """The effect pack with AOTI's two files as the last ones; every other file, and the pictures behind them, as before."""
    import nblio
    p, have = pack(d)
    _, theirs = pack(aoti)
    body, ptrs, start = bytearray(p['body']), list(p['ptrs']), len(p['entries'])
    lead = {nblio.name(e): e['lead'] for e in nblio.read(aoti)['entries']}
    last = p['entries'][-1]['lead'][4:8]
    for nm in SIGN_FILES:
        b, offs, _, sub = theirs[nm]
        body += bytes(nblio.Up(len(body), 0x20) - len(body))
        pos, b = len(body), bytearray(b)
        for at in offs:
            nblio.pbe(b, at, nblio.Be(b, at) + pos)
        p['entries'].append({'lead': lead[nm], 'name': nm.encode('ascii').ljust(0x20, b'\0'), 'nums': [pos, len(b), len(ptrs) * 4, len(offs) * 4], 'sub': bytearray(sub)})
        ptrs += [pos + at for at in offs]
        body += b
    body += bytes(nblio.Up(len(body), 0x20) - len(body))
    p['entries'][-1]['lead'] = p['entries'][-1]['lead'][:4] + last + p['entries'][-1]['lead'][8:]      # the last entry's step as the game's packs have it
    p['body'], p['ptrs'] = bytes(body), ptrs
    head = bytearray(p['head'])
    head[6:8] = struct.pack('>H', struct.unpack('>H', head[6:8])[0] + sum(len(nm) + 1 for nm in SIGN_FILES))
    p['head'] = bytes(head)
    tail = d[p['end']:]
    new = nblio.write_keyed(p, nblio.prs_pack_many([p['body']])[0], p['key'], [nblio.Be(d, 0x20 + 4 * i) for i in range(4)]) + tail
    walkable(new, SIGN)
    q, now = pack(new)
    need(list(now)[:start] == list(have) and all(now[n] == have[n] for n in have), 'an effect that was there changed')
    need(list(now)[start:] == SIGN_FILES and all(now[n] == theirs[n] for n in SIGN_FILES), 'AOTI\'s files don\'t read back')
    need(new[q['end']:] == tail, 'the pictures moved')
    return new


def sound_pack(d):
    """(number of the AFS entry, its pack) of SoundData1.nbl."""
    ents, names = P.read_afs(d)
    k = P.afs_names(names, len(ents)).index(PACK)
    return k, d[ents[k][0]:ents[k][0] + ents[k][1]]


def sound_with(d, rows):
    import nblio
    k, old = sound_pack(d)
    p, have = pack(old)
    need(p['key'] == 0 and nblio.Be(old, 20) == 0 and p['end'] == len(old), PACK + ' is not the plain pack it was')
    nblio.relayout(p, {BANK: (bank_with(have[BANK][0], rows), have[BANK][1])})
    w = bytearray(nblio.write_keyed(p, p['body'], 0, [nblio.Be(old, 0x20 + 4 * i) for i in range(4)]))
    nblio.pbe(w, 20, 0)      # not compressed: the header says 0
    w = bytes(w)
    walkable(w, PACK)
    now = pack(w)[1]
    need(list(now) == list(have) and all(now[n] == have[n] for n in have if n != BANK), 'another sound bank changed')
    new = P.write_afs(d, {k: w})
    (a, an), (b, bn) = P.read_afs(d), P.read_afs(new)
    need(all(d[o:o + s] == new[q:q + r] for i, ((o, s), (q, r)) in enumerate(zip(a, b)) if i != k) and len(a) == len(b), 'another pack in the .afs changed')
    need(P.afs_names(an, len(a)) == P.afs_names(bn, len(b)), 'the .afs lost a name')
    return new


# ---- the two files' state: 'missing', 'there', or Wrong

def aoti_file(folder, name):
    with open(os.path.join(folder, name), 'rb') as f:
        b = f.read()
    need(md5(b) == AOTI_MD5[name], '%s in %s is not AOTI\'s' % (name, folder))
    return b


def sign_state(d, aoti):
    walkable(d, SIGN)
    have, theirs = pack(d)[1], pack(aoti)[1]
    there = [n for n in SIGN_FILES if n in have]
    if not there:
        return 'missing'
    need(there == SIGN_FILES, 'only ' + there[0] + ' is in the pack')
    for n in SIGN_FILES:
        need(have[n] == theirs[n], n + ' is not AOTI\'s')
    return 'there'


def sound_state(d, rows):
    _, w = sound_pack(d)
    walkable(w, PACK)
    got = cue_rows(pack(w)[1][BANK][0])
    if got is None:
        return 'missing'
    need(got == rows, 'cue %d is not AOTI\'s' % CUE_ID)
    return 'there'


def read(path):
    with open(path, 'rb') as f:
        return f.read()


def put(path, b):
    """The file in one step: a crash half way leaves the old one."""
    with open(path + '.new', 'wb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    need(md5(read(path + '.new')) == md5(b), 'written wrong: ' + path)
    os.replace(path + '.new', path)


def main():
    ap = argparse.ArgumentParser(description='AOTI\'s sign and sound for a timed hit')
    ap.add_argument('do', choices=['check', 'write', 'undo'])
    ap.add_argument('--data', required=True)
    ap.add_argument('--aoti', default=AOTI)
    a = ap.parse_args()
    data, kept = a.data, os.path.join(a.data, KEPT)
    note = os.path.join(kept, 'made.json')      # {file: md5 this tool wrote}
    if a.do != 'check' and P.game_running() and os.path.abspath(data).lower().startswith(os.path.abspath(P.GAME).lower()):
        raise SystemExit('close the game first')
    made = P.read_json(note, {})

    if a.do == 'undo':
        if not made:
            print('nothing to put back')
            return 0
        bad = [n for n, m in made.items() if md5(read(os.path.join(data, n))) not in (m, md5(read(os.path.join(kept, n))))]
        if bad:
            print('changed by something else since, nothing put back: ' + ', '.join(bad))
            return 1
        for n in made:
            put(os.path.join(data, n), read(os.path.join(kept, n)))
            os.remove(os.path.join(kept, n))
            print('%s: the first copy is back' % n)
        os.remove(note)
        if not os.listdir(kept):
            os.rmdir(kept)
        return 0

    sign, rows = aoti_file(a.aoti, SIGN), cue_rows(aoti_file(a.aoti, 'PLAYER.csb'))
    jobs = [(SIGN, sign_state, sign_with, sign, 'the sign, eff_com_critical'), (SOUND, sound_state, sound_with, rows, 'the sound, id 40FB%04X' % CUE_ID)]
    left, ready = 0, []
    for name, state, change, extra, what in jobs:
        old = read(os.path.join(data, name))
        try:
            there = state(old, extra) == 'there'
            if a.do == 'write' and not there:
                ready.append((name, old, change(old, extra), what))
                continue
        except Wrong as e:
            print('%s: WRONG: %s' % (name, e))
            left += 1
            ready = None
            break
        print('%s: %s is %s (%d bytes)' % (name, what, 'there' if there else 'not there', len(old)))
        left += not there
    if a.do == 'write' and ready is None:
        print('nothing written')
    for name, old, new, what in ready or []:      # only when both files could be made
        os.makedirs(kept, exist_ok=True)
        first = os.path.join(kept, name)
        if os.path.exists(first) and read(first) != old:      # another tool changed the file since (and took our part out): the older copy stays beside it
            k = 1
            while os.path.exists('%s.%d' % (first, k)):
                k += 1
            os.rename(first, '%s.%d' % (first, k))
        if not os.path.exists(first):
            put(first, old)
        made[name] = md5(new)
        with open(note, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(made, f, indent=1)
        put(os.path.join(data, name), new)
        print('%s: %s added, %d -> %d bytes' % (name, what, len(old), len(new)))
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
