#!/usr/bin/env bash
# PSU Private Server for Linux: starts, watches and stops the server on a machine without a screen. Added 2026-12-31.
# Only the server: there is no game, no window and no emulator in here. Settings: psu-server.conf beside this file. Help: ./psu-server.sh help
set -u
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
CONF="$HERE/psu-server.conf"
EXE="$HERE/PSUServerLinux.exe"
WAIT=600          # seconds a start may take, as in the Windows launcher
STOP_WAIT=60      # seconds the server gets to write every save

GAME_DIR="$HERE"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/PSUPrivateServer"
MONO="${MONO:-mono}"
OWN_SESSION=""

say() { printf '%s\n' "$*"; }
die() { printf '%s\n' "$*" >&2; exit 1; }

# the conf is read line by line, never run
if [ -f "$CONF" ]; then
  while IFS='=' read -r k v || [ -n "$k" ]; do
    k="$(printf '%s' "$k" | tr -d '[:space:]')"
    v="$(printf '%s' "${v:-}" | tr -d '\r' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//; s/^"\(.*\)"$/\1/')"
    case "$v" in "~/"*) v="$HOME/${v#\~/}";; esac
    [ -n "$v" ] || continue
    case "$k" in
      game_dir) GAME_DIR="$v";;
      data_dir) DATA_DIR="$v";;
      mono) MONO="$v";;
    esac
  done < "$CONF"
fi
PIDFILE="$DATA_DIR/server.pid"
LOG="$DATA_DIR/server.log"
OUT="$DATA_DIR/server-output.log"

port() { # port <name in server.ini> <the usual one>
  local p=""
  [ -f "$DATA_DIR/server.ini" ] && p="$(tr -d '\r' < "$DATA_DIR/server.ini" | sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*\([0-9][0-9]*\).*/\1/p" | tail -n 1)"
  printf '%s' "${p:-$2}"
}

answers() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

# the running server's process number, or nothing; a number left by an earlier run that now belongs to another program doesn't count
pid() {
  local p
  [ -f "$PIDFILE" ] || return 1
  p="$(tr -cd '0-9' < "$PIDFILE")"
  [ -n "$p" ] && kill -0 "$p" 2>/dev/null || return 1
  if [ -r "/proc/$p/cmdline" ]; then tr '\0' ' ' < "/proc/$p/cmdline" | grep -q 'PSUServerLinux' || return 1; fi
  printf '%s' "$p"
}

need() {
  command -v "$MONO" >/dev/null 2>&1 || die "Mono is missing: the server is a .NET program and needs it.
  Ubuntu or Debian:  sudo apt install mono-complete
  Fedora:            sudo dnf install mono-complete
  Arch:              sudo pacman -S mono"
  [ -f "$EXE" ] || die "PSUServerLinux.exe is not beside this script ($HERE)."
  [ "$(id -u)" != 0 ] || say "Note: the server doesn't need root. An ordinary user is safer."
  mkdir -p "$DATA_DIR" || die "Can't make the data folder $DATA_DIR."
}

# setsid: Ctrl+C or a closed terminal ends only this script, not the server in the background
launch() { cd "$HERE" && exec ${OWN_SESSION:-} env MELTY_NET_DIR="$DATA_DIR" "$MONO" "$EXE" --server --game-dir "$GAME_DIR" "$@"; }

addresses() {
  local a
  a="$(hostname -I 2>/dev/null | tr ' ' '\n' | grep -E '^[0-9]+\.' | paste -sd' ' - | sed 's/ / or /g')"
  printf '%s' "${a:-the address of this machine}"
}

start() {
  local p api s=0
  need
  if p="$(pid)"; then say "The server is already running (process $p)."; return 0; fi
  api="$(port api_port 36000)"
  answers "$api" && die "Something else already answers on port $api. Is another server running?"
  command -v setsid >/dev/null 2>&1 && OWN_SESSION=setsid
  ( launch </dev/null >"$OUT" 2>&1 ) &
  p=$!
  disown "$p" 2>/dev/null || true
  printf '%s\n' "$p" > "$PIDFILE"
  while ! answers "$api"; do
    if ! kill -0 "$p" 2>/dev/null; then
      printf '\n'; rm -f "$PIDFILE"
      say "The server stopped while it was starting. Its last lines:"
      tail -n 15 "$OUT" "$LOG" 2>/dev/null
      return 1
    fi
    if [ "$s" -ge "$WAIT" ]; then printf '\n'; say "The server was not ready after $((WAIT / 60)) minutes. It is left running; see: $0 log"; return 1; fi
    [ -t 1 ] && printf '\rStarting the server... %s seconds ' "$s"
    sleep 1; s=$((s + 1))
  done
  [ -t 1 ] && printf '\n'
  say "Server running (process $p). Friends join with: $(addresses)"
}

