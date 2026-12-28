# magfight.sh <server exe> 0 | 1 [first port]: magfight.py on a practice server of its own with json storage, one creature with a great deal of health (added 2026-12-26). FOES, LEVEL, FOELEVEL, SHOTS
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${3:-48300}; for k in 0 1 2 3; do netstat -ano | grep -q ":$((O+k)) .*LISTEN" && { echo "port $((O+k)) is taken"; exit 1; }; done; D=$PSU_RUN/magfight$O; rm -rf $D; mkdir -p $D/game/dev; cp "${ITEMS:-E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json}" $D/game/dev/
FOES="${FOES:-delsaban}" python -X utf8 $HERE/../testunused/rows.py "$(cygpath -m $D)/rows.json" ${FOELEVEL:-100}; sed -i "s/\"hpPercent\": 400/\"hpPercent\": 60000/g" $D/rows.json
dropdb(){ [ -n "$DB" ] && python -X utf8 - "$DB" "$HERE/../.." <<'P'
import sys; db = sys.argv[1]; sys.path.insert(0, sys.argv[2]); assert db.startswith('PSUCopy'); import mission_drops as D
m = D.Mongo('127.0.0.1', 49709); [m.cmd(x['name'], {'dropDatabase': 1}) for x in m.cmd('admin', {'listDatabases': 1, 'nameOnly': True})['databases'] if x['name'] == db or x['name'].startswith(db + '-')]
P
}; dropdb
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = ${DB:+mongodb://127.0.0.1:49709}\n${DB:+mongo_db = $DB\n}max_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$(cygpath -m $D)/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json" PSU_TEST_DB="$DB" PSU_TEST_IMPORTED="$(cygpath -m $D)/game/dev/Imported Items.json"; unset PSU_MONGO
"$1" --server > $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
timeout ${T:-900} python -u -B -X utf8 $HERE/magfight.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $2 2>&1; grep -a "WARN\|exception\|Exception" $D/server.log | sort | uniq -c | cut -c1-260 | tail -8
I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 1; [ -n "$KEEP_WORK" ] || rm -rf $D; dropdb
