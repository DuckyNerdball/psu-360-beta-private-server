"""The land bike's top speed (added 2026-12-28, the user after riding it: "it works just as well but increase its speed please"). Sega's sheet vehicle_bike_param.ynr in DATA/Object/ss_vehicle_bike.nbl has it at +44: 40 (km/h), as the
airboard's and the water bike's, whose files stay as they are. Everything else in the sheet stays Sega's. The driver's own game reads it, so a friend rides at the speed of their own file.
usage: python -X utf8 tools/bike_speed.py check | go [km/h, 60 by default] | undo   --data <the game's DATA folder>      undo puts Sega's file back, kept in DATA/Vehicle backup"""
import os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import nbl, pspi_enemies as P      # noqa: E401, E402
NAME, SHEET, AT, SEGA = 'ss_vehicle_bike.nbl', 'vehicle_bike_param.ynr', 0x44, 40.0


def sheet(d):
    """the sheet's bytes as the game unpacks them"""
    a = nbl.part(d[d.find(b'NML'):]); f = next(x for x in a['files'] if x['name'] == SHEET); return bytes(a['body'][f['pos']:f['pos'] + f['size']])


def changed(d, speed):
    _, _, s, places, _ = next(f for f in P.unpack(d)[0] if f[1] == SHEET); s = bytearray(s); struct.pack_into('>f', s, AT, speed); new = bytes(P.replace_in(d, {SHEET: (bytes(s), places)})); a, b = (nbl.part(x[x.find(b'NML'):]) for x in (d, new))
    files = lambda x: {f['name']: bytes(x['body'][f['pos']:f['pos'] + f['size']]) for f in x['files']}; was, now = files(a), files(b)
    if list(was) != list(now) or [n for n in was if was[n] != now[n]] != [SHEET] or sorted(a['ptrs']) != sorted(b['ptrs']): raise SystemExit('more than the sheet would change: not touched')
    return new


def main():
    a = sys.argv[1:]; i = a.index('--data'); data = a[i + 1]; del a[i:i + 2]; p, b = os.path.join(data, 'Object', NAME), os.path.join(data, 'Vehicle backup', NAME)
    d = open(p, 'rb').read(); now = struct.unpack_from('>f', sheet(d), AT)[0]
    if a[0] == 'go':
        speed = float(a[1]) if len(a) > 1 else 60.0; assert 20 <= speed <= 80, 'between 20 and 80'
        if not os.path.exists(b):
            assert now == SEGA, 'not Sega\'s file, and no copy of it kept'
            os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(p, b); assert open(b, 'rb').read() == d
        new = changed(open(b, 'rb').read(), speed); open(p + '.new', 'wb').write(new); os.replace(p + '.new', p)
    elif a[0] == 'undo' and os.path.exists(b): shutil.copy2(b, p)
    s = sheet(open(p, 'rb').read()); was = sheet(open(b, 'rb').read()) if os.path.exists(b) else s
    print('the land bike: top speed %g (Sega: %g), other bytes %s' % (struct.unpack_from('>f', s, AT)[0], SEGA, 'as Sega\'s' if s[:AT] + s[AT + 4:] == was[:AT] + was[AT + 4:] else 'DIFFERENT'))


if __name__ == '__main__': main()
