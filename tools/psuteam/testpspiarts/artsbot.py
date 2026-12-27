"""The PSP games' photon arts on a practice server (added 2026-12-26). Part 1 is tools/newartbot.py with them: learn each from its disk, find it in the next login's bag with its own numbers, link it, swing it (PP), hit
until it gains experience. Part 2: Clad 6's own counter lists exactly these disks and sells one. Run by run.sh."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); SHEETS_ = os.path.join(os.path.dirname(TOOLS), 'sheets')
mine = [r for r in json.load(open(os.path.join(SHEETS_, 'photon_arts.json'), encoding='utf-8'))['rows'] if 'tools/pspi_arts.py' in r['source']]
src = open(os.path.join(TOOLS, 'newartbot.py'), encoding='utf-8').read()
src = src.replace("STAGE = json.load(open(os.path.expanduser('~/psu-work/items/arts.json'), encoding='utf-8'))", 'STAGE = {"items": [{"code": r["code"], "photon_arts_row": r} for r in MINE]}').replace("SKIP = {'040c0400', '040d0100'}", 'SKIP = set()')
src = src.replace("WEAPONS = {2: '01020000',", "WEAPONS = {1: '01010000', 3: '01030100', 5: '01050601', 9: '01090000', 10: '010a0000', 2: '01020000',")
exec(compile(src, os.path.join(TOOLS, 'newartbot.py'), 'exec'), {'__name__': '__main__', '__file__': os.path.join(TOOLS, 'newartbot.py'), 'MINE': mine})
