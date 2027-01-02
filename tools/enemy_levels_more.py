"""Creature levels 201 to 250 in sheets/enemy_levels.json (added 2026-12-30; the user on bosses that had 2 HP at the infinity sign: 'Adjust our level table'). Dev tool, never shipped.
A boss behind a gate has its mission's level + level_bonus: 205 at a rank whose creatures are 200, and SEGA's table for the beta (EnemyLevelBaseParam.ynr) ends at 200. Portable 2 Infinity's own
(su_EnemyLevelBaseParam.nbl, EnemyLevelBaseParam.unr: rows of 0x18 bytes from 0x10, levels 0 to 250) goes on to 250, on another scale: 5,100 HP at 200 where ours has 1,866. So ours go on from our row 200
in SEGA's proportion: value = ours at 200 x theirs at the level / theirs at 200. Levels 1 to 200 are never touched. The game itself knows creatures up to 200 only (823D2FE0, 823D2D48): these rows are
for the bosses' numbers, which the server keeps; missions, spawns and dungeons stay at 200 (tools/preflight.py, SpawnFields.MostLevel, Dungeons.MostLevel).
usage: python -X utf8 tools/enemy_levels_more.py go | check | undo          tools/enemy_stats.py writes 1 to 200 anew: run go after it, then tools/gen.py"""
import json, os, sys
SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets', 'enemy_levels.json')
FIRST, LAST = 201, 250
AT200 = {'hp': 5100, 'atp': 2300, 'dfp': 600, 'ata': 1000, 'evp': 660, 'exp': 1300}      # Infinity's row 200
EACH = {'hp': 8, 'atp': 5, 'dfp': 3, 'ata': 3, 'evp': 1, 'exp': 5}                       # and what every level from 201 to 250 adds to it, on the disc the same each time
raw = open(SHEET, encoding='utf-8', newline='').read(); d = json.loads(raw); own = [r for r in d['rows'] if r['level'] < FIRST]; top = own[-1]
assert [r['level'] for r in own] == list(range(1, FIRST))
more = [dict(top, id='lv-%d' % l, level=l, **{k: (top[k] * (AT200[k] + EACH[k] * (l - 200)) * 2 + AT200[k]) // (AT200[k] * 2) for k in AT200}) for l in range(FIRST, LAST + 1)]
what = sys.argv[1] if len(sys.argv) == 2 else sys.exit(__doc__)
if what == 'check':
    right = d['rows'] == own + more; print('levels 201 to 250 are %s' % ('in, as they should be' if right else 'not as they should be')); sys.exit(not right)
d['rows'] = own + (more if what == 'go' else [])
s = json.dumps(d, indent=2 if '\n  "' in raw else 1, ensure_ascii='\\u' in raw)
open(SHEET, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if '\r\n' in raw else s); print(len(d['rows']), 'levels;', d['rows'][-1])
