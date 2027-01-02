# a practice server for run.sh and same.sh (added 2026-12-29): folder and settings at port $O; up <exe> <arguments>, down. FOE_HP large: hundreds of hits, and no creature may fall
for p in $O $((O+1)) $((O+2)) $((O+3)); do netstat -ano | grep -q ":$p .*LISTEN" && { echo "port $p is in use, another test runs there"; exit 1; }; done
D=$PSU_RUN/timed$O; rm -rf $D; mkdir -p $D/game/dev; cp "E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json" $D/game/dev/
FOE_HP=${FOE_HP:-3000000} FOES="${FOES:-polavohra booma rogues-male grarl-basta delnadian endrum-vobis}" python -X utf8 $HERE/../testunused/rows.py "$(cygpath -m $D)/rows.json" ${FOE_LEVEL:-70}
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri =\nmax_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\nplanet_select = 0\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$(cygpath -m $D)/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json"; unset PSU_MONGO
up(){ "$@" >> $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && { sleep 1; return 0; }; sleep 1; done; echo "the server did not start"; tail -5 $D/stdout.txt; return 1; }
down(){ I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 1; }
