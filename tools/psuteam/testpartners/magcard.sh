# magcard.sh <server exe> [first port] [db]: magcardbot.py on a practice server that is started twice; db: with a throwaway database on 49709 (added 2026-12-30)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); X=$1; O=${2:-47660}; for p in $O $((O+1)) $((O+2)) $((O+3)); do netstat -ano | grep -q ":$p .*LISTEN" && { echo "port $p is in use"; exit 1; }; done; D=$PSU_RUN/magcard$O; W=$(cygpath -m $D); rm -rf $D; mkdir -p $D; [ -n "$3" ] && export DB=PSUCopyMagCard$O || unset DB
dropdb(){ [ -n "$DB" ] && python -X utf8 - "$DB" "$HERE/../.." <<'P'
import sys; db = sys.argv[1]; sys.path.insert(0, sys.argv[2]); assert db.startswith('PSUCopy'); import mission_drops as D
m = D.Mongo('127.0.0.1', 49709); [m.cmd(x['name'], {'dropDatabase': 1}) for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == db or x['name'].startswith(db + '-')]
P
}; dropdb; python -X utf8 $HERE/../testunused/rows.py $W/rows.json 110
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = ${DB:+mongodb://127.0.0.1:49709}\n${DB:+mongo_db = $DB\n}max_players = 12\ngame_dir = $W/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$W/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$W/rows.json"; unset PSU_MONGO
for turn in first again; do
  "$X" --server > $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 240); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1; echo "-- $turn"
  timeout 240 python -u -B -X utf8 $HERE/magcardbot.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $turn 2>&1; I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 2
done; grep -a "WARN\|xception\|unhandled\|handed over" $D/server.log | cut -c14-200 | sort | uniq -c | tail -8; dropdb; rm -rf $D
