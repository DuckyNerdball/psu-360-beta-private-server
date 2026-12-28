"""The Colony's spaceport gates for the practice bots (added 2026-12-27). Until 0.6.464 a step into one was the trip to Parum itself; since 0.6.465 the game walks in and asks for the PPT Spaceport (0807), and what is picked
at the planet select screen comes as a second 0807 whose entry is the choice's number (server/Servers/PlanetTrips.cs; testtravel/travelbot.py plays all of it). trip() takes whichever the server has, also planet_select = 0."""
import json, os
_s = lambda n: json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets', n + '.json'), encoding='utf-8'))
FIRST = 101      # PlanetSelect.FirstEntry; 100 is Return
_T = _s('planet_select'); PORT = (_T['spaceport']['quest'], _T['spaceport']['zone'], _T['spaceport']['map'], 0)


def choice(stop):
    """(quest, zone, map, entry) of the 0807 that a row of sheets/planet_select.json is picked with."""
    r = next(r for r in _T['rows'] if r['id'] == stop); z = next(z for z in _s('zones')['rows'] if z['id'] == r['to'])
    return z['quest'], z['zone'], z['map'], FIRST + [x['id'] for x in _T['rows']].index(stop)


def trip(tripped, by_trip, warp, stop='parum-1'):
    """After the step into a gate. tripped(): whether a 021B comes by itself within a moment; by_trip(): the rest of that trip; warp(quest, zone, map, entry): an 0807 and the load after it. What warp or by_trip returned."""
    if tripped(): return by_trip()
    warp(*PORT)
    return warp(*choice(stop))
