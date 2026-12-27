#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
name=rover-arm-demo
case "${1:-sim}" in
 sim)
    exec podman run --rm --name "$name" --network host \
      -v "$PWD:/source:ro" -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
      -e DISPLAY="${DISPLAY:-:0}" -e LIBGL_ALWAYS_SOFTWARE=1 \
      -e AP_PLUGIN_DIR=/plugin -e ARDUROVER=/usr/local/bin/ardurover \
      localhost/rover-humble:lab bash -ec '
        mkdir /demo && cd /demo
        cp -r /source/src /source/*.sh /source/*.parm .
        chmod +x *.sh
        colcon build
        exec ./start.sh'
    ;;
 sitl) exec podman exec -it -e ARDUROVER=/usr/local/bin/ardurover -w /demo "$name" ./sitl-start.sh ;;
 demo|check) exec podman exec -it -w /demo "$name" bash -c "source install/setup.bash && ros2 run rover_arm $1" ;;
 stop) exec podman stop --signal SIGINT -t 8 "$name" ;;
 *) echo "Use sim, sitl, demo, check or stop"; exit 1 ;;
esac
