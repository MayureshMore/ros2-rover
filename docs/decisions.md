# Decisions

Dated entries for every design or evaluation decision. The lead (SP) owns this
file. An entry marked **Proposed** becomes **Accepted** when the lead merges
the PR that adds it, or is changed in that PR's review.

## 2026-11-29: Project scope is the cut-down version

**Accepted** (team kickoff). P3 covers URDF, Gazebo simulation, ESP32 motor
control, wheel odometry, slam_toolbox, Nav2 and CI. Face recognition and line
following are out of scope.

## 2026-11-29: ROS 2 Jazzy, Ubuntu 24.04, Gazebo Harmonic

**Proposed** by MM. Jazzy is the current ROS 2 LTS release and targets Ubuntu
24.04, which runs on the Raspberry Pi 5. Gazebo Harmonic is the Gazebo release
paired with Jazzy (`ros_gz` packages from apt). Everyone develops in the same
`ros:jazzy` based image so laptop, CI and Pi match.

## 2026-11-29: Repository layout

**Proposed** by MM. The repo root is the colcon workspace: ROS packages live
under `src/`, the ESP32 PlatformIO project under `firmware/` (outside `src/`,
so colcon never crawls the micro-ROS sources PlatformIO downloads). Build with
`colcon build --base-paths src`. Package names and owners are in
`.github/CODEOWNERS`.

## 2026-11-29: Linting, formatting and secret scanning

**Proposed** by MM (CI owner). pre-commit runs on every commit and in CI:
- Python: ruff for lint and format, in ROS 2 style (single quotes, 99
  columns). Packages do not add the `ament_flake8`, `ament_pep257` or
  `ament_copyright` tests that `ros2 pkg create` generates; delete them, so
  two linters never disagree.
- C and C++ (firmware): clang-format, Google style with 100 columns.
- Secrets: gitleaks on staged changes locally, and on the full git history
  in CI.
- Basic hygiene hooks: trailing whitespace, final newline, YAML and XML
  syntax, merge markers, private keys, files over 1 MB.

## 2026-11-30: Docker image

**Proposed** by MM (plan task MM-2). One `Dockerfile` with two targets, both
on `ros:jazzy-ros-base`:
- `robot`: Nav2, slam_toolbox, twist_mux, teleop, robot_state_publisher,
  xacro, the RPLIDAR driver and Cyclone DDS, plus this workspace built. This
  is what runs on the Pi. Packages listed in `SIM_ONLY_PACKAGES` (default
  `rover_gazebo`) are neither installed nor built here.
- `dev`: the robot packages plus Gazebo Harmonic (`ros_gz`), `nav2_bringup`
  and RViz; the repo is mounted at `/ws`. Laptops and CI use it.

Package dependencies come from each `package.xml` through rosdep at build
time. A stage copies only the `package.xml` files, so the rosdep layer is
rebuilt only when dependencies change. apt packages are not version-pinned
because the ROS apt repo keeps only the latest version of each package.

CI builds both images natively on GitHub's amd64 and arm64 runners (arm64
matches the Pi; arm64 runners are free for public repos), caches layers in
the GitHub Actions cache, and runs `docker/build_and_test.sh` inside `dev`.

## 2026-11-30: micro-ROS agent

**Proposed** by MM (plan task MM-4). The agent runs from the official
`microros/micro-ros-agent:jazzy` image, pinned by digest, started with
`docker/agent.sh serial DEVICE [BAUD]` or `docker/agent.sh udp [PORT]`.
Why not in our image: `micro_ros_agent` is not in the Jazzy apt repo, so it
would need a source build with micro_ros_setup in every image build; the
official image is published for amd64 and arm64. To update the agent, change
the digest in `docker/agent.sh` and run `docker/test_agent.sh`.

- The container uses the host network: the ESP32 reaches the agent at the
  host's address, and the agent talks DDS with ROS 2 nodes on that host,
  including ones in other containers.
- Baud rate and UDP port must match the firmware; L-1 settles them. The UDP
  default is 8888. `docker/agent.sh` defaults to 460800 baud, the rate L-1
  fixes for the USB link (changed on 2026-12-01; the agent's own default is
  115200, which the script used before).
