#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
source /opt/ros/humble/setup.bash
source install/setup.bash
export GZ_SIM_SYSTEM_PLUGIN_PATH="${AP_PLUGIN_DIR:-$PWD/3rdparty/ardupilot_gazebo/build}:${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
exec ros2 launch rover_arm lab.launch.py "$@"
