"""AOTI 360's weapon models as the beta's, any weapon type (added 2026-12-29). Dev tool, never shipped. Used by tools/aoti_unused.py (whips, slicers); for whoever brings over the other types.

usage: python -X utf8 tools/aoti_models.py convert <slot or IW_...nbl> <out.nbl>          one model; prints what is in it
       python -X utf8 tools/aoti_models.py add <copy of DATA> <weapon code> <slot>        the same into a copy's xf_ItemWeaponAll.afs, as UW_<code>.nbl at the end, and its place in itemWeaponList
       python -X utf8 tools/aoti_models.py check [<folder for pictures>]                  every AOTI slot of a weapon we lack (E:/psu-work/aotimissing/catalogue.json; without it: every slot); lists what doesn't convert
From Python:  import aoti_models as M;  data, told = M.convert(445);  archive, slot = M.append(archive, 'UW_010c0002.nbl', data);  place = (slot, M.PIECE[12])

What the program wants of a weapon's archive (821CBE40): by its piece number, the second number in itemWeaponList, it takes one part name from its table 82746AB0, and for knuckles, twin sabers, daggers,
claws and handguns (820169F0: types with a second hand) also the next one; it asks the archive for <name>.ynj, .yna, .ynt and, if there is one, .ynm. The table ends with the beta's own weapons, so an AOTI
model takes the names of the first weapon of its type (PIECE): they are looked up in its own archive only, and many weapons may share them. In a pair the first name is the right hand's, the second the left's.
What convert does: the parts get those names; <part>_00.ynm, the model's own movement, becomes <part>.ynm when there is none; every shape, also extra ones (rr.ynj, a bullet, a bow's string), is laid out as
the beta's, version 3 to 0; the file list goes; parts first, then the rest in its order; the pictures behind, deciphered. Then all is read back: every shape turned into AOTI's again must be AOTI's bytes.
What it does not do: make the program play effects (.dat with their .ynt and .ynj, a shot, a glow) or movements past the first (_01.ynm) it has no name for. They come along and lie still; `extras` names them. A shape without a mesh (an effect's helper, four archives have one)
stays out, `left_out`: the beta has none, and how its loader would take it is not known."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

AFS = 'E:/psu-work/items/aoti/xf_ItemWeaponAll.afs'
LAYOUT = 'E:/psu-work/items/mags/models.py'      # to_beta and from_beta, what laid AOTI's mag models out; only what it defines is used
CATALOGUE = 'E:/psu-work/aotimissing/catalogue.json'
NAMES, HANDS = 0x82746AB0, 0x820169F0
# the first weapon of each type in the beta's itemWeaponList; T-Mags (26) and R-Mags (27) are held as wands and machineguns (tools/mag_types_patch.py)
PIECE = {1: 0, 2: 39, 3: 103, 4: 136, 5: 148, 6: 160, 7: 238, 8: 308, 9: 336, 10: 375, 11: 410, 12: 424, 13: 434, 14: 444, 15: 468, 16: 485, 17: 504, 18: 516, 19: 527, 20: 593, 21: 626, 22: 636, 23: 646, 24: 670, 25: 690, 26: 690, 27: 646}
_kept = {}


def _once(k, f):
    if k not in _kept: _kept[k] = f()
    return _kept[k]


def layout():
    import aoti_weapons as A
    return _once('layout', lambda: A.defined(LAYOUT, 'def main():'))


def archive():
    """(models, names) of AOTI's archive."""
    import unused_weapons as U
    def read(): d, n = U.C.afs_read(open(AFS, 'rb').read()); return d, [U.C.afs_name(x) for x in n]
    return _once('afs', read)


def part_names(t, piece=None):
    """What the program calls a type's parts, from its own table: one name, or the right and the left hand's."""
    import patch_check
    image = _once('image', patch_check.image); word = lambda a: struct.unpack_from('>I', image, a - 0x82000000)[0]; p = PIECE[t] if piece is None else piece
    like = {26: 25, 27: 23}.get(t, t); two = image[HANDS - 0x82000000 + 2 * like - 1] != 7      # 7: no second model
    out = [image[word(NAMES + 4 * (p + i)) - 0x82000000:][:40].split(b'\0')[0].decode() for i in range(1 + two)]
    if any(not n.endswith('.y') for n in out): raise ValueError('piece %d is no weapon part: %s' % (p, out))
    return [n[:-2] for n in out]


