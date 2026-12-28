# fallrun.sh <server exe> <port> <out folder> <mission>...: fallbot.py (or BOT=hurtbot) on a practice server with json storage and the story rows, creatures at FOE_DAMAGE percent and level FOE_LEVEL (own: the rank's) (added 2026-12-27). ROWS_FROM: the rows; MODE, RANK, LEVEL. Bash reads it as it goes: no change while one runs
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); X=$1; O=$2; OUT=$3; shift 3; for p in $O $((O+1)) $((O+2)) $((O+3)); do netstat -ano | grep -q ":$p .*LISTEN" && { echo "port $p is in use"; exit 1; }; done; D=$PSU_RUN/fall$O; mkdir -p "$D" "$OUT"
python -X utf8 - "${ROWS_FROM:-E:/psu-work/psuteam/storyfix/rows.json}" "$(cygpath -m $D)/rows.json" "${FOE_DAMAGE:-400}" "${FOE_LEVEL:-60}" <<'P'
import json,sys
r=json.load(open(sys.argv[1],encoding='utf-8'))
for m in r['lists']['Missions']:
    for q in m['ranks']: q.update(requiredLevel=0,**({'damagePercent':int(sys.argv[3])} if sys.argv[3]!='own' else {}),hpPercent=1000,**({'enemyLevel':int(sys.argv[4])} if sys.argv[4]!='own' else {}))
json.dump(r,open(sys.argv[2],'w',encoding='utf-8'))
P
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri = \nmax_players = 12\ngame_dir = $(cygpath -m $D)/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_TEST_MISSIONS="$(cygpath -m $D)/rows.json"
"$X" --server > $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
for m in "$@"; do timeout ${T:-420} python -B -X utf8 $HERE/${BOT:-fallbot}.py "$PSU_TESTER" "$PSU_TEST_MISSIONS" "$m" ${RANK:-C} > "$OUT/$m.txt" 2>&1; echo "exit $?" >> "$OUT/$m.txt"; done
grep -a "WARN\|xception" $D/server.log | cut -c14-220 | sort | uniq -c | tail -8 > "$OUT/warnings-$O.txt"; cp $D/server.log "$OUT/server-$O.log"
I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 1; rm -rf "$D"
