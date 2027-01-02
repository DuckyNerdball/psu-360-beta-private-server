"""The MAG's partner card in the game's own program (added 2026-12-30), run in tools/ppc_emu.py with the bytes our server sends (1602, Lobby.HeldList). usage: python -X utf8 tools/magcard_test.py <PSUPrivateServer.exe>
At the end of a feeding the game looks whether it has the card (8236CDB0) and else hands it over with a message (8236CF50 -> 82312C40: 1603 twice, 1605). With our list it doesn't; without, or with an empty one, it does, as it did every time.
The party menu's Partner Card page (82327C90) lists our 1501 rows and then the game's own list: with our row she stands there once; with a group from 0 to 4 she would stand there twice."""
import os, re, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); SRC = open(os.path.join(HERE, 'suv_test.py'), encoding='utf-8').read(); exec(compile(SRC[SRC.index('import json, os'):SRC.index('# is the call ready?')], 'suv_test', 'exec'))
PS = r'''$a = [Reflection.Assembly]::LoadFile('%s'); $m = $a.GetType('PsuServer.Servers.Lobby').GetMethod('HeldList', [Reflection.BindingFlags]'Static,NonPublic,Public'); foreach ($x in $true, $false) { [BitConverter]::ToString($m.Invoke($null, @($x, 'AAAA'))).Replace('-', '') }''' % os.path.abspath(sys.argv[1]).replace('/', '\\')
said = subprocess.run(['powershell', '-NoProfile', '-Command', PS], capture_output=True, text=True); held, none = [bytes.fromhex(x) for x in said.stdout.split()] if len(said.stdout.split()) == 2 else sys.exit(said.stdout + said.stderr)
COUNT, FLAGS, NUMBERS, RECORDS, OWN, PEOPLE = 0x828FA640, 0x828FA648, 0x828FA6F8, 0x828FA7A8, 0x828FA7A4, 0x828FFCB4; ROOM, TABLE, THEM = 0x50B00000, 0x50B10000, 0x50B20000
def game():
    """a session just begun: the lists empty, the table of partners there, the player's own block"""
    fresh(); E.wr(COUNT, bytes(0x160)); E.wr(RECORDS, bytes(0x4E9C)); E.w(OWN, THEM); E.w(PEOPLE, TABLE); E.w(TABLE + 0x2A * 4, THEM + 0x1000); E.wr(THEM + 0x1000, 'Partner machine'.encode('utf-16-be').ljust(0x48, b'\0'))
    give(0x821BD450, 1); give(0x821BD498, 0); give(0x825EAB98, 0)      # online
def message(tail): p = bytearray(48) + tail; struct.pack_into('<I', p, 0, len(p)); p[4:7] = b'\x16\x02\x03'; return bytes(p)
def takes(tail): E.wr(PACK, message(tail)); E.call(0x8220DE08, PACK); E.call(0x82312AB0, PACK)      # 1602: turned round, then read, as the table at 8201A0C4 says
has = lambda: E.call(0x823123C0, 0x2A) & 0xFF
def fed(form):
    """the end of a feeding: does the game say its message? (what it returns, the message)"""
    E.w(0x82904D70, ROOM); E.w(0x82904D74, ROOM); E.w(0x82906790, ROOM); E.wr(ROOM, bytes(0x800)); give(0x8222DC10, ROOM + 0x1000); give(0x82362CB0, form); give(0x823617E8, 0x50B30000); give(0x821BD018, 0); note(0x8236C100, 0, (3,)); give(0x82361D18, 0); give(0x821BDC58, 0); give(0x821BDCC0, 0); give(0x8226A148, 0)
    E.wr(SAID, bytes(16)); return E.call(0x8236CDB0) & 0xFF, u(SAID) != 0
def page(cards):
    """how many rows the Partner Card page makes: cards is how many 1501 brought, then the game's own list"""
    row = 0x50B40000; E.wr(row, bytes(0x400)); E.w(row + 0x100, row + 0x200)      # a card, and the window with its method table
    E.w(row + 0x200 + 0xE4, 0x823E5C68); E.wr(0x823E5C68, asm(0x3C6050B4, 0x60630300, 0x4E800020)); give(0x8226BBB0, row + 0x100)
    for f in (0x82290580, 0x82160100, 0x8228E4E0, 0x8228E488): give(f, 0)
    give(0x82328648, row); give(0x823A0998, 0); give(0x82328718, 0); give(0x82328FB0, 0); give(0x82207D68, 0); E.w(0x829000C8, 0)
    E.wr(0x82328680, asm(0x2C040000 | cards, 0x38600000, 0x4C800020, 0x3C6050B4, 0x4E800020))      # card number r4, if there are so many
    E.call(0x82327C90, 0, 0, 0, 0, 1); return u(0x828FFCF4)
game(); ok('nothing sent, as until now: a MAG of form 36 has the message after every feeding', [fed(36) for _ in range(3)] == [(1, True)] * 3, fed(36))
takes(none); ok('an empty list (the card came just now): the message comes', has() == 0 and fed(36) == (1, True) and u(COUNT) == 0)
# the game hands the card over: what goes out, turned round as it leaves (8220DF08)
give(0x822D9790, 0x77)
asks = []
for bit in (0, 1):
    out = 0x50B50000; E.wr(0x8220C148, asm(0x3C800000 | out >> 16, 0x60840000 | out & 0xFFFF, *sum(([0x81630000 | 4 * i, 0x91640000 | 4 * i] for i in range(13)), []), 0x4E800020)); E.wr(out, bytes(0x40))
    E.call(0x82312928, 0x2A, bit, 0); E.call(0x8220DF08, out); asks.append(E.rd(out, 0x34))
ok('the card handed over: 1603 for number 2Ah, bits 0 and 1, as PartnerGot reads them', [(a[4], a[5], struct.unpack_from('<I', a)[0], struct.unpack_from('<H', a, 0x30)[0], a[0x32], a[0x33]) for a in asks] == [(0x16, 3, 0x34, 0x2A, bit, 0) for bit in (0, 1)], [a.hex() for a in asks])
game(); takes(held); ok('our list with the card: one row, 2Ah, held; the name the server has', (u(COUNT), u(NUMBERS), u(FLAGS), has()) == (1, 0x2A, 3, 1) and E.rd(THEM + 0x30, 10).decode('utf-16-be') == 'AAAA\0', (u(COUNT), u(NUMBERS), u(FLAGS), E.rd(THEM + 0x30, 10)))
ok('   and no message any more, whatever she eats and whatever form she takes', all(fed(f) == (0, False) for f in (8, 12, 16, 36, 36, 36, 40)), [fed(f) for f in (8, 36)])
rows = [page(1)]; ok('the party menu\'s Partner Card page: her card from our list and no second one: %d row' % rows[0], rows == [1])
twice = bytearray(held); twice[2] = 0; takes(bytes(twice)); ok('   a row of group 0 would have shown her twice (%d rows): the check sees it' % page(1), page(1) == 2)
takes(held); two = page(3); takes(none); ok('   three cards of 1501 stay three, with the row and without', two == page(3) == 3, two)
print('FAIL' if bad else 'PASS'); sys.exit(bool(bad))