- Linux hosts only (the Pi or a Linux laptop). On macOS, Docker runs
  containers in a Linux VM: USB serial is not passed through, and with the
  host network the agent listens on the VM's network, not the Mac's. Not
  tested with a real ESP32 there. `docker/test_agent.sh` works on macOS.
- `docker/test_agent.sh` checks the agent with micro-ROS's `ping_pong` demo
  built for Linux (`docker/agent-test/`): pings reach ROS 2, a ping from
  ROS 2 gets an answer, and nothing arrives once the agent stops.
- Found while testing, for MM-6: two ROS 2 containers that both use
  `--net=host` exchange no data unless they also share IPC (`--ipc=host`),
  because Fast DDS uses shared memory for peers on the same host. The agent
  image turns shared memory off for the agent, so this does not affect it.
  Containers on the default bridge network talk to each other and to the
  agent on the same machine.

## 2026-11-30: Raspberry Pi setup

**Proposed** by MM (plan task MM-3). The Pi runs Ubuntu Server 24.04 and
the `robot` image. `scripts/pi/setup.sh`, run once on a fresh install,
does the rest, and is safe to run again:
- Docker from Ubuntu's own packages (`docker.io`, `docker-buildx`), so no
  extra apt repository or key.
- Hostname from `.env`. cloud-init on Ubuntu's Pi images would restore the
  old name at boot, so the script tells it to keep the hostname. avahi
  makes the Pi reachable as `<hostname>.local`.
- Time sync with the stock systemd-timesyncd; `ROVER_NTP_SERVER` can point
  it at the laptop when the rover has no internet. ROS 2 compares
  timestamps across machines, and the Pi 5 has no RTC battery by default.
- Fixed device names `/dev/esp32` and `/dev/rplidar` from USB IDs in
  `.env`, because `/dev/ttyUSB*` numbers depend on plug-in order. The rules
  tag both devices for systemd, so services can follow them.
- It ends by building the `robot` image and running `ros2 doctor` in it.
- The micro-ROS agent runs as the systemd service `rover-microros-agent`
  (plan task MM-4), which calls `docker/agent.sh`. Over serial it is tied
  to the `/dev/esp32` device unit: it starts when the ESP32 is plugged in
  and stops when it is unplugged, so the container never keeps a device
  that has gone. With `ROVER_AGENT=udp` it starts at boot. It restarts the
  agent whenever it exits.

Tested in an Ubuntu 24.04 arm64 VM (Lima), not yet on a Pi: a fresh run,
a second run, a reboot (the hostname stays), and rejection of a bad
hostname or USB ID before anything changes. Agent service: in UDP mode it
runs, listens on 8888 and starts again after a reboot; in serial mode, with
a test udev rule that names one of the VM's serial ports `/dev/esp32`, udev
add and remove events start and stop it. Not tested with a real ESP32.

## 2026-12-01: Raspberry Pi OS on the Pi as well as Ubuntu

**Proposed** by MM (plan task MM-3); SP to accept, since it widens
"ROS 2 Jazzy, Ubuntu 24.04". MM's Pi 5 (16 GB) already runs Raspberry Pi
OS (Debian 13, kernel 6.18) with other work on it, so MM chose to keep it
rather than re-flash. That works because ROS 2 runs only in the `robot`
image, which is Ubuntu 24.04 with Jazzy whatever the host is. The host
needs Docker, udev, systemd and NTP, and Debian 13 has the same packages
`setup.sh` installs (`docker.io` 26.1, `docker-buildx` 0.13, avahi,
OpenSSH). One difference: Debian 13 ships the `docker` command in
`docker-cli`, which `docker.io` only recommends, so `setup.sh` adds it when
the command is missing. `setup.sh` now accepts Ubuntu 24.04 or Debian 13. On Raspberry
Pi OS, sshd runs through `ssh.service` rather than `ssh.socket`, and cloud-
init is present too, so the hostname step works the same way. Wi-Fi power
saving, which can add latency spikes, was already off on this Pi
(`iw dev wlan0 get power_save`).

