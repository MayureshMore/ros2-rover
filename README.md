# ros2-rover

A differential-drive rover on ROS 2 Jazzy: an ESP32 runs the motor PID over
micro-ROS, a Raspberry Pi 5 runs wheel odometry, slam_toolbox mapping and Nav2,
and the same stack runs in Gazebo Harmonic. Team of 3; see
[`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) for who owns what.

Status: setup. Weekly status is in [`docs/STATUS.md`](docs/STATUS.md) and
design decisions in [`docs/decisions.md`](docs/decisions.md).

## Workstreams

| Workstream | Owner |
|---|---|
| Networking: ROS 2/DDS over Wi-Fi, micro-ROS agent link, link-drop handling, remote access and monitoring, CI and Docker | Mayuresh More (MM) |
| URDF, Gazebo simulation, slam_toolbox and Nav2 configuration and tuning | Zeel Patel (ZP) |
| Hardware build, wiring, ESP32 firmware and PID, odometry drift tests (lead) | Shradha Pujari (SP) |

Each owner writes their own section below as the work lands.

## Development

Everything builds inside Docker, so laptops, CI and the Pi share one ROS 2
Jazzy environment. On macOS, Docker Desktop or colima both work.

```bash
docker build --target dev -t ros2-rover:dev .   # Jazzy, Nav2, Gazebo Harmonic
docker/run.sh                                   # shell in /ws, repo mounted
docker/run.sh docker/build_and_test.sh          # colcon build and test, as CI
```

ROS packages live in `src/`. The image installs their dependencies with
rosdep when it is built, so rebuild it after changing any `package.xml`. The
`robot` target is the image for the Raspberry Pi: no Gazebo, and the
workspace already built.

```bash
docker build --target robot -t ros2-rover:robot .
```

RViz and the Gazebo window run in a desktop inside the container, which a
browser shows, so no X server is needed on the host (macOS included):

```bash
ROVER_GUI=1 docker/run.sh   # then open http://localhost:6080/vnc.html
docker/test_desktop.sh      # checks the desktop page and its OpenGL
```

Start RViz or Gazebo from that shell, or from a terminal on the desktop
(right-click it). OpenGL runs on the CPU, so heavy scenes are slow. The page
is reachable from this machine only. With `ROVER_NET=host` on a Linux laptop,
the VNC server behind it also listens on the laptop's own `127.0.0.1:5901`,
with no password, so other user accounts on that laptop could connect. That's
fine on a personal laptop; on a shared machine, leave `ROVER_NET` unset while
using the desktop.

On a Linux host, `docker/run.sh` runs the container as you rather than root,
so `build/`, `install/` and `log/` stay yours (`ROVER_AS_ROOT=1` for root).

The ESP32 talks to ROS 2 through the micro-ROS agent, which runs in its own
container (the official image, pinned in `docker/agent.sh`). On the Pi or a
Linux laptop:

```bash
docker/agent.sh serial /dev/ttyUSB0   # ESP32 on USB at 460800 baud; add a rate to change it
docker/agent.sh udp                   # ESP32 on Wi-Fi, UDP port 8888
```

The baud rate and port must match the firmware. The ESP32's topics then show
up in `ros2 topic list` on that machine, for example inside `docker/run.sh`.
To test the agent without an ESP32 (macOS works too):

```bash
docker/test_agent.sh   # micro-ROS demo client through the agent, both directions
```

### Raspberry Pi

1. Flash Ubuntu Server 24.04 LTS (64-bit) or Raspberry Pi OS (64-bit,
   Debian 13) with Raspberry Pi Imager. In its OS customisation settings, set
   the user, an SSH public key and the Wi-Fi network. ROS 2 runs in the
   `robot` image either way, so the Pi's own OS only needs Docker.
2. Boot the Pi, SSH in, clone this repo, and in the clone run:

```bash
cp .env.example .env       # set ROVER_HOSTNAME; USB IDs once the devices are plugged in
scripts/pi/usb_ids.sh      # prints the USB IDs of the ESP32 and the lidar
sudo scripts/pi/setup.sh   # safe to run again after changing .env
```

The script sets the hostname (the Pi is then reachable as
`<hostname>.local`), turns on SSH and NTP time sync, installs Docker, gives
the ESP32 and the lidar fixed device names (`/dev/esp32`, `/dev/rplidar`)
from their USB IDs, builds the `robot` image and checks it with
`ros2 doctor`.

It also installs the micro-ROS agent as the service `rover-microros-agent`.
Over serial (the default once `ROVER_ESP32_USB_ID` is set) it starts when the
ESP32 is plugged in and stops when it is unplugged; with `ROVER_AGENT=udp` it
starts at boot. `journalctl -u rover-microros-agent` shows its log.

### Wi-Fi round-trip test

`rover_network` measures message loss and round-trip time between two
machines over DDS (plan task MM-6; the protocol is in `docs/plan.md`
section 6). The echo runs on the Pi, the probe on the laptop, both with the
same `msg` (`twist` or `scan`).

On the Pi, where the `robot` image has the workspace built in:

```bash
docker run --rm --net=host --ipc=host ros2-rover:robot \
  ros2 run rover_network rtt_echo --ros-args -p msg:=twist
```

On the laptop, inside `ROVER_NET=host docker/run.sh`, after
`colcon build --base-paths src` and `source install/setup.bash`:

```bash
ros2 run rover_network rtt_probe --ros-args -p msg:=twist -p rate_hz:=50.0 \
  -p duration_s:=300.0 -p run:=1 -p driver:=MM
```

The probe writes `results/network/<run_id>.csv` and `.json`. It times each
message on its own clock, so the two clocks need not agree, and a message
that never comes back counts as lost. Commit before a real run: the `.json`
records the commit, marked `-dirty` if tracked files had uncommitted changes.

`scripts/network/wifi_runs.sh` runs the whole protocol from the laptop:
both RMWs, `twist` at 50 Hz (reliable) and `scan` at 10 Hz (best effort),
3 runs of 5 minutes each, so about an hour. It starts the echo on the Pi
over SSH, in the robot image with the same RMW, for each run. DDS settings
(`ROS_DOMAIN_ID`, `ROS_AUTOMATIC_DISCOVERY_RANGE`, `ROS_STATIC_PEERS`) come
from `.env` and go to both ends.

```bash
docker/run.sh colcon build --base-paths src          # once
scripts/network/wifi_runs.sh --pi <user>@rover.local --driver MM --notes "home Wi-Fi, 3 m"
scripts/network/wifi_runs.sh --pi local --driver MM --runs 1 --duration 5 --dry-run   # see the commands
```

On macOS, Docker's VM is not on the Wi-Fi network by default, so the probe
cannot reach the Pi from there. A second colima profile bridged onto the
Wi-Fi works; it needs `brew install socket_vmnet` and asks for sudo once.
Copy the dev image into it and point the script at it:

```bash
colima start -p rover-net --network-address --network-mode bridged --network-interface en0
docker --context colima save ros2-rover:dev | docker --context colima-rover-net load
DOCKER_CONTEXT=colima-rover-net scripts/network/wifi_runs.sh --pi <user>@rover.local --driver MM \
  --laptop-iface col0 --pi-iface wlan0
```

Name the interfaces on both ends: Cyclone DDS uses one interface and picks
it arbitrarily when there are several (the VM's NAT `eth0`, `docker0`). If
the Pi runs a firewall, it must let UDP in from the laptop (here, the VM's
address on the Wi-Fi).

### Bringing up the stack

One command starts everything (plan task MM-7). In sim, in `rover-desktop`
(or with `headless:=true monitor:=false` and no display):

```bash
ros2 launch rover_bringup sim.launch.py   # Gazebo, base controller, twist_mux, slam_toolbox, RViz
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=cmd_vel/teleop
```

On the Pi, in the robot image:

```bash
docker run --rm -it --net=host --ipc=host ros2-rover:robot \
  ros2 launch rover_bringup robot.launch.py   # mode:=none for no mapping
```

`robot.launch.py` starts robot_state_publisher, the base controller,
twist_mux with the link monitor and, in `mode:=mapping` (the default),
slam_toolbox. The micro-ROS agent is a systemd service on the Pi, so it is
not in the launch file. The lidar driver and Nav2's navigation mode join
when ZP-7 and ZP-5 add them. Until ZP's packages are merged, both launch
files need their branches (#6, #8, #9, #10) in the workspace.

In sim, `/cmd_vel` reaches Gazebo through `sim_cmd_vel`, which sends zeros
once `/cmd_vel` is 0.5 s old, as the base controller does on the rover.
Gazebo's DiffDrive keeps the last command forever, so without it neither a
twist_mux lock nor a teleop that stops would stop the sim rover.

### Link-drop safety

Every velocity source publishes to its own topic (`cmd_vel/teleop`,
`cmd_vel/nav`), and twist_mux forwards the highest-priority one to
`/cmd_vel` (plan task MM-8). Two locks block everything:

- `/e_stop` (`std_msgs/Bool`): publish `true` to stop, `false` to release.
- `/link_lock`: `rover_network`'s `link_monitor` sets it while the ESP32's
  `/wheel_states` is more than 0.5 s old, and keeps it set for 1 s after
  messages come back. It publishes at 10 Hz, and twist_mux locks if that
  stops for 0.5 s, so a crashed monitor also stops the rover. The link
  state is on `/diagnostics`.

```bash
ros2 launch rover_bringup twist_mux.launch.py   # use_sim_time:=true in sim
ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"
```

### Watching the rover from the laptop

`monitor.launch.py` opens RViz with `monitor.rviz` and `rqt_robot_monitor`
on the laptop, for example inside `rover-desktop`. RViz shows the map,
scan, odometry, robot model, TF and Nav2's global plan, and has the
initial-pose and goal tools. `rqt_robot_monitor` shows `/diagnostics`
grouped by `diagnostic_aggregator`, which also runs on the laptop: the ESP32
link from the link monitor, twist_mux, and everything else under "Other".
Everything arrives over DDS, so the view shows what the Wi-Fi delivers.

```bash
ros2 launch rover_bringup monitor.launch.py            # rviz:=false or robot_monitor:=false to skip one
```

### Recording and CPU load

`record_bag` records every topic in plan section 7.2 (plus `/map`, `/tf`
and `/link_lock`) to an MCAP bag named `rosbag2_<date>_<time>[_label]`,
which git ignores. Record on the Pi when you can: a bag recorded on the
laptop also records whatever the Wi-Fi drops. Arguments after `--` go to
`ros2 bag record`.

```bash
ros2 run rover_network record_bag --label drift-ccw-1 -- --max-bag-duration 60
```

`cpu_load` samples CPU and memory of the rover's processes (slam_toolbox,
Nav2, the base controller, twist_mux and others) once a second, and writes
`results/pi_cpu/<run_id>.csv` and `.json` with a mean, p95 and max per
process. This is the Pi CPU check for the laptop fallback (plan decision 7).
Run it on the Pi with the stack running, in the robot image with
`--pid=host` so it sees every process. From the clone on the Pi, mounting
`results/` so the files land in the clone:

```bash
mkdir -p results
docker run --rm --pid=host --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD/results:/ws/results" ros2-rover:robot \
  ros2 run rover_network cpu_load --duration 300 --driver MM --notes "SLAM and Nav2"
```

Lint and secret checks run on every commit through pre-commit:

```bash
pip install pre-commit   # once per machine
pre-commit install       # once per clone
pre-commit run --all-files
```

## Results

Generated from `results/` by scripts; nothing here is typed in by hand.
TODO(measure).

## What failed and how I fixed it

Each owner adds entries for their workstream.
