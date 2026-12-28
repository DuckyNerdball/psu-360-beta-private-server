# join.sh <server exe> 0 | 1 | left <game patch of that build> <folder of tools/mag_types.py make, stamped> <DATA folder as installed> [first port]: a joining player with today's files takes what the host has
# that differs, as the Game Launcher does; then both have the same mags, game patch and mag table (added 2026-12-26). The DATA folder is only copied.
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); O=${6:-48450}; D=$PSU_RUN/magjoin$O; H=C:/psu-fast/maghost; J=C:/psu-fast/magjoiner; G="E:/Emulators/Xbox 360/Xenia PSU Private EMU"; DD=content/0000000000000000/534507E9/00080000/273E47091D5AA1211C9D63C11D5BC4FCC0DE7D7553/DATA
netstat -ano | grep -q ":$((O+3)) .*LISTEN" && { echo "port $((O+3)) is taken"; exit 1; }; rm -rf $D $H $J; mkdir -p $D $H/$DD $H/patches $H/dev $H/psu-private-server $J/patches; cp "$5"/*.nbl "$5"/*.afs $H/$DD/; cp "$5"/*.nbl "$5"/*.afs $J/; cp -r "$5/Item Manager backup" $H/$DD/; cp -r "$5/Item Manager backup" $J/; cp "$G/dev/Imported Items.json" $H/dev/
for f in $H $J; do cp "$G/patches/534507E9 - Item Manager mags.patch.toml" $f/patches/; done; cp "$3" "$H/patches/534507E9 - PSU Private Server.patch.toml"; cp "$1" $H/psu-private-server/
[ $2 = 0 ] || python -X utf8 $HERE/../../mag_types.py go "$4" --data $H/$DD --game $H | tail -1
printf "sheets_dir = ${PSU_SHEETS:-}\nmongo_uri =\nmax_players = 4\ngame_dir = $H\napi_port = $O\npatch_port = $((O+1))\nlogin_port = $((O+2))\ngame_port = $((O+3))\n" > $D/server.ini
export MELTY_NET_DIR="$(cygpath -w $D)"; unset PSU_MONGO; "$1" --server > $D/out.txt 2>&1 & P=$!; for i in $(seq 1 120); do netstat -ano | grep -q ":$((O+3)) .*LISTEN" && break; sleep 1; done
python -X utf8 - $O $J $HERE/../../../sheets/content_share.json $H <<'P'
import sys, json, hashlib, urllib.request as R, os
J, H = sys.argv[2] + '/', sys.argv[4] + '/'; u = 'http://127.0.0.1:%s/psu/' % sys.argv[1]; L = json.load(R.urlopen(u + 'content', timeout=120)); row = {r['id']: r for r in json.load(open(sys.argv[3], encoding='utf-8'))['rows']}; took = []; sha = lambda b: hashlib.sha256(b).hexdigest()
for f in L['files']:
    r = row.get(f['id'], {}); n = r.get('file'); p = J + ('patches/' if r.get('place') == 'patches' else '') + (n or '')
    if not n or not f.get('sha256') or not os.path.exists(p): continue
    if sha(open(p, 'rb').read()) != f['sha256']: b = R.urlopen(u + 'content-file?id=' + f['id'], timeout=120).read(); assert sha(b) == f['sha256']; open(p, 'wb').write(b); took.append((n, len(b)))
print('takes', len(took), 'files, %.1f MB:' % (sum(n for _, n in took) / 1e6), ', '.join(n for n, _ in took))
import base64
b = base64.b64decode(json.load(R.urlopen(u + 'game-patch', timeout=60))['toml64'])
print('the host\'s game patch:', 'the same file' if b == open(H + 'patches/534507E9 - PSU Private Server.patch.toml', 'rb').read() else 'NOT the same (%d bytes)' % len(b), '; mag rows in it:', b.count(b'# T-Mags') + b.count(b'0x821DEAC0'))
print('mag table:', open(J + 'patches/534507E9 - Item Manager mags.patch.toml', encoding='utf-8').read().count('0x011B'), 'R-Mags under AOTI\'s numbers')
P
python -X utf8 $HERE/../../mag_types.py check "$4" --data $J $([ $2 = left ] && echo --left) | head -1
I=$(ps -p $P | awk 'NR==2{print $4}'); taskkill //F //PID $I >/dev/null; sleep 1; rm -rf $D $H $J
