# hostrow.sh <exe with types 0> <exe with types 1> [first port], DB=PSUCopy... (mongo.sh start): hostrowbot.py on the same database with types 0, 1, 0 and 1 (added 2026-12-26)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${3:-48380}; D=$PSU_RUN/hostrow$O; rm -rf $D; mkdir -p $D/game/dev; LIST="${ITEMS:-E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json}"; cp "$LIST" "$D/game/dev/Imported Items.json"
netstat -ano | grep -q ":$((O+3)) .*LISTEN" && { echo "port $((O+3)) is taken"; exit 1; }
dropdb(){ [ -n "$DB" ] && python -X utf8 - "$DB" "$HERE/../.." <<'P'
import sys; db = sys.argv[1]; sys.path.insert(0, sys.argv[2]); assert db.startswith('PSUCopy'); import mission_drops as D
m = D.Mongo('127.0.0.1', 49709); [m.cmd(x['name'], {'dropDatabase': 1}) for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == db or x['name'].startswith(db + '-')]
P
}; dropdb; FOES="rappy delsaban" python -X utf8 $HERE/../testunused/rows.py "$(cygpath -m $D)/rows.json"
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = ${DB:+mongodb://127.0.0.1:49709}\n${DB:+mongo_db = $DB\n}max_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\nplanet_select = 0\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$(cygpath -m $D)/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json" PSU_TEST_DB="$DB" PSU_TEST_LIST="$(cygpath -m $D)/list.json" PSU_TEST_NOTE="$(cygpath -m $D)/who.json"; unset PSU_MONGO
export PYTHONPATH="$HERE/../.."
for part in 0 1 0 1; do F="$1"; [ $part = 1 ] && F="$2"
  "$F" --server >> $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
  timeout 300 python -u -B -X utf8 $HERE/hostrowbot.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $part 2>&1; grep -a " mags: " $D/server.log | cut -c14-230 | tail -2
  I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 2
done; rm -rf $D; dropdb
