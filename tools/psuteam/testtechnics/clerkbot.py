"""Another nanoblast at the Type Counter (added 2026-12-27; talk_menus nano:, TalkScript.cs, NanoPicked). run.sh with BOT=clerkbot. usage: clerkbot.py <account> <host> <rows file> on | off
A Beast takes the lift to Guardians Colony 5, and the type clerk's own script, out of the zone file the server sent, is run word by word as the game does (tools/casinobot.py): its windows, the pick, the question to the server (0D04), what the clerk says; the new sheet
(010D) carries the badge, the save the type, another login still has it. A Human is told that only Beasts can. off (PSU_SHEETS with nanoblast_count 0): told so."""
import os, sys
ON = sys.argv[-1] == 'on'; TOP_ = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/') + '/../../..'; C_ = TOP_ + '/tools/casinobot.py'; t_ = open(C_, encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(C_)).replace('feedfacecafe0c51', 'feedfacecafe0c77')
t_ = t_.replace("            elif k == 111:\n", "            elif k == 102:\n                talk, tall, wide, words_, counts = st.pop(), st.pop(), st.pop(), TEXTS[st.pop()], [st.pop() for _ in range(3)]; assert talk == int(name[-3:]) and counts == [0, 0, 0], (talk, counts); shown.append(words_)\n            elif k == 111:\n", 1)
exec(compile(t_[:t_.index("g = login()\ng.close()")], 'casinobot', 'exec')); import base64, json; BADGE = [0, 2, 1, 3, 4]; good = []
def ok(what, right, more=''): good.append(bool(right)); print(('ok   ' if right else 'BAD  ') + what, '' if right else more)
g = login(); g.close(); bag_ids(None); path = os.path.join(ACCOUNTS, XUID + '.json'); time.sleep(1)
def save(race=None):
    """The character in the save; race: written there between two logins"""
    a = json.loads(open(path, encoding='utf-8').read()); c = a['Characters'][0]
    if race is not None:
        b = bytearray(base64.b64decode(c['Block'])); b[0x40] = race; c['Block'] = base64.b64encode(bytes(b)).decode(); a['SaveNumber'] += 100; time.sleep(3); open(path, 'w', encoding='utf-8').write(json.dumps(a).replace('"/Date(', '"\\/Date(').replace(')/"', ')\\/"')); time.sleep(.5)
    return c
HEARD = []; note0 = note
def note(p): HEARD.append(bytes(p)); note0(p)
def clerk(race):
    """logged in as this race and up to the clerk: (connection, their script's name)"""
    global SCRIPT, TEXTS
    save(race); g = login(create=False); q = packet(2, 0x1F, 52); q[0x2C:0x34] = struct.pack('<II', 69, 0); g.sendall(q); until(g, '021B'); zone = load(g); F = files(ZONE); SCRIPT = script(F['script.bin']); b = F['text.bin']; n = (struct.unpack_from('<I', b, 12)[0] - 12) // 4; TEXTS = [b[o:].decode('utf-16-le', 'ignore').split('\0')[0] for o in struct.unpack_from('<%dI' % n, b, 12)]
    return g, next(n for n in SCRIPT if n.startswith('EVENT.coli_unit') and any('partyworknum_set' in l for l in SCRIPT[n][1].values()))
sheets = lambda: [p for p in HEARD if cmd(p) == '010D']
g, talk = clerk(3); s = run(g, talk, ['Nanoblast (Beasts only)', 'Back', 'Leave'], True); ok('the clerk\'s windows, there and back: %s' % s, len(s) == 4 and 'Which beast' in s[2], s)
if ON:
    for type_, label in ((3, 'Type 3: strongest defence'), (2, 'Type 2: strongest attack')):
        del HEARD[:]; s = run(g, talk, ['Nanoblast (Beasts only)', label], True); time.sleep(.4); note_waiting(g); p = sheets(); ok('type %d: "%s"' % (type_, s[-1].replace('\n', ' ')), 'There you are' in s[-1], s); ok('   the new sheet has badge %d for a Beast' % BADGE[type_], p and p[-1][104 + 0x40] == 3 and p[-1][104 + 0x64] == BADGE[type_], [(x[104 + 0x40], x[104 + 0x64]) for x in p])
    s = run(g, talk, ['Nanoblast (Beasts only)', 'Type 2: strongest attack'], True); ok('the same again: "%s"' % s[-1].replace('\n', ' '), 'already' in s[-1], s); s = run(g, talk, ['Nanoblast (Beasts only)', None, 'Leave'], True); ok('B goes one window back', len(s) == 4, s)
    ok('a number the clerk doesn\'t offer is refused', ask(g, 2, 0xE0, 7) == -1 and ask(g, 2, 0xE0, 0) == -1); g.close(); time.sleep(2); ok('the save has type 2', save()['NanoType'] == 2, save().get('NanoType')); del HEARD[:]; g, talk = clerk(None)
    s = run(g, talk, ['Nanoblast (Beasts only)', 'Type 2: strongest attack'], True); ok('and the next login still does', 'already' in s[-1], s); g.close(); time.sleep(1); g, talk = clerk(0); s = run(g, talk, ['Nanoblast (Beasts only)', 'Type 1: balanced, short'], True); ok('a Human: "%s"' % s[-1].replace('\n', ' '), 'only Beasts' in s[-1], s); g.close(); time.sleep(1); ok('   and nothing changed', save()['NanoType'] == 2)
else: s = run(g, talk, ['Nanoblast (Beasts only)', 'Type 3: strongest defence'], True); ok('switched off: "%s"' % s[-1].replace('\n', ' '), 'switched' in s[-1], s); g.close(); time.sleep(1); ok('   nothing changed', save().get('NanoType', 0) == 0)
print('PASS' if all(good) else 'FAIL', sum(good), 'of', len(good))
