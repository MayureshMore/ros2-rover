#!/usr/bin/env bash
# Run the Wi-Fi link test (plan task MM-6, protocol in docs/plan.md section 6)
# from the laptop: for each RMW, message and run, start rtt_echo on the Pi
# over SSH, run rtt_probe here, then stop the echo. Each run writes
# results/network/<run_id>.csv and .json.
#
#   scripts/network/wifi_runs.sh --pi USER@HOST --driver MM [options]
#
#   --pi TARGET        SSH target of the Pi, or "local" to run both ends on
#                      this machine (to check the script, not a Wi-Fi result)
#   --driver X         initials of who runs it (required)
#   --runs N           runs per RMW and message (default 3)
#   --duration S       seconds per run (default 300)
#   --rmw "A B"        RMWs (default "rmw_fastrtps_cpp rmw_cyclonedds_cpp")
#   --msg "A B"        messages (default "twist scan")
#   --reliability R    reliable or best_effort for every message; default per
#                      message: twist reliable (like /cmd_vel), scan
#                      best_effort (like /scan's subscribers)
#   --notes TEXT       free text for the .json files
#   --output-dir DIR   default results/network (relative to the repo)
#   --pi-image IMAGE   image on the Pi (default ros2-rover:robot)
#   --laptop-iface IF  network interface Cyclone DDS uses here, e.g. col0 for
#   --pi-iface IF      colima bridged; and on the Pi, e.g. wlan0. Cyclone
#                      uses one interface and picks it arbitrarily when there
#                      are several (a VM's NAT interface, docker0), so name
#                      it on both ends. Fast DDS uses all interfaces.
#   --dry-run          print the commands instead of running them
#
# Rates follow the protocol: twist at 50 Hz, scan at 10 Hz. The DDS settings
# ROS_DOMAIN_ID, ROS_AUTOMATIC_DISCOVERY_RANGE and ROS_STATIC_PEERS come from
# .env (the environment wins) and go to both ends. The laptop needs the
# workspace built (docker/run.sh colcon build) and must be on the Pi's
# network: on macOS, Docker's VM is not, unless colima runs bridged.
set -euo pipefail

repo="$(cd "$(dirname "$0")/../.." && pwd)"
cd "${repo}"

usage() {
  sed -n '2,/^set -euo/p' "$0" | sed '$d; s/^# \{0,1\}//' >&2
  exit 2
}

pi=''
driver=''
runs=3
duration=300
rmws='rmw_fastrtps_cpp rmw_cyclonedds_cpp'
msgs='twist scan'
reliability=''
notes=''
output_dir=results/network
pi_image=ros2-rover:robot
laptop_iface=''
pi_iface=''
dry_run=0
while [ $# -gt 0 ]; do
  case "$1" in
    --pi) pi="${2:?}"; shift 2 ;;
    --driver) driver="${2:?}"; shift 2 ;;
    --runs) runs="${2:?}"; shift 2 ;;
    --duration) duration="${2:?}"; shift 2 ;;
    --rmw) rmws="${2:?}"; shift 2 ;;
    --msg) msgs="${2:?}"; shift 2 ;;
    --reliability) reliability="${2:?}"; shift 2 ;;
    --notes) notes="${2:?}"; shift 2 ;;
    --output-dir) output_dir="${2:?}"; shift 2 ;;
    --pi-image) pi_image="${2:?}"; shift 2 ;;
    --laptop-iface) laptop_iface="${2:?}"; shift 2 ;;
    --pi-iface) pi_iface="${2:?}"; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    -h | --help) usage ;;
    *) echo "wifi_runs.sh: unknown option '$1'" >&2; usage ;;
  esac
done

die() {
  echo "wifi_runs.sh: $*" >&2
  exit 2
}
[ -n "${pi}" ] || die '--pi is required (USER@HOST, or local)'
[ -n "${driver}" ] || die '--driver is required (your initials)'
[[ "${runs}" =~ ^[1-9][0-9]*$ ]] || die "--runs must be a positive whole number, not '${runs}'"
[[ "${duration}" =~ ^[0-9]+(\.[0-9]+)?$ ]] || die "--duration must be a number, not '${duration}'"
# rtt_probe's duration_s is a double: 300 would arrive as an integer.
[[ "${duration}" == *.* ]] || duration="${duration}.0"
for rmw in ${rmws}; do
  case "${rmw}" in
    rmw_fastrtps_cpp | rmw_cyclonedds_cpp) ;;
    *) die "unknown RMW '${rmw}'" ;;
  esac
done
for msg in ${msgs}; do
  case "${msg}" in
    twist | scan) ;;
    *) die "--msg takes twist and scan, not '${msg}'" ;;
  esac
done
case "${reliability}" in
  '' | reliable | best_effort) ;;
  *) die "--reliability must be reliable or best_effort, not '${reliability}'" ;;