## 2026-12-01: Wi-Fi test runs and DDS discovery settings

**Proposed** by MM (plan task MM-6).
- **Runner:** `scripts/network/wifi_runs.sh` runs the plan section 6
  protocol from the laptop. For each RMW (Fast DDS, Cyclone DDS), message
  and run, it starts `rtt_echo` on the Pi over SSH (robot image, host
  network, same RMW), runs `rtt_probe` on the laptop, and stops the echo.
  That is 2 RMWs x 2 messages x 3 runs x 5 minutes, about an hour. A failed
  run stops the series, because it usually means the two ends can't see
  each other.
- **QoS per message**, as proposed in "Wi-Fi round-trip test tool": `twist`
  reliable at 50 Hz, `scan` best_effort at 10 Hz. `--reliability` overrides
  both, for a run that shows raw loss.
- **Discovery** uses Jazzy's settings rather than per-RMW XML files, so one
  set of variables covers both RMWs: `ROS_AUTOMATIC_DISCOVERY_RANGE`
  (default `SUBNET`, multicast) and, on a network that blocks multicast,
  `ROS_STATIC_PEERS` with the laptop's and the Pi's addresses. Checked on
  one machine: with `OFF`, neither Fast DDS nor Cyclone DDS found the echo
  within 30 s; with the default and with `LOCALHOST`, both did.
- **`ROS_DOMAIN_ID`:** a fixed value other than 0 (the default everyone
  starts with), so other ROS 2 users on the same Wi-Fi don't mix with the
  rover. Any value from 1 to 101 works; each of us sets the same one in
  `.env`. The team picks it at the next sync.
- **RMW choice:** made from the `results/network/` runs, in a new entry once
  they exist. TODO(measure).

## 2026-12-06: Wi-Fi link results, and the RMW

**Proposed** by MM (plan task MM-6); SP to accept, since it settles plan
decision 6. The plan section 6 protocol ran once, 12 runs of 5 minutes, all
in `results/network/` (commit 11496cc).
- **Setup:** MM's Mac on Wi-Fi (6 GHz) through a colima VM bridged onto it,
  and MM's Pi 5 on the same router (5 GHz, power saving off), in the robot
  image built by `setup.sh`. The distance was not recorded. `ROS_DOMAIN_ID`
  0 and default discovery; Cyclone DDS was told the interface on each end
  (below).
- **Results** (per RMW and message, 3 runs each; round trips, ranges over
  the runs):

  | RMW | Message, QoS | Lost | p50 (ms) | p95 (ms) |
  |---|---|---|---|---|
  | Fast DDS | twist 50 Hz, reliable | 56 of 44,975 (0.12%) | 5.9-6.2 | 13.8-15.2 |
  | Cyclone DDS | twist 50 Hz, reliable | 2 of 44,980 (0.004%) | 5.7-6.0 | 14.0-34.4 |
  | Fast DDS | scan 10 Hz, best effort | 71 of 8,997 (0.79%) | 14.1-14.7 | 23.4-25.4 |
  | Cyclone DDS | scan 10 Hz, best effort | 82 of 8,997 (0.91%) | 12.7-13.0 | 20.9-32.1 |

- **What it shows:** for `twist` (like `/cmd_vel`) both have the same
  median, about 6 ms. Fast DDS lost 54 of its 56 in one run, although the
  QoS is reliable. A likely cause, not confirmed: with keep-last 10 at
  50 Hz, a stall over 200 ms lets the writer overwrite samples that were
  never acknowledged. For `scan` both lose about 0.8-0.9%, which is the
  Wi-Fi itself with best effort, and Cyclone's median is 1.5 ms lower.
- **Proposal: keep Fast DDS.** The differences are small for what the
  rover sends: a lost `/cmd_vel` is replaced 20 ms later, and the scans
  lose the same with either. Cyclone DDS costs more to run here. It uses
  one interface and picks it arbitrarily when a machine has several (the
  Pi has `docker0`, the VM had its NAT interface), so every machine needs
  a `CYCLONEDDS_URI` naming its interface. And the micro-ROS agent runs
  Fast DDS inside, so the ESP32's topics would cross vendors on the Pi,
  which isn't tested. If SP prefers Cyclone, check the agent with Cyclone
  nodes first (`docker/test_agent.sh` with the ROS side on Cyclone).
