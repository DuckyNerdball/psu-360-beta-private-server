# races.sh <server exe folder>: races.cs against that server's code (added 2026-12-27)
. /e/psu-work/env.sh; HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W); D=$PSU_RUN/races$$; mkdir -p $D/data; cp "$1"/PSUPrivateServer.exe $D/; printf "mongo_uri =\ngame_dir = $(cygpath -m $D)\n" > $D/data/server.ini
cd $D && /c/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe -nologo -out:races.exe -r:PSUPrivateServer.exe -r:System.Web.Extensions.dll "$(cygpath -w $HERE/races.cs)" | grep -i error; MELTY_NET_DIR="$(cygpath -w $D/data)" ./races.exe | grep -v "INFO\|^ *$"; cd /; rm -rf $D
