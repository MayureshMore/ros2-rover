#!/usr/bin/env bash
# Run a command in the dev image with this repo mounted at /ws.
#   docker/run.sh                            interactive shell
#   docker/run.sh docker/build_and_test.sh   build and test, as CI does
# ROVER_IMAGE picks another image (default ros2-rover:dev).
# ROVER_NET=host puts the container on the host's network, so ROS 2 nodes on
# other machines (the Pi) can reach it; it then also shares the host's IPC,
# because Fast DDS uses shared memory between containers on one host.
# ROVER_GUI=1 starts a desktop for RViz and Gazebo first (rover-desktop, see
# docker/desktop.sh); open http://localhost:6080/vnc.html on the host.
# ROVER_GUI_PORT changes the port.
# On a Linux host the container runs as you, not root, so build/, install/ and
# log/ in the clone stay yours. ROVER_AS_ROOT=1 runs it as root instead (for
# apt install while experimenting).
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
image="${ROVER_IMAGE:-ros2-rover:dev}"
flags=()
if [ -t 0 ] && [ -t 1 ]; then
  flags+=(-it)
fi
case "${ROVER_AS_ROOT:-0}" in
  0 | 1) ;;
  *)
    echo "run.sh: ROVER_AS_ROOT must be 0 or 1, not '${ROVER_AS_ROOT}'" >&2
    exit 2
    ;;
esac
# Docker Desktop and colima on macOS already give files written to the mount
# to the host user, and rootless Docker maps the container's root to you, so
# both keep root. The image has no home for your user ID, so HOME is /tmp.
if [ "$(uname -s)" = Linux ] && [ "$(id -u)" != 0 ] && [ "${ROVER_AS_ROOT:-0}" = 0 ] &&
  ! docker info --format '{{.SecurityOptions}}' 2>/dev/null | grep -q rootless; then
  flags+=(--user "$(id -u):$(id -g)" -e HOME=/tmp)
fi
case "${ROVER_NET:-}" in
  '') ;;
  host) flags+=(--net=host --ipc=host) ;;
  *)
    echo "run.sh: ROVER_NET must be empty or host, not '${ROVER_NET}'" >&2
    exit 2
    ;;
esac
desktop=()
case "${ROVER_GUI:-}" in
  '' | 0) ;;
  1)
    port="${ROVER_GUI_PORT:-6080}"
    if ! [[ "${port}" =~ ^[0-9]+$ ]]; then
      echo "run.sh: ROVER_GUI_PORT must be a number, not '${port}'" >&2
      exit 2
    fi
    flags+=(-e "ROVER_GUI_PORT=${port}")
    # The desktop has no password, so it is reachable from this machine only.
    if [ "${ROVER_NET:-}" = host ]; then
      flags+=(-e ROVER_GUI_LISTEN=127.0.0.1)
    else
      flags+=(-p "127.0.0.1:${port}:${port}")
    fi
    desktop=(rover-desktop)
    ;;
  *)
    echo "run.sh: ROVER_GUI must be empty, 0 or 1, not '${ROVER_GUI}'" >&2
    exit 2
    ;;
esac
# The ${arr[@]+...} form keeps an empty array safe under set -u on bash 3.2 (macOS).
exec docker run --rm ${flags[@]+"${flags[@]}"} \
  -v "${repo}:/ws" -w /ws "${image}" ${desktop[@]+"${desktop[@]}"} "${@:-bash}"
