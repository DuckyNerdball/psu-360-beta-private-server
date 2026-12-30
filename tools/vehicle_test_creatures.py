"""Something to shoot at from the airboard (added 2026-12-28; dev tool, never shipped): five desert creatures on the first stretch of the mission Vehicle Test (tools/vehicle_test_mission.py): two Navals, two Vandas and a Drua Gohra, level 1, as they
come on Moatoob. The places are ours, on level ground (collision.ynr of sd0800). Vehicle Test (Bike) and Panther Blitz stay without any. A tool of its own, so the mission's rows and that tool's check, go and undo stay as they are.
usage: python -X utf8 tools/vehicle_test_creatures.py check | go | undo   [--mongo host:port, else 127.0.0.1:27017] [--db base, else PSU]      the server reads them as it starts"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
MISSION, BY = 'Vehicle Test', 'tools/vehicle_test_creatures.py'; END, COLL = '-Missions', MISSION + ' - Enemies'
GROUPS = [('naval', 2, -100.0, -9.0, -180.0), ('vanda', 2, 100.0, -12.0, -140.0), ('drua-gohra', 1, 200.0, -12.0, -300.0)]


def docs():
    return [dict(_id='b1-fight-%d' % (i + 1), block=1, x=x, y=y, z=z, facing=270.0, locked=False, wake=200.0, walk=300.0, fromBox='', sequencing=False, waveSequencing=False,
                 waves=[dict(formation=0, delay=0, enemies=[dict(enemy=e, count=n)])], by=BY) for i, (e, n, x, y, z) in enumerate(GROUPS)]


def main():
    from mission_drops import Mongo
    a = sys.argv[1:]; at, base = '127.0.0.1:27017', 'PSU'
    for k in ('--mongo', '--db'):
        if k in a:
            i = a.index(k); v = a[i + 1]; del a[i:i + 2]
            if k == '--mongo': at = v
            else: base = v
    if len(a) != 1 or a[0] not in ('check', 'go', 'undo'): sys.exit(__doc__)
    host, port = at.split(':'); mg = Mongo(host, int(port)); db = base + END; plain = lambda r: json.dumps(r, sort_keys=True, default=dict); now = {r['_id']: r for r in mg.find(db, COLL)}; want = {r['_id']: r for r in docs()}
    if not any(m['_id'] == MISSION for m in mg.find(db, 'Missions')): sys.exit('STOPPED: no mission %s in %s' % (MISSION, db))
    strange = [k for k, r in now.items() if r.get('by') != BY]; same = [k for k in want if k in now and plain(now[k]) == plain(want[k])]
    print('%d of %d groups are as written, %d of ours differ, %d are somebody else\'s' % (len(same), len(want), len(now) - len(same) - len(strange), len(strange)))
    if a[0] == 'check': return
    if strange: sys.exit('STOPPED, nothing changed: ' + ', '.join(strange))
    if now: mg.delete(db, COLL, list(now))
    if a[0] == 'go': mg.insert(db, COLL, docs())
    elif COLL in mg.collections(db): mg.cmd(db, {'drop': COLL})
    left = {r['_id']: plain(r) for r in mg.find(db, COLL)}; print('read back:', 'right' if left == ({k: plain(r) for k, r in want.items()} if a[0] == 'go' else {}) else 'WRONG'); print('restart the server to see it')


if __name__ == '__main__': main()