stop() {
  local p api s=0
  p="$(pid)" || { say "The server is not running."; rm -f "$PIDFILE"; return 0; }
  api="$(port api_port 36000)"
  say "Stopping the server; it writes every save first."
  # the server's own stop, which it takes only from this machine; the signal does the same if that isn't answered
  if ! { exec 3<>"/dev/tcp/127.0.0.1/$api"; } 2>/dev/null; then kill -TERM "$p" 2>/dev/null
  else
    printf 'POST /psu/stop HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: 0\r\nConnection: close\r\n\r\n' >&3
    timeout 5 cat <&3 2>/dev/null | grep -q 'true' || kill -TERM "$p" 2>/dev/null
    exec 3>&- 3<&-
  fi
  while kill -0 "$p" 2>/dev/null; do
    if [ "$s" -ge "$STOP_WAIT" ]; then
      say "It is still at work after $STOP_WAIT seconds, so it is left running: closing it by force could lose saves. Look at: $0 log"
      return 1
    fi
    sleep 1; s=$((s + 1))
  done
  rm -f "$PIDFILE"
  say "Server stopped (every save written)."
}

status() {
  local p n ok=0
  if p="$(pid)"; then say "Server: running, process $p, for $(ps -o etime= -p "$p" 2>/dev/null | tr -d ' ')"; else say "Server: not running"; ok=3; fi
  for n in "api_port 36000 the launcher's service" "patch_port 11200 update check" "login_port 12020 login" "game_port 12061 game"; do
    set -- $n
    local name="$1" usual="$2"; shift 2
    n="$(port "$name" "$usual")"
    answers "$n" && say "  port $n ($*): answers" || say "  port $n ($*): closed"
  done
  say "Data folder: $DATA_DIR"
  say "Game folder: $GAME_DIR"
  return $ok
}

check() {
  local bad=0 data
  if command -v "$MONO" >/dev/null 2>&1; then say "ok       Mono: $("$MONO" --version | head -n 1)"; else say "MISSING  Mono (see: $0 start)"; bad=1; fi
  if [ -f "$EXE" ]; then say "ok       server program"; else say "MISSING  PSUServerLinux.exe beside this script"; bad=1; fi
  if mkdir -p "$DATA_DIR" 2>/dev/null && [ -w "$DATA_DIR" ]; then say "ok       data folder $DATA_DIR"; else say "MISSING  data folder can't be written: $DATA_DIR"; bad=1; fi
  if [ -d "$GAME_DIR/dev" ]; then say "ok       dev folder (NPCs, missions)"; else say "note     no dev folder in $GAME_DIR: the server uses what is built in"; fi
  data="$(find "$GAME_DIR" -name xf_PlyMotActDat.afs -not -path '*DLC*' 2>/dev/null | awk '{ print length($0) " " $0 }' | sort -n | head -n 1 | cut -d' ' -f2-)"
  if [ -n "$data" ]; then say "ok       game files $(dirname "$data")"; else say "note     no game files in $GAME_DIR: missions that need added maps are left out, and joining players get no files from here"; fi
  if answers 27017; then say "ok       MongoDB answers on this machine"; else say "note     no MongoDB on this machine: players are kept in json files"; fi
  return $bad
}

service() {
  local unit="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/psu-server.service"
  need
  mkdir -p "$(dirname "$unit")" || die "Can't make $(dirname "$unit")."
  cat > "$unit" <<UNIT
[Unit]
Description=PSU Private Server
After=network-online.target

[Service]
ExecStart="$HERE/psu-server.sh" run
KillMode=mixed
TimeoutStopSec=$STOP_WAIT
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
UNIT
  say "Written: $unit"
  say "Start it now and with every boot:"
  say "  systemctl --user daemon-reload"
  say "  systemctl --user enable --now psu-server"
  say "  sudo loginctl enable-linger $(id -un)      # so it runs while nobody is signed in"
  say "Then use systemctl --user start, stop and status psu-server."
}

run() { # in this terminal, until Ctrl+C; systemd uses it too
  local p
  need
  p="$(pid)" && die "The server is already running (process $p)."
  printf '%s\n' "$$" > "$PIDFILE"
  launch --console
}

case "${1:-help}" in
  start) start;;
  stop) stop;;
  restart) stop && start;;
  status) status;;
  run) run;;
  log) [ -f "$LOG" ] || die "No log yet: $LOG"; tail -n 40 -F "$LOG";;
  check) check;;
  service) service;;
  help|-h|--help)
    say "PSU Private Server for Linux
  ./psu-server.sh check     is everything here that it needs?
  ./psu-server.sh start     start it in the background and wait until it is ready
  ./psu-server.sh status    is it running, and do its ports answer?
  ./psu-server.sh log       follow its log (Ctrl+C ends only the view)
  ./psu-server.sh stop      write every save, then stop
  ./psu-server.sh restart   stop, then start
  ./psu-server.sh run       run it in this terminal until Ctrl+C
  ./psu-server.sh service   make it a systemd service that starts with the machine";;
  *) die "Unknown: $1. Try: $0 help";;
esac
