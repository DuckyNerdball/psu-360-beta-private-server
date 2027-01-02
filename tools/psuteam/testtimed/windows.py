"""The one place the timed-hit tests take their numbers from (added 2026-12-29): sheets/timed_hits.json as soon as it is there, else windows.json beside this file (the same shape, AOTI's own numbers). PSU_TIMED=<file> names another, FPS=<number> another
number of frames a second (the server under test must then use the same). If the sheet gets another shape, only read() needs a change."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); SHEET = os.path.join(HERE, '..', '..', '..', 'sheets', 'timed_hits.json'); OWN = os.path.join(HERE, 'windows.json')
FILE = os.environ.get('PSU_TIMED') or (SHEET if os.path.exists(SHEET) else OWN)
def read(path):
    d = json.load(open(path, encoding='utf-8')); marks = {(r['weapon'], r['sex'], r['row']): (r['mark'], r.get('soonest', 0)) for r in d['rows']}
    return marks, float(d['frames_per_second']), d['before'], d['after'], d['most_in_a_row']
MARKS, FPS, BEFORE, AFTER, MOST = read(FILE); FPS = float(os.environ.get('FPS') or FPS)
def mark(weapon, sex, row):
    """the frame the window is built on, or None: this blow has none"""
    r = MARKS.get((weapon, sex, row)) or MARKS.get((weapon, 'c', row)); return r and r[0]
LATE = FPS / 2      # clearly too late: half a second past the window
CLEAR = 10          # clearly too early: this many frames before it (fewer when the window starts sooner, never fewer than 4)
def moment(weapon, sex, row, place):
    """frames from one blow to the next so that it falls there; None: no such window, or no room for a blow clearly too early"""
    m = mark(weapon, sex, row)
    if m is None: return None
    start = m - BEFORE; early = max(1, start - CLEAR)
    return {'middle': m - (BEFORE - AFTER) / 2, 'start': start + 1, 'end': m + AFTER - 1, 'early': early if start - early >= 4 else None, 'late': m + AFTER + LATE}[place]
def differences():
    """where the sheet's marks are not AOTI's"""
    own = read(OWN)[0]; return [] if FILE == OWN else ['%s: %s, AOTI %s' % (k, MARKS.get(k), own.get(k)) for k in sorted(set(own) | set(MARKS), key=str) if (MARKS.get(k) or [None])[0] != (own.get(k) or [None])[0]]
