# run.sh <server exe> [first port] [bot]: artsbot.py (or another bot of this folder) on a practice server of its own, json files (DB=PSUCopyArts...: that database on the test server, dropped before and after; the bots need json files, so only cladshop there); DROPS=n: the disks' chance n times as big (added 2026-12-26)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${2:-50400}; D=$PSU_RUN/arts$O; rm -rf $D; mkdir -p $D/game/dev; python -X utf8 $HERE/cladrows.py "$(cygpath -m $D)/rows.json"
cp "E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json" $D/game/dev/ 2>/dev/null
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = ${DB:+mongodb://127.0.0.1:49709}\n${DB:+mongo_db = $DB\n}max_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_PSPI_ARTS=${DROPS:-1} PSU_TEST_ACCOUNTS="$(cygpath -m $D)/accounts"; [ "$3" != "" ] && export PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json"
unset PSU_MONGO
dropdb(){ [ -n "$DB" ] && python -X utf8 - "$DB" "$HERE/../.." <<'P'
import sys; db = sys.argv[1]; sys.path.insert(0, sys.argv[2]); assert db.startswith('PSUCopyArts'); import mission_drops as D
m = D.Mongo('127.0.0.1', 49709); L = [x['name'] for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == db or x['name'].startswith(db + '-')]; [m.cmd(x, {'dropDatabase': 1}) for x in L]; print('dropped', L)
P
}; dropdb
if [ -n "$OLD" ]; then "$OLD" --server > $D/old.txt 2>&1 & Q=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 5; I=$(ps -p $Q | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 2; grep -a "Private Server" $D/server.log | tail -1; fi      # an earlier server makes the database first
"$1" --server > $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
timeout ${T:-900} python -u -B -X utf8 $HERE/${3:-artsbot}.py "$PSU_TESTER" 127.0.0.1 $(case "$3" in cladbot|fullbot|limitbot) echo "$PSU_TEST_MISSIONS";; esac) 2>&1; [ -n "$KEEP" ] && cp $D/server.log "$KEEP"
grep -a "WARN\|xception" $D/server.log | sort | uniq -c | cut -c1-240 | tail -5; I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 1; rm -rf $D; dropdb
