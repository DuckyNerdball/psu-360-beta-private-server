# odds.sh <server exe>: the odds of element_drops.json as they are and raised, and the damage table (Odds.cs)
D=$(mktemp -d -p "${PSU_RUN:-/tmp}"); H=$(cd "$(dirname "$0")" && pwd); cp "$1" "$D/PSUPrivateServer.exe"
/c/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe -nologo -o -out:"$(cygpath -w "$D")\\Odds.exe" -r:"$(cygpath -w "$D")\\PSUPrivateServer.exe" "$(cygpath -w "$H/Odds.cs")" | grep -v "^$"
echo "== as in the sheet"; "$D/Odds.exe"; r=$?; echo "== raised: every gun, a 50 one in 1000"; PSU_TEST_ELEMENTS="100 1000" "$D/Odds.exe" | sed -n '1,16p'; rm -rf "$D"; exit $r