- **Limits:** one network, one evening, one distance, and the laptop end
  ran in a VM bridged through macOS. If the rover's room has a different
  network, run the series there again before SP-10.
- **Discovery:** with the firewall open and the interfaces right, both RMWs
  found each other with the default `ROS_AUTOMATIC_DISCOVERY_RANGE`
  (multicast), so `ROS_STATIC_PEERS` was not needed on this network. Two
  things blocked discovery first. MM's Pi runs ufw, which let in only SSH
  and a few TCP ports from MM's Mac, and DDS needs UDP from the other
  machine. `setup.sh` installs no firewall, but a Pi that has one needs a
  rule for the laptop. For the runs, a rule let UDP in from the VM's
  address, and it was removed afterwards. And Cyclone in the VM chose the
  NAT interface, which `wifi_runs.sh --laptop-iface/--pi-iface` now fixes.
- **`ROS_DOMAIN_ID`** is still to be picked at the sync (these runs used 0).

## 2026-12-01: Bringup launch files, and a stale-command stop in sim

**Proposed** by MM (plan task MM-7). `rover_bringup` has `sim.launch.py`
and `robot.launch.py`, each one command for the whole stack.
- **Composition:** both include the owners' launch files rather than copying
  their nodes: rover_gazebo's `gazebo.launch.py` (sim only), rover_base's
  `base_controller.launch.py`, `twist_mux.launch.py`, and rover_navigation's
  `slam.launch.py`. `robot.launch.py` starts robot_state_publisher itself,
  because Gazebo's launch file does that in sim.
- **Modes:** `mode:=mapping` (slam_toolbox, the default) or `mode:=none`.
  `navigation` (Nav2 on a saved map) is added when ZP-5's Nav2 launch file
  exists. A wrong value stops the launch (`choices`).