def convert(which, piece=None):
    """(the archive for the beta, what is in it). which: a slot of AOTI's archive or its file name. ValueError says what doesn't fit."""
    d = layout(); data, names = archive(); slot = names.index(which) if isinstance(which, str) else which; name = names[slot]; raw = data[slot]
    if not name.startswith('IW_'): raise ValueError('%s is no weapon model' % name)
    t = int(name[3:5]); want = part_names(t, piece); q = d['nyob'].nbl.part(raw)
    fs = [f for f in d['files_of'](q) if not f['name'].endswith('_filelist.rel') and f['name'] != 'ypdCompileListTmp.ynt']
    bare = [f['name'] for f in fs if f['name'].endswith('.ynj') and d['Be'](f['data'], 0xC) == 3 and d['Be'](f['data'], 0x14) == 0xFFFFFFFF]; fs = [f for f in fs if f['name'] not in bare]
    parts = [f['name'][:-4] for f in fs if f['name'].endswith('.ynj') and f['name'].startswith(('wp_', 'mp_'))]
    if len(parts) != len(want): raise ValueError('%s: %d parts %s, the program wants %d' % (name, len(parts), parts, len(want)))
    if len(parts) == 2: parts.sort(key=lambda n: {'_r': 0, '_l': 1}.get(n[-2:], 2)); assert [n[-2:] for n in parts] == [n[-2:] for n in want], (name, parts, want)
    has = {f['name'] for f in fs}; new = {}
    for p, w in zip(parts, want):
        for f in has:
            b, ext = f.rsplit('.', 1)
            if b == p: new[f] = w + '.' + ext
        for own in (p + '_00.ynm', p[:-2] + '_00.ynm'):
            if own in has and p + '.ynm' not in has and own not in new: new[own] = w + '.ynm'; break
        for ext in ('.ynj', '.yna', '.ynt'):
            if p + ext not in has: raise ValueError('%s: no %s%s' % (name, p, ext))
    after = [new.get(f['name'], f['name']) for f in fs]
    if len(set(after)) != len(after) or max(map(len, after)) > 0x1F: raise ValueError('%s: a name twice or too long' % name)
    orig = {n: (bytes(f['data']), list(f['ptrs'])) for n, f in zip(after, fs)}
    for n, f in zip(after, fs):
        f['name'] = n
        if n.endswith('.ynj') and d['Be'](f['data'], 0xC) != 0:
            f['data'], f['ptrs'], _ = d['to_beta'](f['data'], f['ptrs'])
            if d['Be'](f['data'], 0xC) != 0: raise ValueError("%s: %s is not in the beta's layout" % (name, n))
    head = [next(f for f in fs if f['name'] == w + e) for w in want for e in ('.yna', '.ynt', '.ynj')]; fs = head + [f for f in fs if not any(f is h for h in head)]
    for k, f in enumerate(fs): f['chunk'] = 0x60000000 if k + 1 < len(fs) else 0
    packed = bytearray(d['pack'](fs, q['ver'])); pic = d['tex_part'](raw); packed[0x20:0x30] = raw[0x20:0x30]
    if pic <= 0: raise ValueError('%s: no pictures' % name)
    out = bytes(packed) + d['decipher_tex'](raw, pic, q['key'])
    back = d['files_of'](d['nyob'].nbl.part(out))
    if [f['name'] for f in back] != [f['name'] for f in fs]: raise ValueError('%s: read back in another order' % name)
    for f in back:
        o, p = orig[f['name']]; y, r = f['data'], f['ptrs']
        if f['name'].endswith('.ynj'):
            d['check_shape'](y, r, f['name'])
            if d['Be'](o, 0xC) != 0:
                _, _, block = d['to_beta'](o, p); y, r = d['from_beta'](y, r, block, len(o))
                if d['be_size'](o): y = y[:0x10] + struct.pack('>I', d['Le'](y, 0x10)) + y[0x14:]
        if bytes(y) != o or list(r) != p: raise ValueError('%s: %s read back wrong' % (name, f['name']))
    if d['decipher_tex'](out, d['tex_part'](out), 0) != d['decipher_tex'](raw, pic, q['key']): raise ValueError(name + ': other pictures')
    return out, {'slot': slot, 'file': name, 'type': t, 'piece': PIECE[t] if piece is None else piece, 'parts': dict(zip(want, parts)), 'moves': any(f['name'] == w + '.ynm' for w in want for f in fs),
                 'extras': [f['name'] for f in fs if f['name'].rsplit('.', 1)[0] not in want], 'left_out': bare, 'size': len(out)}


