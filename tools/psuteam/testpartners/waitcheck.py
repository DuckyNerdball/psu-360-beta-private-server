"""Every place where a story's script waits, frame by frame, for something a fallen partner decides, played by the game's own words (added 2026-12-27; reads server/Data/StoryScripts.gz). A partner lies when the wait begins; they get up after
N frames (60 a second): at once (1), Sega's 20 seconds (1,200), the server's net (1,560), never. Ends = the frames the routine took. Never: it must not end, or it wouldn't wait for them at all. usage: waitcheck.py"""
import base64, gzip, json, os, struct, sys
D = json.loads(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'server', 'Data', 'StoryScripts.gz')).read())
TWO = {0x02, 0x03, 0x4C, 0x60, 0x61, 0x3C, 0x3D, 0x2C, 0x2D, 0x2E}; s32 = lambda x: x - (1 << 32) if x >> 31 else x
def words(r): b = base64.b64decode(r['w']); return struct.unpack('>%dI' % (len(b) // 4), b), {a: n for a, n in r['l']}
class Never(Exception): pass
class Play:
    """One thread. up: from which frame on the partner in seat 4 stands; a fallen one can't be put in an event's pose"""
    def __init__(s, R, up): s.R, s.up, s.frame, s.st, s.v = R, up, 0, [], {}
    def lies(s): return s.frame < s.up
    def wait(s, n=1):
        s.frame += n
        if s.frame > 20000: raise Never
    def named(s, n):
        st = s.st
        if n == 'player.is_dead': st.append(int(st.pop() == 4 and s.lies()))
        elif n == 'apc.is_apc2': st.append(int(st.pop() == 4))
        elif n == 'plymotion.can_i_set_event_pack': st.append(int(not (st.pop() == 4 and s.lies())))
        elif n == 'party.chk_exist': st.append(int(st.pop() in (0, 4)))
        elif n in ('player.sp_cancel',): st.pop(); st.append(1)
        elif n in ('system.frame_get', 'player.get_my_pmid', 'plymotion.is_ready', 'npc.is_load_comp'): st.append(1)
        elif n == 'wait.frame_sync': s.wait(max(1, st.pop()))
        elif n in s.R and n not in OUTSIDE: s.run(n)
        # everything else does something and gives nothing back: what it was given may lie on, below what is asked next
    def run(s, name, deep=0):
        w, l = s.R[name]; i = 0; st = s.st
        while 1:
            o = w[i]; a = w[i + 1] if o in TWO else None; n = l.get(i + 1); j = i + (2 + w[i + 1] if o == 0x46 else 2 if o in TWO else 1)
            if o == 0: return
            if o == 2: st.append(s32(a))
            elif o == 3: st.append(0)
            elif o == 0x46: st.append(0)
            elif o == 0x3C: st.append(s.v.get(n, 0))
            elif o == 0x3D: s.v[n] = st.pop()
            elif o in (0x4C, 0x60): s.named(n)
            elif o == 0x61: pass
            elif o == 0x2C: j = i + 2 + s32(a)
            elif o == 0x2D: j = i + 2 + s32(a) if not st.pop() else j
            elif o == 0x2E: j = i + 2 + s32(a) if st.pop() else j
            elif o == 0x55: s.wait()
            elif o == 0x1A: st.append(st[-1])
            elif o == 0x1B: st.pop()
            elif o == 0x1D: st[-1:] = [st[-2], st[-1]]
            elif o == 0x0E: st.append(st.pop() + 1)
            elif o == 0x0F: st.append(st.pop() - 1)
            else:
                b, c = st.pop(), st.pop(); st.append({4: c + b, 5: c - b, 6: c * b, 0x12: int(c == b), 0x13: int(c != b), 0x14: int(c >= b), 0x15: int(c > b), 0x16: int(c <= b), 0x17: int(c < b)}[o])
            i = j
OUTSIDE = {'plymotion.item_take_off', 'player.set_vehicle_breakpos'}; bad = 0
def scenes(name):
    """The scenes whose routines hold this one, and its wordings"""
    out = {}
    for s in D['scenes']:
        for k in s['routines']:
            if D['routines'][k]['n'] == name: out.setdefault(k, []).append(s)
    return out
for name in ('cw_Wait_Apc_Resurrection', 'cw_Party_Disarmament_And_Chk', 'cwMember_SP_Cancel'):
    for k, S in scenes(name).items():
        R = {D['routines'][x]['n']: words(D['routines'][x]) for x in S[0]['routines']}; took = []
        for up in (0, 1, 1200, 1560, 10 ** 9):
            p = Play(R, up)
            try: p.run(name); took.append(p.frame)
            except Never: took.append('never')
        good = all(x != 'never' for x in took[:4]) and all(x < u + 200 for x, u in zip(took[1:4], (1, 1200, 1560))); bad += not good
        print('%s %s in %d scenes: up at 0, 1, 1200, 1560, never -> done after %s' % ('ok  ' if good else 'BAD ', name, len(S), took))
print('PASS' if not bad else 'FAIL')
