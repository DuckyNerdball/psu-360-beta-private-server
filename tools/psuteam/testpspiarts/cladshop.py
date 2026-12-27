"""Only Clad 6's photon art counter: what it lists (added 2026-12-26). For a server with a database, where the lists are the host's own: DB=PSUCopyArts run.sh <exe> <port> cladshop"""
import os, sys
sys.argv += [os.environ['PSU_TEST_MISSIONS'], 'on']; HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../testailments/ailbot.py'; s_ = open(HERE_, encoding='utf-8').read()
s_ = s_.replace('os.path.abspath(__file__)', repr(HERE_), 1); exec(compile(s_[:s_.index('def make(n):')], 'ailbot', 'exec'))
b_ = open(HERE + '/braverbot.py', encoding='utf-8').read(); i_ = b_.index('def cube('); run(b_[i_:b_.index('\n\n\n', i_)], 'braverbot')
SHEET = json.load(open(HERE + '/../sheets/pspi_arts.json', encoding='utf-8')); ON = [r for n in ('pspi_arts', 'pspi_technics', 'pspi_bullets') for r in json.load(open(HERE + '/../sheets/%s.json' % n, encoding='utf-8'))['rows'] if r['on']]; SHOP = SHEET['counter']
P = Player(1); login(P, True); P.say('/colony'); P.until('021B'); P.arrive(); cube(P, 'Clad 6'); P.drain(.3); t = packet(0x1A, 1, 0x40); t[0x30:0x34] = struct.pack('<I', SHOP['shop']); P.send(t); P.until('1A02')
q = packet(1, 0x0A, 0x3C); q[0x34] = 1; q[0x38:0x3C] = struct.pack('<I', SHOP['shop']); P.send(q); p = P.until('010A')[0]; L = [p[0x3C + k * 0x4C + 0x30:0x3C + k * 0x4C + 0x34].hex() for k in range(p[0x36])]
ok("Clad 6's counter lists exactly the %d disks" % len(ON), sorted(r.get('disk', r['code']) for r in ON) == sorted(L), L)      # in a list made by an older server the disks that were there keep their places
