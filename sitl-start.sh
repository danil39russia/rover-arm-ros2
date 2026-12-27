#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$root/sitl"
cd "$root/sitl"
bin=${ARDUROVER:-"$root/3rdparty/ardupilot/build/sitl/bin/ardurover"}
if [[ ! -x "$bin" ]]; then
    echo "Build Rover first or export ARDUROVER pointing to the SITL binary." >&2
    exit 1
fi
command -v mavproxy.py >/dev/null
"$bin" --model JSON --defaults "$root/wildthumper.parm" --home 47.397742,8.545594,488,90 --speedup 1 "$@" >rover.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$pid" || { cat rover.log; exit 1; }
mavproxy.py --master=tcp:127.0.0.1:5760 --out=udp:127.0.0.1:14550
