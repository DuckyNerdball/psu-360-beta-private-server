# same.sh <old server exe> <new server exe> [same | partners | story] [first port]: both servers get the same blows and the same dice (Seeded.cs), and every answer must be the same byte for byte (added 2026-12-29). With the switch on 0 in the new one: with the
# bit on the timed blows. BITS=0: no blow has the bit; then a new server with the switch on must answer as the old one too. OLD_SHEETS, NEW_SHEETS=<folder>: sheets instead of the built in ones. SEED_OFF=1: other dice for the new one, to see that it is noticed
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${4:-43860}; M=${3:-same}; case $M in partners|story) B=partnerbot; export FOES="polavohra bil-de-vear rogues-male delnadian";; *) B=timedbot;; esac; OUT=$PSU_RUN/same$O; rm -rf $OUT; mkdir -p $OUT; bad=0
for w in old new; do
  X="$1"; PSU_SHEETS="$OLD_SHEETS"; [ $w = new ] && { X="$2"; PSU_SHEETS="$NEW_SHEETS"; }; mkdir -p $OUT/$w; cp "$X" $OUT/$w/PSUPrivateServer.exe; H=$HERE; [ $w = new ] && [ -n "$SEED_OFF" ] && { sed 's/new Random(seed)/new Random(seed + 7)/' $HERE/Seeded.cs > $OUT/Seeded.cs; H=$(cygpath -m $OUT); }
  /c/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe -nologo -o -out:"$(cygpath -w $OUT/$w)\\Seeded.exe" "$(cygpath -w $H/Seeded.cs)" | grep -v "^$"
  . "$HERE/server.sh"; export SEED_PORT=$((O+4)) SAME_OUT="$(cygpath -m $OUT)/$w.json"; up $OUT/$w/Seeded.exe $SEED_PORT || { bad=1; break; }
  timeout ${T:-1500} python -u -B -X utf8 $HERE/$B.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $M 2>&1 | grep -a "BAD\|FAIL\|Error\|written" | sed "s/^/$w: /"; down; rm -rf $D
done
[ $bad = 0 ] && python -X utf8 - "$(cygpath -m $OUT)" <<'Q'
import json, sys
a, b = (json.load(open(sys.argv[1] + '/%s.json' % w)) for w in ('old', 'new')); n = sum(len(g) for _, g in a); empty = [x for x, g in a if not g]
crit = sum(int.from_bytes(bytes.fromhex(h)[0x34:0x38], 'little') >> 22 & 1 for _, g in a for h in g); print('%d attacks, %d hits, %d of them critical; no answer to %d: %s' % (len(a), n, crit, len(empty), empty[:4]))
bad = [(x[0], [k for k, (p, q) in enumerate(zip(bytes.fromhex(''.join(x[1])), bytes.fromhex(''.join(y[1])))) if p != q][:4], len(x[1]), len(y[1])) for x, y in zip(a, b) if x != y]
print('PASS every answer is the same, byte for byte' if len(a) == len(b) and n and not bad else 'FAIL %d attacks answered differently: %s' % (len(bad), bad[:4])); sys.exit(bool(bad) or len(a) != len(b) or not n)
Q
r=$?; rm -rf $OUT; exit $r
