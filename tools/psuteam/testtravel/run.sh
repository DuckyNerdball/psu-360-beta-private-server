# run.sh <server exe> on | off [first port]: travelbot.py on a practice server of its own with json storage; off: the same exe with planet_select = 0. MAPS=0: a game folder without cg0900. Leaves the bytes the game gets in $OUT (added 2026-12-27)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${3:-47810}; for i in 0 1 2 3; do netstat -ano | grep -q ":$((O+i)) .*LISTEN" && { echo "port $((O+i)) is in use"; exit 1; }; done
D=$PSU_RUN/travel$O; rm -rf $D; mkdir -p $D/game $D/accounts; W=$(cygpath -m $D); export OUT=${OUT:-E:/psu-work/travel/out}; mkdir -p $OUT; case $2 in on) S=1;; off) S=0;; sheet) S=;; esac
printf "sheets_dir =\nmongo_uri =\nplanet_select = $S\nmax_players = 12\ngame_dir = $W/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)" PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1; unset PSU_MONGO
python -B $HERE/travelbot.py accounts "$PSU_TESTER" $W/accounts
"$1" --server > $D/stdout.txt 2>&1 & P=$!; for i in $(seq 1 60); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
timeout ${T:-400} python -u -B $HERE/travelbot.py $2 $W/server.log $W/accounts; r=$?; grep -a "WARN\|xception" $D/server.log | sort | uniq -c | cut -c1-240 | tail -8; grep -a "spaceport gates" $D/server.log
I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 1; [ -n "$KEEP" ] || rm -rf $D; exit $r
