# run.sh <server exe> windows | rules | two | creatures | partners | story | off [first port]: AOTI's timed hits on a practice server of its own with json storage (added 2026-12-29); what each does: timedbot.py, partnerbot.py. PSU_SHEETS=<folder>: a copy of sheets/ to use
# instead of what is built in (the switch on 0 for "off"). ONLY, REPS, HITS, FPS, PSU_TIMED: timedbot.py, windows.py. The comparison of two servers with the same dice is same.sh
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${3:-43800}; case $2 in partners|story) B=partnerbot; export FOES="polavohra bil-de-vear rogues-male delnadian";; *) B=timedbot;; esac; . "$HERE/server.sh"
up "$1" --server || exit 1
timeout ${T:-1500} python -u -B -X utf8 $HERE/$B.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $2 2>&1; r=$?
grep -a "WARN\|xception" $D/server.log | sort | uniq -c | cut -c1-260 | tail -8; [ -n "$KEEP" ] && cp $D/server.log "$KEEP"; down; rm -rf $D; exit $r