- **Not in robot.launch.py:** the micro-ROS agent, which is a systemd
  service on the Pi so it follows the ESP32's USB plug (MM-4); the lidar
  driver, which ZP-7 picks (the apt `rplidar_ros` 2.1.0 has no RPLIDAR C1
  launch file; Slamtec's `sllidar_ros2` lists the C1); and the laptop view.
- **Stale-command stop in sim:** Gazebo's DiffDrive has no command timeout
  (its only settings are velocity, acceleration and odometry rate) and
  keeps the last `/cmd_vel`. On the rover, the base controller zeros
  `/wheel_cmd` once `/cmd_vel` is 0.5 s old, so a twist_mux lock or a
  stopped teleop stops the wheels. In sim, both left the rover driving: an
  end-to-end check had it move 0.6 m in 3 s with `/e_stop` on.
  `sim.launch.py` therefore remaps the Gazebo bridge to `cmd_vel_sim` and
  runs `sim_cmd_vel`, which forwards `/cmd_vel` at 20 Hz and sends zeros
  after 0.5 s. With it, the same check measured no movement (0.000 m over
  2 to 3 s, after a 1.5 s settle) in both cases. Driving Gazebo from the base controller's `/wheel_cmd`
  instead would test the real stop path. That is ZP's call for the sim.
- **Dependencies:** `package.xml` lists ZP's four packages only after their
  PRs merge, since rosdep can't resolve them before then and the image
  build would fail. `rover_gazebo` then joins the robot image's
  `ROBOT_SKIP_KEYS`.

## 2026-12-01: Laptop monitoring with RViz and rqt_robot_monitor

**Proposed** by MM (plan task MM-9, laptop view). The plan left Foxglove
or RViz open.
- RViz (`rover_bringup/rviz/monitor.rviz`) and `rqt_robot_monitor` on the
  laptop, both reading the rover's topics over DDS. That means no extra
  server on the Pi, no account, and the same link that MM-6 measures.
  `rover-desktop` already runs both in a browser.
- `rqt_robot_monitor` reads `/diagnostics_agg`, so `diagnostic_aggregator`
  runs on the laptop with `config/diagnostics.yaml`. That puts the link
  monitor under "ESP32 link" and twist_mux under "Velocity commands".
- RViz's fixed frame is `odom`, which exists as soon as the base controller
  runs. Switch it to `map` when mapping.
- `rqt_robot_monitor` joins `ROBOT_SKIP_KEYS`, so the Pi image doesn't
  install it, like `rviz2`.
- Foxglove stays an option if DDS over Wi-Fi turns out too heavy for
  `/scan` and `/map` (MM-6 will tell). foxglove_bridge on the Pi would then
  send compressed data over one websocket.

## 2026-12-01: Bag recording and the Pi CPU check

**Proposed** by MM (plan task MM-9, tools only).
- `record_bag` records a fixed topic list, the section 7.2 topics plus
  `/map`, `/tf`, `/tf_static`, `/link_lock` and `/rosout`, as MCAP (the
  Jazzy default storage). Bags go to `rosbag2_*` folders, which
  `.gitignore` already covers. Bags never go in git; ones worth keeping go
  to Hugging Face like other data.
- `cpu_load` measures with psutil, so it needs no ROS graph. Its unit is
  percent of one core, so 400 means all four cores of a Pi 5 are busy, and
  processes and the whole system share one column. A process matches on
  its program path, not its whole command line, so `ros2 run` wrappers and
  shells that mention a node don't count as that node.
- New results area `results/pi_cpu/`, columns
  `t_s, name, pid, cpu_core_percent, rss_mb`. Plan section 7.4 and L-1
  need a row for it.
- What load counts as too much for the Pi is TODO(measure). The first
  run with slam_toolbox and Nav2 on the Pi decides it, together with SLAM's
  update rate.

## 2026-12-01: Link-drop handling: twist_mux locks and the link monitor

**Proposed** by MM (plan task MM-8, software part).
- twist_mux (`rover_bringup/config/twist_mux.yaml`, plain Twist with
  `use_stamped: false`) takes `cmd_vel/teleop` (priority 100) and
  `cmd_vel/nav` (priority 10), each dropped after 0.5 s without a message,
  the same as the rover's other 0.5 s stops.
- Two locks, both priority 255, so they block every source: `e_stop` for
  the operator (no timeout) and `link_lock` for the link monitor (0.5 s
  timeout).
- The link monitor (`rover_network/link_monitor`) locks while
  `/wheel_states` is older than `stale_timeout_s` (0.5 s), and for
  `recover_hold_s` (1.0 s) after it comes back, so a link that keeps
  dropping doesn't let commands through in between. It starts locked.
  Losing the agent, unplugging the ESP32 and a hung firmware all show up as
  stale `/wheel_states`. Laptop Wi-Fi off during teleop is covered by the
  teleop topic's 0.5 s timeout instead.
- The monitor publishes `link_lock` at 10 Hz even when nothing changes,
  and twist_mux locks once it hasn't heard from the monitor for 0.5 s
  (twist_mux 4.5.0 counts a lock with a timeout as locked when it expires,
  and at startup).
- A separate `link_lock` topic instead of plan section 7.2's shared
  `/e_stop`: with one topic, the monitor's 10 Hz `false` would overwrite an
  operator's `true`. L-1 needs a `/link_lock` row.
- When a lock is on, twist_mux drops commands but publishes nothing. The
  motors stop through the base controller's zeros after 0.5 s without
  `/cmd_vel`, and through the ESP32's own 0.5 s stop.
- 0.5 s and 1.0 s are starting values, not measurements. The link-drop
  trials (plan section 6) measure the time to stop on the rover, and these
  change if those trials need it.

## 2026-11-30: Wi-Fi round-trip test tool

**Proposed** by MM (plan task MM-6). `rover_network` has two nodes:
`rtt_probe` sends numbered messages on `rtt/ping` at a fixed rate, and
`rtt_echo` on the other machine sends each one back on `rtt/pong`.
- Round-trip times use the probe's monotonic clock only, so the two clocks
  need not agree. A message not back within `drain_s` (default 2 s) after
  the last send counts as lost.
- `twist` is `geometry_msgs/TwistStamped`: a Twist plus a header that
  carries the sequence number. Serialized, it is 68 to 76 bytes, depending
  on the sequence number's digits, against 52 for the bare `Twist` on
  `/cmd_vel` (measured with `rclpy.serialization`). So the `twist` results
  are for a slightly larger message than `/cmd_vel`, not exact `/cmd_vel`
  numbers. `scan` is `sensor_msgs/LaserScan` with `scan_points` ranges
  (2936 bytes at the default 720). The default of 720 is a placeholder until
  ZP-7 measures the real scan.
- QoS is reliable by default, or best_effort. With reliable QoS, DDS
  resends lost samples, so a bad link shows up as longer round trips more
  than as lost messages; best_effort shows the loss itself. Proposed for
  L-2: test each message with the QoS its real topic gets, `twist` reliable
  (like `/cmd_vel`) and `scan` best_effort (`/scan`'s subscribers use
  sensor-data QoS), so no extra runs are needed. The reliability is the
  last CSV column (appended, plan section 7.4) and part of the run ID.
- The commit in the `.json` is the clone's that the code runs from, found
  from the installed package rather than the current directory, so it is
  right wherever `ros2 run` starts. In the robot image, which has no clone,
  it is `ROVER_COMMIT`, which `scripts/pi/setup.sh` sets at build time.
- The probe starts only once the echo is connected both ways, so discovery
  time does not count as loss.
- Results follow plan section 7.4. The `.json` has the commit, date,
  driver, notes and all parameters; `config` is null because the
  parameters are given on the command line.

## 2026-11-30: The robot image installs no test or screen dependencies

**Proposed** by MM (follow-up to MM-2). The robot image runs rosdep with
only the build and run dependency types, and skips the keys in
`ROBOT_SKIP_KEYS` (`rviz2`, `joint_state_publisher`,
`joint_state_publisher_gui`), because the Pi has no screen. It builds the
workspace with `-DBUILD_TESTING=OFF`, since the test dependencies are not
there. Packages declare their dependencies as usual; nobody has to split
`package.xml` files for the Pi.
- Found while reviewing ZP-1: `rover_description` correctly lists RViz,
  joint_state_publisher and `liburdfdom-tools`. Without this change, all
  three would be installed on the Pi.
- The dev image starts from the same stage but then installs every
  dependency of every package, so laptops and CI keep RViz and the tests.
- A launch file that starts RViz cannot run on the Pi. Bringup on the Pi
  uses launch files without it.

## 2026-11-30: RViz and Gazebo windows from the dev container

**Proposed** by MM (follow-up to MM-2). Sessions run on MM's Mac, where
Docker runs in a VM with no display. The dev image now has a desktop that
any browser on the host shows: `rover-desktop` starts a VNC server
(TigerVNC), the openbox window manager and noVNC, then runs the command.
`ROVER_GUI=1 docker/run.sh` uses it; the page is
`http://localhost:6080/vnc.html`.
- Why not XQuartz: its OpenGL goes through indirect GLX, which is limited
  to OpenGL 2.1. Gazebo's renderer (ogre2) needs 3.3. Not tried here.
  Foxglove would show topics but not the Gazebo window.
- OpenGL runs on the CPU (Mesa llvmpipe, 4.5 core profile in the image). On
  MM's Mac, RViz and Gazebo's `shapes.sdf` world both render; Gazebo ran
  at about 76% of real time with the Docker VM at 4 CPUs and 6 GiB. That
  is one observation, not a benchmark; simulation work may need a bigger VM.
- The VNC server has no password and takes connections only from inside the
  container. noVNC is published on the host's 127.0.0.1 only; with
  `ROVER_NET=host` it listens on 127.0.0.1 itself. Nothing is reachable from
  the network.
- `docker/test_desktop.sh` checks that the page answers on 127.0.0.1 only
  and that the desktop has OpenGL 3.3 or newer.

## 2026-11-29: The pre-kickoff draft is reference only

**Accepted** by MM. Before the team kickoff, MM ran a session that drafted all
workstreams in one folder outside this repo (`ros2-rover-draft`, next to the
repo folder in `Robotics Projects/ROS 2 Rover/` on MM's machine). It is not
committed here. Owners build their own workstreams;
the draft may be read for ideas. Any file copied from it is committed with MM
as the author and listed under MM in `CONTRIBUTIONS.md`.

## 2026-11-29: The repo is public, at github.com/MayureshMore/ros2-rover

**Accepted** by MM. The repo sits on MM's personal account, like the other
team repos so far. It is public because branch protection on a free personal
account works only on public repos (a private team repo returned "Upgrade to
GitHub Pro or make this repository public"). ZP and SP are collaborators with
write access. Labels, milestones and branch protection are not set up yet;
MM decides when. Until then nobody pushes to `main` by hand. The
`<github-org>` placeholder in `CLAUDE.md` is left for the team to fill in all
four repos at once.

## 2026-11-30: Branch protection on `main`

**Accepted** by MM (repo owner; part of plan task MM-1), following
`CLAUDE.md` section 3. Branch protection on `main`:
- Changes come only through pull requests with 1 approving review. Code
  owner review is not required, because the reviewer must not own the
  workstream.
- Required checks: `Lint and secret scan` and `colcon build and test
  (Jazzy)`. A branch does not have to be up to date with `main` to merge.
- Linear history is required, which fits "Rebase and merge". No
  force-pushes, no deleting `main`.
- The rules apply to admins too, so the repo owner cannot push to `main` or
  merge without a review either.
- Repo merge settings: "Rebase and merge" is the only merge method, so each
  commit keeps its real author, and merged branches are deleted
  automatically. When a stacked PR's base branch is deleted this way, GitHub
  moves that PR's base to the merged PR's base.

`colcon build and test (Jazzy)` is the build job's name on the setup branch.
From MM-2 on, a small job with that name passes only when every job of the
build matrix passed, so the required check keeps its name whatever the
matrix holds.

## 2026-11-29: The root commit becomes `main`

**Accepted** by MM; done 2026-11-29. The repo starts with one empty root commit. Setup work is
on `sp/chore/team-setup`, not `main`. When the GitHub repo is created, the
root commit is pushed as `main` so the setup PR has a base, and nothing else
is pushed to `main` directly.

## 2026-11-29: Commit trailer for AI assistance (open)

**Open.** Team `CLAUDE.md` section 4 says to keep the `Co-Authored-By` trailer
Claude Code adds. MM's own Claude Code settings say never to add AI
attribution to commits or PRs, so the setup commits have no such trailer. The
team needs to pick one rule and update `CLAUDE.md` in all four repos.

## Pitfalls seen in the pre-kickoff draft (2026-11-29)

Not decisions; things the draft hit on Jazzy, recorded so nobody loses time on
them again. Each was observed in a `ros:jazzy` container.

- **twist_mux 4.5 publishes `TwistStamped` by default.** A base expecting
  `geometry_msgs/Twist` never moved until `use_stamped: false` was set in the
  twist_mux parameters.
- **xacro `$(dirname)` inside `xacro.load_yaml(...)`** failed with "Cannot
  substitute $(dirname)". A path relative to the xacro file
  (`'../config/rover_geometry.yaml'`) with `lazy_eval="false"` on the property
  worked.
- **slam_toolbox is a lifecycle node.** Started as a plain `Node` it stays
  unconfigured; including its own `online_async_launch.py` brings it up.
- **The micro-ROS agent is not in the Jazzy apt repos.** The draft built it
  with `micro_ros_setup` (`create_agent_ws.sh`, `build_agent.sh`).
- **micro_ros_platformio needs PlatformIO's own virtualenv** at
  `~/.platformio/penv` (create it with `python3 -m venv` if PlatformIO came
  from pip) and, on macOS, GNU binutils. Building inside an `ubuntu:24.04`
  container avoided the binutils problem.
- **Gazebo in CI needs headless rendering** for the GPU lidar: run the server
  with `gz sim -s --headless-rendering`.
- **Unresolved:** a Nav2 goal in simulation ended `ABORTED`; bt_navigator
  timed out waiting for `compute_path_to_pose`. That run shared the CPU with a
  firmware build, so the cause is not known yet.