esac
case "${output_dir}" in
  /* | *..*) die '--output-dir must be a path inside the repo' ;;
esac
for iface in "${laptop_iface}" "${pi_iface}"; do
  [[ "${iface}" =~ ^[A-Za-z0-9_.-]*$ ]] || die "not an interface name: '${iface}'"
done

# Cyclone DDS config that pins one interface, or nothing when none is given.
cyclone_uri() {
  [ -n "$1" ] || return 0
  echo "<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"$1\"/></Interfaces></General></Domain></CycloneDDS>"
}

# DDS settings from .env, without running it as a script; the environment wins.
dds_vars=(ROS_DOMAIN_ID ROS_AUTOMATIC_DISCOVERY_RANGE ROS_STATIC_PEERS)
if [ -f .env ]; then
  while IFS= read -r line || [ -n "${line}" ]; do
    [[ "${line}" =~ ^[[:space:]]*(ROS_DOMAIN_ID|ROS_AUTOMATIC_DISCOVERY_RANGE|ROS_STATIC_PEERS)=(.*)$ ]] || continue
    key="${BASH_REMATCH[1]}"
    value="${BASH_REMATCH[2]}"
    value="${value#\"}"
    value="${value%\"}"
    if [ -z "${!key+x}" ] && [ -n "${value}" ]; then
      export "${key}=${value}"
    fi
  done <.env
fi
dds_env=()
for var in "${dds_vars[@]}"; do
  if [ -n "${!var:-}" ]; then
    dds_env+=("${var}=${!var}")
  fi
done

if [ "${dry_run}" -eq 0 ] && ! [ -d install/rover_network ]; then
  die 'build the workspace first: docker/run.sh colcon build --base-paths src'
fi

# The probe records the commit. In a git worktree its container can't read
# the clone's metadata, so pass the commit in as ROVER_COMMIT, which the probe
# falls back to. Same rule as the probe: only changes to tracked files make
# it -dirty, so results written by earlier runs don't.
commit="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
if [ "${commit}" != unknown ] && [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  commit+=-dirty
fi

# Run a command (given as words) on the Pi, or here for --pi local.
on_pi() {
  local cmd
  cmd="$(printf '%q ' "$@")"
  if [ "${dry_run}" -eq 1 ]; then
    echo "[pi] ${cmd}" >&2
  elif [ "${pi}" = local ]; then
    bash -c "${cmd}"
  else
    ssh -o BatchMode=yes "${pi}" "${cmd}"
  fi
}
here() {
  if [ "${dry_run}" -eq 1 ]; then
    echo "[laptop] $(printf '%q ' "$@")" >&2
  else
    "$@"
  fi
}

echo_name=rover-rtt-echo
stop_echo() { on_pi docker rm -f "${echo_name}" >/dev/null 2>&1 || true; }
trap stop_echo EXIT

if [ "${pi}" != local ] && [ "${dry_run}" -eq 0 ]; then
  on_pi docker image inspect "${pi_image}" >/dev/null ||
    die "no ${pi_image} on ${pi}; run scripts/pi/setup.sh there first"
fi

total=0
for rmw in ${rmws}; do
  for msg in ${msgs}; do
    case "${msg}" in
      twist) rate_hz=50.0 default_reliability=reliable ;;
      scan) rate_hz=10.0 default_reliability=best_effort ;;
    esac
    rel="${reliability:-${default_reliability}}"
    for run in $(seq 1 "${runs}"); do
      total=$((total + 1))
      echo "== ${rmw} ${msg} (${rel}, ${rate_hz} Hz) run ${run}/${runs}"
      env_args=(-e "RMW_IMPLEMENTATION=${rmw}")
      for kv in ${dds_env[@]+"${dds_env[@]}"}; do
        env_args+=(-e "${kv}")
      done
      here_env=()
      if [ "${rmw}" = rmw_cyclonedds_cpp ]; then
        [ -z "${pi_iface}" ] || env_args+=(-e "CYCLONEDDS_URI=$(cyclone_uri "${pi_iface}")")
        [ -z "${laptop_iface}" ] || here_env+=("CYCLONEDDS_URI=$(cyclone_uri "${laptop_iface}")")
      fi
      stop_echo
      on_pi docker run -d --rm --name "${echo_name}" --net=host --ipc=host \
        "${env_args[@]}" "${pi_image}" \
        ros2 run rover_network rtt_echo --ros-args -p "msg:=${msg}" -p "reliability:=${rel}" \
        >/dev/null
      probe_args=(
        -p "msg:=${msg}" -p "rate_hz:=${rate_hz}" -p "duration_s:=${duration}"
        -p "reliability:=${rel}" -p "run:=${run}" -p "driver:=${driver}"
        -p "output_dir:=/ws/${output_dir}"
      )
      if [ -n "${notes}" ]; then
        probe_args+=(-p "notes:=${notes}")
      fi
      # A failed run stops the series: it usually means the two ends can't
      # see each other, and every later run would fail the same way.
      if ! here env ROVER_NET=host docker/run.sh \
        env "RMW_IMPLEMENTATION=${rmw}" "ROVER_COMMIT=${commit}" \
        ${dds_env[@]+"${dds_env[@]}"} ${here_env[@]+"${here_env[@]}"} \
        ros2 run rover_network rtt_probe --ros-args "${probe_args[@]}"; then
        die "rtt_probe failed (${rmw} ${msg} run ${run}); stopped after $((total - 1)) runs"
      fi
      stop_echo
    done
  done
done
echo "done: ${total} runs in ${output_dir}/"
