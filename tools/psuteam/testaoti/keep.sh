# keep.sh <server exe> [first port]: keepbot.py's three parts on one practice server started three times; DB=PSUCopy...: with that database (mongo.sh start), dropped before and after (added 2026-12-26)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${2:-47550}; D=$PSU_RUN/keep$O; rm -rf $D; mkdir -p $D/game/dev; LIST="${ITEMS:-E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json}"; cp "$LIST" $D/list.json
netstat -ano | grep -q ":$((O+3)) .*LISTEN" && { echo "port $((O+3)) is taken"; exit 1; }
dropdb(){ [ -n "$DB" ] && python -X utf8 - "$DB" "$HERE/../.." <<'P'
import sys; db = sys.argv[1]; sys.path.insert(0, sys.argv[2]); assert db.startswith('PSUCopy'); import mission_drops as D
m = D.Mongo('127.0.0.1', 49709); [m.cmd(x['name'], {'dropDatabase': 1}) for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == db or x['name'].startswith(db + '-')]
P
}; dropdb; python -X utf8 $HERE/../testunused/rows.py "$(cygpath -m $D)/rows.json"
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = ${DB:+mongodb://127.0.0.1:49709}\n${DB:+mongo_db = $DB\n}max_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$(cygpath -m $D)/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json" PSU_TEST_DB="$DB" PSU_TEST_LIST="$(cygpath -m $D)/list.json" PSU_TEST_NOTE="$(cygpath -m $D)/who.json"; unset PSU_MONGO
for part in 1 2 3; do
  if [ $part = 2 ]; then echo '[ broken' > "$D/game/dev/Imported Items.json"; else cp $D/list.json "$D/game/dev/Imported Items.json"; fi
  "$1" --server >> $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
  timeout 120 python -u -B -X utf8 $HERE/keepbot.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $part 2>&1
  I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 2
done; grep -a "set aside\|can't name\|was not read\|xception" $D/server.log | cut -c14-150 | sort | uniq -c | head -12; rm -rf $D; dropdb
