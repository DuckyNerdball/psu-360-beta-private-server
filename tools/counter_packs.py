"""The mission rows of one counter from the player's database, as a file for a practice server (PSU_TEST_MISSIONS), so its whole list can be made without a database (added 2026-12-27). Only reads: the one command it sends is find.
usage: python -X utf8 tools/counter_packs.py <counter's number> <out.json> [host port, 127.0.0.1 27017 by default]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mission_drops as D                      # noqa: E402
number, out = int(sys.argv[1]), sys.argv[2]; host, port = (sys.argv[3], int(sys.argv[4])) if len(sys.argv) > 4 else ('127.0.0.1', 27017)
sheet = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets', 'counters.json'), encoding='utf-8'))['rows']
want = set(next(r for r in sheet if r['counter'] == number)['missions']); db = D.Mongo(host, port); lists, boxes = {}, {}
lists['Missions'] = [m for m in db.find('PSU-Missions', 'Missions') if m['_id'] in want]
for m in lists['Missions']:
    for kind in ('Blocks', 'Enemies', 'Doors', 'Rewards'):
        r = db.find('PSU-Missions', '%s - %s' % (m['_id'], kind))
        if r: lists['%s - %s' % (m['_id'], kind)] = r
    r = db.find('PSU-Boxes', m['_id'])
    if r: boxes[m['_id']] = r
json.dump({'lists': lists, 'boxes': boxes}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, default=str)
print('%d of %d missions, %d lists -> %s (%d KB)' % (len(lists['Missions']), len(want), len(lists), out, os.path.getsize(out) // 1024)); missing = sorted(want - {m['_id'] for m in lists['Missions']}); missing and print('not in the database:', missing)
