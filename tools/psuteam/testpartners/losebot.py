"""A story card is never lost (added 2026-12-27). losecard.sh starts it. usage: losebot.py <account> <rows> <mission> <rank> slow | back | again | told | hold <port> <flag file>
hold: between the server and MongoDB, whose answers it keeps back while the flag file is there. slow: the story ends in such a moment and the server is stopped a second later. back: the next login: the card is in
the list, and the player is told of it. again: the story played once more: one card, no word of it. told: one more login: no word of it."""
import os, socket, sys, threading, time
if sys.argv[1] == 'hold':
    S = socket.socket(); S.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); S.bind(('127.0.0.1', int(sys.argv[2]))); S.listen(50)
    def pump(a, b, answers):
        try:
            while True:
                d = a.recv(65536)
                if not d: break
                while answers and os.path.exists(sys.argv[3]): time.sleep(.05)
                b.sendall(d)
        except OSError: pass
        for x in (a, b):
            try: x.close()
            except OSError: pass
    while True: c, _ = S.accept(); m = socket.create_connection(('127.0.0.1', 49709)); [threading.Thread(target=pump, args=q, daemon=True).start() for q in ((c, m, False), (m, c, True))]
MODE = sys.argv[-1]; HERE_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/'); s_ = open(HERE_ + '/weaponbot.py', encoding='utf-8').read(); __file__ = HERE_ + '/weaponbot.py'; exec(compile(s_[:s_.index("if HOW=='earn':")], 'weaponbot', 'exec')); FLAG = os.environ.get('PSU_TEST_HOLD', '')
def finish(): del seen[:]; q = packet(8, 7, 60); q[0x2C:0x36] = struct.pack('<IHHH', 200000, 2, 5, 2); g.sendall(q)
def one(): return [v for v in cards().values()].count('Laia Martinez')
told = lambda: sum('Laia' in t and 'received' in t for t in says())
if MODE == 'slow':
    check('no card before: %s' % cards(), CARD not in cards()); enter(1, None)
    if FLAG: open(FLAG, 'w').close()
    finish(); time.sleep(1); print('the server is stopped one second after the story ended')
elif MODE == 'back': quiet(2); check('at the next login the card is there: %s' % cards(), one() == 1); check('and the player is told of it, once (%d)' % told(), told() == 1)
elif MODE == 'again': n = told(); enter(1, None); finish(); quiet(3); check('the story once more: still one card: %s' % cards(), one() == 1); check('no word of a new one (%d)' % told(), told() == 0)
elif MODE == 'told': quiet(2); check('one more login: the card is there, no word of it (%d)' % told(), one() == 1 and told() == 0)
print('PASS cards' if not bad else 'FAIL cards', MODE)
