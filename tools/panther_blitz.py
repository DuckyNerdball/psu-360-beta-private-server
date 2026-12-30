"""Panther Blitz, the airboard race (added 2026-12-28, the user: "thats fine with me just set it up"; dev tool, never shipped): one mission on Moatoob's round counter (GUARDIANS Dagora Branch, 118) with two entries, Single Player Mode
(one lap, one player) and Party Mode (three laps, up to six). The server's part is server/Data/Races.cs and server/Servers/LobbyRace.cs.
SEGA'S (from the videos youtube Awyz_gAe27c, pMEwXpy43jI, 9ML_Vz4C6oc, XN-8a0vJ9wg, oe2dc20xyeU and the beta's files): the map sd0800, the board, the name, the two modes, the counter and its words, "Virtual Space: Desert Track", the
red start fence, lap line and two check lines (their places read off the first video's radar on three laps: all three laps agree within 60 units), the words on the screen, one minute for 1000 points and 10 less for each second over it (the video's
930 for 1:07), no partner characters, the red speed-ups (the object is Sega's, its places are read off the video and only about right). OURS: no tickets and no fee, always open, three minutes for three laps, no prizes yet, results for each rider at their own finish, the six boards' places in a row behind the fence, no fire.
usage: python -X utf8 tools/panther_blitz.py check | go | undo   [--mongo host:port, else 127.0.0.1:27017] [--db base, else PSU]
go writes only this mission and stops if one of its name or number is there that this tool did not write; undo takes out only what is as go wrote it. The server reads it as it starts. Saving it in the Level Editor may drop "vehicles" and "race"."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BY = 'tools/panther_blitz.py'; NAME, QUEST, MAP, COUNTER, TRACK = 'Panther Blitz', 8970000, 'xf_sn_sd0800_00', 118, 76      # xa_VEHICLE_BIKE: which music Sega's race had is not known
START = dict(x=-330.0, y=-3.7, z=-170.0, facing=90.0)
# start and lap line first, then the two check lines in the way of travel; each from wall to wall (collision.ynr), the check lines in the corridor's narrowest place
LINES = [dict(x=-190.0, z=-330.0, x2=-190.0, z2=-5.0), dict(x=-690.0, z=-2175.0, x2=-690.0, z2=-1975.0), dict(x=-2185.0, z=-1230.0, x2=-1975.0, z2=-1230.0)]
FENCE = dict(id='start', block=1, x=-190.0, y=-9.6, z=-316.0, x2=-190.0, y2=-4.6, z2=-14.0, model=7, wall=1, opensWith='race')      # rows 807 and 851 of this map's obj_param.ynr: the red laser
BOARDS = [(-120.0, y, z) for y, z in ((-9.2, -270.0), (-8.6, -230.0), (-8.3, -190.0), (-8.1, -150.0), (-7.7, -110.0), (-6.7, -70.0))]      # on the ground
# Sega's own speed-ups (object type 57, model 3 = ob_yxx_all_speedup of this map, effect 2: 82118E68 -> 822708C0, twice the speed for a few seconds), settings and height as Karen's Rescue has its thirteen: they give twice the speed for 5 s (tools/vehicle_test.py). Ours: they stay for every rider and lap; on Sega's offline server a taken one is gone for all, and these have no time to come back
# Where: the first video's riders have the pink bubble of a speed-up, or one stands in the picture, about there (40.8, 72.3, 120.8, 167.5, 176.4 and 231 s); to within a hundred units
SPEEDUPS = [(-20.0, -9.0, -215.0), (127.0, 8.3, -2120.0), (-1987.0, 0.0, -2290.0), (-2188.0, 0.0, -1815.0), (-1601.0, -17.7, -274.0), (-542.0, 0.0, -157.0),
            (760.0, -27.8, -900.0), (1340.0, -12.2, -1640.0)];      # the last two are ours, where the first stretch has none in the picture
SPEEDUP = '0302000000000000' + 'ff' * 16
OUT = dict(x=-440.0, y=-0.6, z=-640.0, facing=270.0)      # the cave beside the start


def docs():
    """{(database's ending, collection): rows}"""
    entry = lambda rank, title, most: dict(rank=rank, title=title, requiredLevel=0, enemyLevel=1, reward=0, partyMin=1, partyMax=most, hpPercent=100, damagePercent=100, expPercent=100)
    out = {('-Missions', 'Missions'): [dict(_id=NAME, enabled=True, city='Neudaiz', counter=COUNTER, location='Virtual Space', orders='Try for the best time\nin single mode, or\nhave fun with a whole\nparty in party mode!',
                                            clearText='Track run complete!', quest=QUEST, maxRank='B', finishTo='dagora-guardians', cancelTo='dagora-guardians', ownDrops=True, replaces=False,
                                            ranks=[entry('C', 'Single Player Mode', 1), entry('B', 'Party Mode', 6)], npcs=[], keys=[], fences=[FENCE], objects=[], drops=[], by=BY)],
           ('-Missions', NAME + ' - Blocks'): [dict(START, _id='block-1', block=1, map=MAP, title='Virtual Space: Desert Track', music=TRACK, by=BY, vehicles=[dict(kind='airboard', x=x, y=y, z=z, facing=90.0, returns=60) for x, y, z in BOARDS],
                                                    race=dict(lines=LINES, laps=dict(C=1, B=3), full=dict(C=60, B=180), wait=60))],
           ('-Missions', NAME + ' - Set'): [dict(_id='block-1', block=1, map=MAP, source='type 57 of Karen\'s Rescue zone 1', flags=[], by=BY, objects=[[1, 57, x, y, z, 0.0, 0.0, 0.0, SPEEDUP] for x, y, z in SPEEDUPS])],
           ('-Missions', NAME + ' - Doors'): [dict(OUT, _id='b1-end-1', block=1, kind='end', locked=False, model=0, arriveX=0.0, arriveY=0.0, arriveZ=0.0, arriveFacing=0.0, radius=20.0, key=255, afterFight='', goesOn=0, by=BY)],
           # the game takes a place without boxes or creatures for a lobby: four boxes behind the riders, with nothing in them
           ('-Boxes', NAME): [dict(_id='b1-box-%d' % (i + 1), block=1, place='panther-blitz-1', x=-560.0, y=0.0, z=-290.0 + 20 * i, facing=90.0, locked=False, model=7, modelName='container', hits=1, dropTable=0, dropType=0, showFlag=32, id=0x300 + i, by=BY) for i in range(4)]}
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
