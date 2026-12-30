# run.sh <server exe> shots | drops | ordinary | grind | hurt | off | offdrops [first port]: elementbot.py on a practice server of its own with json storage (added 2026-12-29). shots: the damage; drops: what falls, picked up, saved, the server started
# anew; ordinary: the same creatures in a mission that isn't Infinity's; off, offdrops: an exe built with sheets/element_drops.json on 0
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${3:-42600}; D=$PSU_RUN/elem$O; rm -rf $D; mkdir -p $D/game/dev; cp "E:/Emulators/Xbox 360/Xenia PSU Private EMU/dev/Imported Items.json" $D/game/dev/
HP=100; [ "$2" = shots ] || [ "$2" = off ] && HP=60000
FOE_HP=$HP FOES="polavohra grarl-basta booma delnadian endrum-vobis rogues-male" python -X utf8 $HERE/../testunused/rows.py "$(cygpath -m $D)/rows.json" $([ "$LEVEL_1" = 1 ] && echo 1 || echo 110); [ "$2" = hurt ] && sed -i "s/\"damagePercent\": 10,/\"damagePercent\": ${FOE_DAMAGE:=30},/g" $D/rows.json
SH=; [ "$2" = drops ] || [ "$2" = ordinary ] || [ "$2" = offdrops ] && { cp -r $HERE/../../../sheets $D/sheets; SH="$(cygpath -m $D)/sheets"; }
if [ "$2" = ordinary ] || [ "$LEVEL_1" = 1 ]; then python -X utf8 $HERE/mission.py "$(cygpath -m $D)/rows.json" "Card Check" 2 $SH; else python -X utf8 $HERE/mission.py "$(cygpath -m $D)/rows.json" "Card Check (Infinity)" 360 $SH; fi
printf "sheets_dir = $SH\nmongo_uri =\nmax_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\nplanet_select = 0\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_TEST_ACCOUNTS="$(cygpath -m $D)/accounts" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json" FOE_DAMAGE PSU_TEST_ELEMENTS="${ELEMENTS:-100 1000000000000}"; unset PSU_MONGO
up(){ "$1" --server >> $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1; }
down(){ I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 2; }
bot(){ timeout ${T:-900} python -u -B -X utf8 $HERE/elementbot.py "$PSU_TESTER" 127.0.0.1 "$PSU_TEST_MISSIONS" $1 2>&1; }
up "$1"; bot $2; if [ "$2" = drops ]; then sleep 5; down; up "$1"; bot again; fi
grep -a "WARN\|xception" $D/server.log | sort | uniq -c | cut -c1-260 | tail -8; [ -n "$KEEP" ] && cp $D/server.log "$KEEP"; down; rm -rf $D
