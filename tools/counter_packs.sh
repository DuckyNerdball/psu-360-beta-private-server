# counter_packs.sh <server exe> <mission rows> <new or old folder for the packs> <the game's DATA folder> [first port]: Clad 6's whole mission list as the game gets it, for tools/infinity_counter_test.py and tools/counter_patch_test.py (added 2026-12-27).
# The rows: python -X utf8 tools/counter_packs.py 360 <file.json>. A practice server of its own, without a database; of the game's DATA folder only the names of the maps are read (a mission whose map isn't there is left out).
. /e/psu-work/env.sh; H=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${5:-47830}; for i in 0 1 2 3; do netstat -ano | grep -q ":$((O+i)) .*LISTEN" && { echo "port $((O+i)) is in use"; exit 1; }; done
D=${PSU_RUN:?}/packs${O:?}; [ -e "$D" ] && { echo "$D is there already"; exit 1; }; mkdir -p "$D/accounts" "$D/game/DATA" "$3"; W=$(cygpath -m "$D"); : > "$D/game/DATA/xf_PlyMotActDat.afs"
python - "$4" "$W/game/DATA" <<'P'
import os, sys
for d in ('Scene', 'Scene2'):
    os.makedirs(os.path.join(sys.argv[2], d))
    for n in os.listdir(os.path.join(sys.argv[1], d)): open(os.path.join(sys.argv[2], d, n), 'w').close() if '.' in n else None
P
printf "sheets_dir =\nmongo_uri =\nmax_players = 12\ngame_dir = $W/game\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > "$D/server.ini"
export PSU_TEST_MISSIONS="$2" MELTY_NET_DIR="$(cygpath -w "$D")" PSU_API_PORT=$O PSU_LOGIN_PORT=$((O+2)) PSU_GAME_PORT=$((O+3)) PSU_TEST_ACCOUNTS=$W/accounts PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PSU_CR_OUT="$3"; unset PSU_MONGO
"$1" --server > "$D/stdout.txt" 2>&1 & P=$!; for i in $(seq 1 90); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done; sleep 1
timeout 170 python -B -X utf8 "$H/controlroombot.py" "$PSU_TESTER" 127.0.0.1 > "$D/bot.log" 2>&1; r=$?; grep -a "the counter lists\|list of menu\|BAD\|PASS\|FAIL" "$D/bot.log"
I=$(ps -p $P | awk 'NR==2{print $4}'); [ -n "$I" ] && taskkill //F //PID $I >/dev/null 2>&1; sleep 1; rm -rf "$D"; exit $r
