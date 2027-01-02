"""Your Room's added goods after their file names moved out of the room for code (added 2026-12-29; rows room-goods-names, room-goods2-tables): the four tables in the finished image must name, entry for entry, what
they named before. usage: python -X utf8 tools/room_names_test.py [revision to compare with, r432 before the move: 6f103493]. Without git or the program only the shape is checked. There is no switch for the added goods (there never
was): the loads at 82367794 and so on always point to 82707000, and preflight runs this, so that the first tables' old place, which holds code now, can't be where the game looks."""
import hashlib, json, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PE = os.path.join(os.path.expanduser('~'), 'psu-work', 'xex', 'psu_demo.pe'); FIRST = '6f103493'
TABLES = (('ynj', 0x82707000, 172, 0x82367794), ('ynt', 0x827072B0, 172, 0x82367968), ('ynm', 0x82707560, 84, 0x823676EC), ('ynm', 0x82707560, 84, 0x823677BC), ('ynm', 0x82707560, 84, 0x82367AA4), ('ynv', 0x827076B0, 57, 0x823677AC))
WHERE = {0x82367794: 0x8236778C, 0x823677AC: 0x823677A4, 0x823677BC: 0x823677B0, 0x82367968: 0x82367960, 0x823676EC: 0x823676E4, 0x82367AA4: 0x82367A94}
SUM = 'ec1897c4191821b0a381350b361c96b9'


def image(rows):
    m = bytearray(open(PE, 'rb').read()) if os.path.exists(PE) else bytearray(0x990200)
    for r in rows:
        if not r['id'].startswith('room-goods'): continue
        b = bytes.fromhex(r['value']) if r['type'] == 'bytes' else (int(str(r['value']), 0) & 0xFFFFFFFF).to_bytes(4, 'big'); a = int(r['address'], 16) - 0x82000000; m[a:a + len(b)] = b
    return m


def names(m):
    u = lambda a: struct.unpack_from('>I', m, a - 0x82000000)[0]; out = []
    for kind, at, n, lo in TABLES:
        low = u(lo) & 0xFFFF; got = ((u(WHERE[lo]) & 0xFFFF) << 16) + low - ((low & 0x8000) << 1)
        if got != at: raise SystemExit('room_names_test: %08X reads the %s names at %08X, not %08X' % (lo, kind, got, at))
        for i in range(n): p = u(at + 4 * i); out.append(bytes(m[p - 0x82000000:m.index(b'\0', p - 0x82000000)]).decode('latin1') if p else None)
    return out


def main():
    rows = json.load(open(os.path.join(HERE, '..', 'sheets', 'game_patch.json'), encoding='utf-8'))['rows']; now = names(image(rows)); bad = []
    T = next(r for r in rows if r['id'] == 'room-goods2-tables'); W = struct.unpack('>485I', bytes.fromhex(T['value'])); N = next(r for r in rows if r['id'] == 'room-goods-names'); lo = int(N['address'], 16); ours = [w for w in W if w >= 0x82700000 and not 0x82700000 <= w < 0x82710000]
    if len(ours) != 109 or not all(lo <= w < lo + N['max_len'] for w in ours): bad.append('%d names in the new place, not 109' % len(ours))
    if any(0x8270DE00 <= w < 0x8270EDA0 for w in W): bad.append('a table still points at the old place')
    if os.path.exists(PE):
        if any(n is not None and not n.endswith(('.ynj', '.ynt', '.ynm', '.ynv')) for n in now): bad.append('something that is no file name')
        if hashlib.md5('\n'.join(map(str, now)).encode()).hexdigest() != SUM: bad.append('other names than before the move')
    if len(sys.argv) > 1:
        old = names(image(json.loads(subprocess.run(['git', '-C', HERE, 'show', sys.argv[1] + ':sheets/game_patch.json'], capture_output=True).stdout)['rows'])); print('against %s: %d entries, %d differ, longest name %d and %d' % (sys.argv[1], len(now), sum(a != b for a, b in zip(old, now)), max(map(lambda s: len(s or ''), old)), max(map(lambda s: len(s or ''), now)))); bad += ['differs'] * (old != now)
        print('md5', hashlib.md5('\n'.join(map(str, old)).encode()).hexdigest())
    print('\n'.join('WRONG ' + b for b in bad) or 'room_names_test ok'); sys.exit(bool(bad))


if __name__ == '__main__': main()