def append(afs, name, model):
    """(a weapon archive's bytes with one model more, its slot). The names table and every old model stay; the same name with the same bytes is not added twice."""
    import unused_weapons as U
    datas, names = U.C.afs_read(afs); have = {U.C.afs_name(n): i for i, n in enumerate(names)}
    if name in have:
        if datas[have[name]] != model: raise ValueError(name + ' is in the archive already and is another model')
        return afs, have[name]
    if len(name) > 0x1F: raise ValueError(name + ' is too long')
    if len(datas) >= U.MODEL_ROOM: raise ValueError('%d models are the most the game patch lets the game load (rows weapon-models-*)' % U.MODEL_ROOM)
    row = bytearray(names[0]); row[:32] = name.encode().ljust(32, b'\0'); row[0x2C:0x30] = struct.pack('<I', len(model)); return U.C.afs_write(afs, datas + [model], names + [bytes(row)]), len(datas)


def add(data, code, which):
    """A model into a copy of the game's files."""
    import pc_items as P, unused_weapons as U
    if U.C.is_game(data): raise SystemExit("this is the game's own folder: weapons go in by a release (tools/unused_weapons.py)")
    path = os.path.join(data, U.AFS); model, told = convert(which); t = U.kind_of(code)
    if t != told['type']: raise SystemExit('%s is of type %d, the model of type %d' % (code, t, told['type']))
    afs, slot = append(open(path, 'rb').read(), 'UW_%s.nbl' % code, model); files = P.read_nbl(os.path.join(data, P.PARAM)); f = P.by_name(files, 'itemWeaponList')
    if U.number_of(code) > 14: raise SystemExit('itemWeaponList has 15 places a maker, none for %s' % code)
    at = f.root() + ((((t if t > 25 else t - 1) * 4 + U.maker_of(code)) * 15) + U.number_of(code)) * 4      # the T- and R-Mags' types stand behind the program's own (tools/mag_types.py)
    if f.u32(at) not in (0xFFFFFFFF, slot << 16 | told['piece']): raise SystemExit('the place of %s is taken: %08X' % (code, f.u32(at)))
    f.set16(at, slot); f.set16(at + 2, told['piece'])
    for p, b in ((path, afs), (os.path.join(data, P.PARAM), P.pack_nbl(files))):
        with open(p, 'wb') as h: h.write(b)
    datas, _ = U.C.afs_read(open(path, 'rb').read()); assert datas[slot] == model
    print(code, 'model', slot, 'piece', told['piece'], told)


