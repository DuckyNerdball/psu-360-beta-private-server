"""windows.json: the timing of every weapon type's blows out of the motion rows the player's game reads (added 2026-12-29), in the shape of sheets/timed_hits.json. usage: make_windows.py <folder with mot.py> <ga_tbl.nbl>
sheets/timed_hits.json has the same rows: after a change of the arts' motions in ga_tbl.nbl make both anew (python make_windows.py ... sheet)
row: 20, 21, 22 the three blows of a combo, 23 and on the arts' parts. mark: the 4th number of the row's timing block, soonest: the 3rd (when the next blow may start at all). A blow is timed when it starts more than mark - before and up to mark + after
frames after the one before it. sex: m, w, or c where both have the same row (guns)."""
import json, os, struct, sys
sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import mot
rows = []
for name, table in sorted(mot.tables(sys.argv[2]).items()):
    if not name[:2].isdigit() or not 1 <= int(name[:2]) <= 25: continue
    for x in mot.rows(table):
        if x['i'] < 20 or not x['t']: continue
        soonest, mark = struct.unpack('>4f', x['t'][:16])[2:]
        if mark > 0: rows.append(dict(weapon=int(name[:2]), sex=name[-1].lower(), row=x['i'], mark=int(mark), soonest=int(soonest), motion=x['name'].split('_', 2)[-1]))
out = dict(about='our ga_tbl.nbl: the beta\'s rows, AOTI\'s and the PSP arts; made by make_windows.py', frames_per_second=30, before=6, after=2, most_in_a_row=6)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'windows.json'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(out)[:-1] + ', "rows": [\n' + ',\n'.join('  ' + json.dumps(r) for r in rows) + '\n]}\n')
if sys.argv[3:] == ['sheet']:
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'sheets', 'timed_hits.json'); d = json.load(open(p, encoding='utf-8')); h = json.dumps({k: v for k, v in d.items() if k != 'rows'}, indent=1, ensure_ascii=False)[:-2]
    open(p, 'w', encoding='utf-8', newline='\n').write(h + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
print(len(rows), 'rows,', len({r['weapon'] for r in rows}), 'weapon types')
