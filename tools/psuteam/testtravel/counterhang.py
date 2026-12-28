"""The worst case at Clad 6's counter (added 2026-12-27): a game that hangs while the planets load. On a practice server: opens the counter (told 8), takes xa_planet_clad6.nbl out of the host's DATA while the server runs (told 0 at once,
and no longer offered to joiners), puts it back, opens again and goes silent, then the connection is cut without a word, as when a hung game is closed. The saved character before and after must be the same, and the player can come back.
usage: python -X utf8 counterhang.py <account json> <host> <DATA folder of the practice server> <its accounts folder>; ports as tools/controlroombot.py"""
import glob, os, shutil, sys, time, urllib.request
DATA, ACCS = sys.argv[3], sys.argv[4]; del sys.argv[3:]
BOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'controlroombot.py'); src = open(BOT, encoding='utf-8').read().replace('os.path.abspath(__file__)', 'BOT_AT')
BOT_AT = os.path.abspath(BOT); exec(compile(src[:src.index("back = struct.pack('<3f', *DOOR['back'])")], 'controlroombot', 'exec'))
FILE = os.path.join(DATA, 'xa_planet_clad6.nbl'); os.environ.pop('PSU_BACKGROUND', None)


def told():
    q = packet(8, 0x11, 60); q[0x2C] = 1; q[0x2E:0x38] = struct.pack('<HHHI', PLACE['zone'], PLACE['map'], DOOR['entry'], DOOR['counter'])
    g.sendall(q); until(g, '0236'); g.sendall(packet(0x17, 0x10, 48)); return until(g, '1711')['1711'][0x2C]


def leave(): g.sendall(packet(8, 0x12, 44)); return until(g, '0236')
def offered():
    d = json.load(urllib.request.urlopen('http://%s:%s/psu/content' % (HOST, os.environ['PSU_API_PORT']))); f = next(x for x in d['files'] if x['id'] == 'infinity-counter'); return bool(f['sha256'])
def saved():
    out = {}
    for p in glob.glob(ACCS + '/**/*.json', recursive=True):
        j = json.load(open(p, encoding='utf-8-sig'))
        for i, c in enumerate(j.get('Characters') or []): out[os.path.basename(p), i] = c
    return out


press_pad(next(r for r in PADS if r['id'] == 'clad-6-pad-control-room')); step(DOOR['pos'][0] - 10, 0.1, DOOR['pos'][2] - 15)
check('with the file: the counter is told 8, joiners are offered the file', told() == 8 and offered()); leave()
shutil.move(FILE, FILE + '.out'); check('taken out while the server runs: told 0 (the flat pictures), no longer offered', told() == 0 and not offered()); ask_list(); leave()
shutil.move(FILE + '.out', FILE); check('put back: 8 again', told() == 8 and offered()); leave(); time.sleep(3)
before = saved(); check('the character is saved', len(before) == 1, list(before))
check('it opens, and the game hangs there', told() == 8); time.sleep(12)
g.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('hh', 1, 0)); g.close(); time.sleep(4)      # closed hard, nothing said
after = saved(); k = next(iter(before)); a, b = before[k], after.get(k, {}); differ = sorted(x for x in set(a) | set(b) if a.get(x) != b.get(x)); print('    what the save says differently afterwards:', {x: (str(a.get(x))[:60], str(b.get(x))[:60]) for x in differ})
check('nothing of the character is lost', set(after) == set(before) and not [x for x in differ if x not in ('LastPlayed', 'PlaySeconds', 'PlayTime', 'LastPlace')], differ)
s = socket.create_connection((HOST, int(os.environ['PSU_LOGIN_PORT'])), 5); recv_packet(s); q = packet(2, 0x19, 100); q[0x2C:0x2C + 17] = ('X' + 'feedfacecafe0360').encode(); s.sendall(q); gid2, key2 = struct.unpack('<II', recv_packet(s)[0x2C:0x34]); s.close()
g = socket.create_connection((HOST, int(os.environ['PSU_GAME_PORT'])), 5); g.settimeout(15); recv_packet(g); q = packet(2, 0x0D, 60); q[0x2C:0x34] = struct.pack('<II', gid2, key2); g.sendall(q); recv_packet(g); gid = gid2
q = packet(2, 0x0B, 52); q[49] = 1; g.sendall(q); p = until(g, '021B')      # the character already there is picked, none is made
seen = b''.join(p.values()); check('the player comes back with the same character', 'CONTROLBOT'.encode('utf-16-le') in seen); lobby = enter(); print('    and stands in zone %d map %d' % where(lobby)); check('and is in the world again, free to move', '0236' in lobby); step(0, 0, 0)
print('PASS' if not bad else 'FAIL', bad); sys.exit(bool(bad))