def check(pictures=None):
    data, names = archive()
    if os.path.exists(CATALOGUE): rows = [r for r in json.load(open(CATALOGUE, encoding='utf-8'))['rows'] if r['in_game'] != 'yes']; want = {s: r['name'] for r in rows for s in r['aoti_slots']}
    else: want = {i: n for i, n in enumerate(names) if n.startswith('IW_')}
    good, bad = {}, []
    for s, n in sorted(want.items()):
        try: good[s] = convert(s)
        except Exception as e: bad.append((s, names[s], n, '%s: %s' % (type(e).__name__, e)))
    told = [t for _, t in good.values()]; ends = {}
    for t in told:
        for x in t['extras']: ends.setdefault('shapes' if x.endswith('.ynj') else 'effects (.dat)' if x.endswith('.dat') else 'movements' if x.endswith('.ynm') else 'other', set()).add(t['slot'])
    print('%d slots of weapons we lack: %d convert and read back, %d do not' % (len(want), len(good), len(bad))); [print('  slot %d %s %s: %s' % b) for b in bad]
    print('pairs %d, with a movement of their own %d; that bring more: %s' % (sum(len(t['parts']) == 2 for t in told), sum(t['moves'] for t in told), {k: len(v) for k, v in ends.items()}))
    print('together %.1f MB, the biggest %d KB (%s)' % (sum(t['size'] for t in told) / 1e6, max(t['size'] for t in told) // 1024, max(told, key=lambda t: t['size'])['file']))
    out = [t for t in told if t['left_out']]; print('of these, without a helper shape that has no mesh:', '; '.join('slot %d %s %s (%s)' % (t['slot'], t['file'], want[t['slot']], ', '.join(t['left_out'])) for t in out) or 'none')
    if good:      # the check checks itself: a byte changed in a shape, and a pair asked for as a single weapon, must be noticed
        s = min(good); d = layout(); real = d['to_beta']; d['to_beta'] = lambda y, p: (lambda o: (bytes(o[0][:len(o[0]) // 2]) + bytes([o[0][len(o[0]) // 2] ^ 1]) + bytes(o[0][len(o[0]) // 2 + 1:]), o[1], o[2]))(real(y, p))
        try: convert(s); print('a changed byte: NOT NOTICED'); bad.append(s)
        except Exception as e: print('a changed byte is noticed:', str(e)[:80] or type(e).__name__)
        d['to_beta'] = real
        two = next((k for k, (_, t) in sorted(good.items()) if len(t['parts']) == 2), None)
        if two is not None:
            hands = globals()['part_names']; globals()['part_names'] = lambda t, piece=None: hands(9)
            try: convert(two); print('a pair as one weapon: NOT NOTICED'); bad.append(two)
            except Exception as e: print('a pair as one weapon is noticed:', str(e)[:110])
            globals()['part_names'] = hands
    if pictures: draw(good, want, pictures)
    return bad


def draw(good, want, folder):
    """All of them on sheets, drawn from the converted bytes (E:/psu-work/weapon-pics/draw.py)."""
    import tempfile, struct as S
    sys.path[:0] = ['E:/psu-work/weapon-pics', 'E:/psu-work/unusedweapons']; import draw as W; from PIL import Image, ImageDraw, ImageFont
    os.makedirs(folder, exist_ok=True); F = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13); w, h, N, R = 200, 120, 9, 12; L = sorted(good); lost = []
    for k in range(0, len(L), N * R):
        part = L[k:k + N * R]; im = Image.new('RGB', (N * w, -(-len(part) // N) * h), (18, 24, 44)); D = ImageDraw.Draw(im)
        for i, s in enumerate(part):
            x, y = i % N * w, i // N * h; D.rectangle((x + 1, y + 1, x + w - 2, y + h - 2), fill=(34, 44, 78))
            try: p = W.picture(W.archive(good[s][0])[0], 0, w - 16, h - 32, ty=good[s][1]['type']).convert('RGBA'); im.paste(p, (x + 8, y + 4), p)
            except Exception as e: lost.append((s, repr(e)[:80]))
            D.text((x + w / 2, y + h - 13), '%d %s' % (s, want[s]), font=F, fill=(235, 240, 255), anchor='mm')
        im.save(os.path.join(folder, 'converted%d.png' % (k // (N * R))))
    print('drawn in', folder, '; not drawn:', lost or 'none')


if __name__ == '__main__':
    a = sys.argv[1:]; which = lambda x: int(x) if x.isdigit() else x
    if a[:1] == ['convert'] and len(a) == 3:
        b, told = convert(which(a[1])); open(a[2], 'wb').write(b); print(json.dumps(told, indent=1))
    elif a[:1] == ['add'] and len(a) == 4: add(os.path.abspath(a[1]).replace('\\', '/'), a[2].lower(), which(a[3]))
    elif a[:1] == ['check']: sys.exit(bool(check(a[1] if len(a) > 1 else None)))
    else: raise SystemExit(__doc__)
