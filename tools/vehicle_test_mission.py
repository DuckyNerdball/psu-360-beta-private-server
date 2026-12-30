"""The missions to try the beta's vehicles in (added 2026-12-28, the user: "Yes, try one"; dev tool, never shipped): Vehicle Test, six airboards, and Vehicle Test (Bike), six land bikes, at the round counter of the GUARDIANS Dagora Branch on
Moatoob (118: ask the type clerk for Missions), where the online game's airboard race was taken: rank C, no level needed, no creatures, nothing to win: ours, not Sega's. The place is Sega's ring on Moatoob, sd0800, which no mission of ours or of the finished game uses and where the online game's airboard race was held.
The vehicles stand in the block's row ("vehicles", server/Data/Vehicles.cs); the way out is in the dead end beside the start. Saving a mission in the Level Editor may drop that list: run go again.
usage: python -X utf8 tools/vehicle_test_mission.py check | go | undo   [--mongo host:port, else 127.0.0.1:27017] [--db base, else PSU]
go writes only these two missions and stops if a mission of the name or number is there already that this tool did not write; undo takes out only what is as go wrote it. The server reads them as it starts."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BY = 'tools/vehicle_test_mission.py'; MAP = 'xf_sn_sd0800_00'; COUNTER = 118; BIKE_TRACK = 76      # xa_VEHICLE_BIKE, the music of Sega's floaters (cwBgm_Vehicle 0)
START = dict(x=-530.0, y=0.0, z=-160.0, facing=90.0); LINE = [-260.0, -220.0, -180.0, -140.0, -100.0, -60.0]; LINE_X = -470.0; OUT = dict(x=-440.0, y=-0.6, z=-640.0, facing=270.0)      # on level ground of collision.ynr
MISSIONS = [('Vehicle Test', 8990000, 'airboard', 'Get on an airboard and\nride the ring. There is\nnothing to fight.'), ('Vehicle Test (Bike)', 8980000, 'bike', 'Get on a bike and ride\nthe ring. There is\nnothing to fight.')]


def docs():
    """{(database's ending, collection): rows}"""
    out = {}
    for name, quest, kind, orders in MISSIONS:
        rank = dict(rank='C', requiredLevel=0, enemyLevel=1, reward=0, partyMin=1, partyMax=6, hpPercent=100, damagePercent=100, expPercent=100)
        out.setdefault(('-Missions', 'Missions'), []).append(dict(_id=name, enabled=True, city='Neudaiz', counter=COUNTER, location='Test course', orders=orders, clearText='Test over!', quest=quest, maxRank='C',
                                                                  finishTo='dagora-guardians', cancelTo='dagora-guardians', ownDrops=True, replaces=False, ranks=[rank], npcs=[], keys=[], fences=[], objects=[], drops=[], by=BY))
        out['-Missions', name + ' - Blocks'] = [dict(START, _id='block-1', block=1, map=MAP, title='Ring', music=BIKE_TRACK, by=BY,
                                                     vehicles=[dict(kind=kind, x=LINE_X, y=0.0, z=z, facing=90.0, returns=60) for z in LINE])]
        out['-Missions', name + ' - Doors'] = [dict(OUT, _id='b1-end-1', block=1, kind='end', locked=False, model=0, arriveX=0.0, arriveY=0.0, arriveZ=0.0, arriveFacing=0.0, radius=20.0, key=255, afterFight='', goesOn=0, by=BY)]
        # the game takes a place without boxes or creatures for a lobby: four boxes behind the start, with nothing in them
        slug = '-'.join(''.join(c if c.isalnum() else ' ' for c in name.lower()).split())
        out['-Boxes', name] = [dict(_id='b1-box-%d' % (i + 1), block=1, place=slug + '-1', x=-560.0, y=0.0, z=-290.0 + 20 * i, facing=90.0, locked=False, model=10, modelName='container', hits=1, dropTable=0, dropType=0, showFlag=32, id=0x300 + i, by=BY) for i in range(4)]
    return out


def main():
    from mission_drops import Mongo
    a = sys.argv[1:]; at, base = '127.0.0.1:27017', 'PSU'
    for k in ('--mongo', '--db'):
        if k in a:
            i = a.index(k); v = a[i + 1]; del a[i:i + 2]
            if k == '--mongo': at = v
            else: base = v
    if len(a) != 1 or a[0] not in ('check', 'go', 'undo'): sys.exit(__doc__)
    host, port = at.split(':'); mg = Mongo(host, int(port)); plain = lambda r: json.dumps(r, sort_keys=True, default=lambda x: dict(x)); there, new, other = [], [], []
    for (end, coll), rows in docs().items():
        now = {r['_id']: r for r in mg.find(base + end, coll)}
        for r in rows:
            old = now.get(r['_id']); (new if old is None else there if plain(old) == plain(r) else other).append((end, coll, r, old))
        if coll == 'Missions':
            numbers = {m['quest'] // 10: m['_id'] for m in now.values() if m.get('quest')}
            for r in rows:
                if numbers.get(r['quest'] // 10, r['_id']) != r['_id']: sys.exit('STOPPED: number %d is taken by %s' % (r['quest'], numbers[r['quest'] // 10]))
        elif a[0] == 'go' and set(now) - {r['_id'] for r in rows}: sys.exit('STOPPED: %s has rows this tool does not know' % coll)
    print('%d rows are as written, %d are not there, %d are there and different' % (len(there), len(new), len(other))); [print('   different:', e + '/' + c, r['_id'], '(ours, changed since)' if o.get('by') == BY else '(not ours)') for e, c, r, o in other]
    if a[0] == 'check': return
    if a[0] == 'go':
        if any(o.get('by') != BY for _, _, _, o in other): sys.exit('STOPPED, nothing written')
        for e, c, r, o in other: mg.delete(base + e, c, [r['_id']])
        for e, c, r, _ in new + other: mg.insert(base + e, c, [r])
        print('%d rows written; restart the server to see them' % len(new + other))
    else:
        for e, c, r, _ in there: mg.delete(base + e, c, [r['_id']])
        for e, c in {(e, c) for e, c, *_ in there if c != 'Missions'}:
            if not mg.find(base + e, c): mg.cmd(base + e, {'drop': c})
        print('%d rows taken out%s' % (len(there), '; the changed ones stay' if other else ''))
    left = [(e, c, r['_id']) for (e, c), rows in docs().items() for r in rows if (plain(r) in {plain(x) for x in mg.find(base + e, c)}) != (a[0] == 'go')]; print('read back:', 'right' if not left else left)


if __name__ == '__main__': main()
