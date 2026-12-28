# magdb.sh <server exe> [first port] [cases]: magdb.py's cases, on the database PSUCopyMagdb (mongo.sh start), dropped before and after (added 2026-12-26)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${2:-47560}; D=$PSU_RUN/magdb$O; W=$(cygpath -m $D); export DB=PSUCopyMagdb$O; rm -rf $D; mkdir -p $D/game/dev; cp "${ITEMS:-E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json}" "$D/game/dev/Imported Items.json"
netstat -ano | grep -q ":$((O+3)) .*LISTEN" && { echo "port $((O+3)) is taken"; exit 1; }
py(){ python -u -B -X utf8 "$@"; }; dropdb(){ py $HERE/magdb.py prepare files $DB $W; }; dropdb; py $HERE/../testunused/rows.py "$W/rows.json"
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = mongodb://127.0.0.1:$((O+4))\nmongo_db = $DB\nmax_players = 12\ngame_dir = $W/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\nplanet_select = 0\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$W/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PSU_TEST_MISSIONS="$W/rows.json" PSU_TEST_DB="$DB" PSU_TEST_IMPORTED="$W/game/dev/Imported Items.json" PSU_TEST_NOTE="$W/who.json" PSU_TEST_AWAY="$W/away"; unset PSU_MONGO
python -u -B -X utf8 $HERE/magdb.py relay $((O+4)) "$W/away" > /dev/null 2>&1 & R=$!
stop(){ I=$(ps -p $1 | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; }
for case in ${3:-gone empty files due dueodd away}; do for c in fill $case; do
  [ $c = fill ] && { dropdb; rm -rf $D/accounts; }
  py $HERE/magdb.py prepare $c $DB $W; "$1" --server >> $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
  timeout 150 python -u -B -X utf8 $HERE/magdb.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $c 2>&1 | grep -v "^put in" | tail -4 | grep -v "^ok .*put into the mag"; ps -p $P > /dev/null || echo "   THE SERVER HAS ENDED"; stop $P; sleep 2
done; done; grep -a "xception\|can't name\|missed\|again\|away" $D/server.log | cut -c14-170 | sort | uniq -c | tail -10; stop $R; sleep 1; rm -rf $D; dropdb
