"""Every room good there is, placed in Your Room by fake players (added 2026-12-30): the beta's 67 (sheets/item_catalog.json) and AOTI's 79 (the importer's list), 32 slots a player. Each is placed (130B) and must be answered with its own
objpack entry (130C); then the room is left and entered again (1327 +0x84), the server is stopped and started and the room entered once more; every name is kept with its good; then everything is taken back and is in the bag
again, nothing twice and nothing lost. Entries past the game's last model (0xA5) are refused by the check, for the game would show the Unknown box. The server's side only: the file names behind an entry are the game patch's
(tools/room_names_test.py). It starts and stops a server of its own, as roomshopbot.py, whose players it uses.
usage: python -X utf8 tools/roomgoodsbot.py <PSUPrivateServer.exe> <account json holding a character> <first of 4 free ports> <work folder> [--mongo <database that starts with PSUCopy>]"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(HERE, 'roomshopbot.py'), encoding='utf-8').read().split('\ndef play():')[0], 'roomshopbot.py', 'exec'))
IMPORTED = os.environ.get('ITEMS', 'E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json')      # AOTI's goods and their names are in no sheet: the importer's list in the game folder has them (only read), and without it the server's inventory check takes the 15 away that nobody sells or drops
def named(rows): return {int(r['item'], 16): r['name'] for r in rows if r['item'].lower().startswith('0b01') and r.get('name')}
GOODS = named(json.load(open(os.path.join(HERE, '..', 'sheets', 'item_catalog.json'), encoding='utf-8'))['rows'])
if os.path.exists(IMPORTED): GOODS.update(named(json.load(open(IMPORTED, encoding='utf-8-sig'))))
GOODS = sorted(GOODS.items())
SLOTS, LAST = 32, 0xA5
NAMES = {'feedfacecafe0c%02d' % i: 'GOODS%d' % i for i in range((len(GOODS) + SLOTS - 1) // SLOTS)}
MINE = {x: GOODS[i * SLOTS:(i + 1) * SLOTS] for i, x in enumerate(NAMES)}


def seed_goods():
    drop(); shutil.rmtree(WORK, ignore_errors=True); os.makedirs(WORK + '/accounts'); os.makedirs(WORK + '/game/dev'); shutil.copy(IMPORTED, WORK + '/game/dev/Imported Items.json') if os.path.exists(IMPORTED) else None; base = json.load(open(SRC, encoding='utf-8'))
    for x, name in NAMES.items():
        a = copy.deepcopy(base); a['Xuid'] = x; a['Characters'] = a['Characters'][:1]; c = a['Characters'][0]; b = bytearray(base64.b64decode(c['Block'])); b[:0x40] = name.encode('utf-16-le').ljust(0x40, b'\0')
        c.update(Name=name, Block=base64.b64encode(bytes(b)).decode(), Meseta=1000, RoomId=room_id(x), Slot=0, Items=[{'Id': 0x1100 + i, 'Code': code, 'Count': 1, 'Type': code >> 24, 'Name': n, 'Technics': []} for i, (code, n) in enumerate(MINE[x])]); store(x, a)


def good(p, slot, item=None):
    """C2S 130B: a good of the bag into a slot, or (no item) the slot's back. The slot and what it holds now, as the 130C has them."""
    at = len(p.got); q = packet(0x13, 0x0B, 56); q[0x30:0x38] = struct.pack('<HHI', slot, 0xFFFF if item is None else 0, 0xFFFFFFFF if item is None else item); p.g.sendall(q); return struct.unpack_from('<HH', p.wait('130C', at)[0], 0x30)


def kept(x):
    """What is saved: the room's slots ('<code> <name>') and the bag's room goods, (code, name)."""
    if DB: c = next(d for d in mongo({'find': 'PSU', 'filter': {}, 'batchSize': 1000, '$db': DB})['cursor']['firstBatch'] if d['_id'] == x)['characters'][0]; slots, bag = c.get('roomGoods') or [], [(int(i['code']), i['name']) for i in c['items']]
    else: c = load(x)['Characters'][0]; slots, bag = c.get('RoomGoods') or [], [(i['Code'], i['Name']) for i in c['Items']]
    return [s for s in slots if s], sorted(b for b in bag if b[0] >> 16 == 0x0B01)


def in_room(p, x): return p.room[0x84:0x84 + SLOTS] == bytes(code >> 8 & 0xFF for code, _ in MINE[x]).ljust(SLOTS, b'\xff')


def main():
    entries = [code >> 8 & 0xFF for code, _ in GOODS]; check('%d goods with a name, each an entry of its own, none past %02X' % (len(GOODS), LAST), len(set(entries)) == len(GOODS) and max(entries) <= LAST, len(set(entries)), max(entries)); seed_goods(); server.start()
    try:
        for x in NAMES:
            p = Player(x); p.go(x); check(p.name + ': the room is empty', p.room[0x84:0x84 + SLOTS] == b'\xff' * SLOTS)
            wrong = [(n, got) for i, (code, n) in enumerate(MINE[x]) for got in [good(p, i, 0x1100 + i)] if got != (i, code >> 8 & 0xFF)]
            check('%s: %d placed, %s to %s' % (p.name, len(MINE[x]), MINE[x][0][1], MINE[x][-1][1]), not wrong, wrong); p.go(x); check(p.name + ': all there after coming in again', in_room(p, x), p.room[0x84:0xA4].hex()); p.close()
        time.sleep(settle); wrong = [x for x in NAMES if kept(x) != (['%08x %s' % g for g in MINE[x]], [])]; check('saved with their names, none left in a bag', not wrong, wrong)
        server.kill(); server.start()
        for x in NAMES:
            p = Player(x); p.go(x); check(p.name + ': all there after the server was started again', in_room(p, x), p.room[0x84:0xA4].hex())
            wrong = [i for i in range(len(MINE[x])) if good(p, i) != (i, 0xFFFF)]; check('%s: all taken back' % p.name, not wrong, wrong); p.go(x); check(p.name + ': the room is empty again', p.room[0x84:0x84 + SLOTS] == b'\xff' * SLOTS); p.close()
        time.sleep(settle); wrong = [x for x in NAMES if kept(x) != ([], sorted(MINE[x]))]; check('every good is back in its bag under its name, once', not wrong, wrong)
    finally: server.kill(); drop()
    print('room goods ok: %d goods, %d checks' % (len(GOODS), checks))


if __name__ == '__main__': main()
