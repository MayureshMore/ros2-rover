# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-12-06: MM drove (MM-6, Wi-Fi runs)

Branch: `mm/exp/wifi-link-runs`, stacked on `mm/feat/pi-os-support`.

**Done**
- A second colima profile, `rover-net`, bridged onto the Mac's Wi-Fi
  (`brew install socket_vmnet`; colima asked for sudo once), with the dev
  image copied in. The default profile can't change its network mode
  without being recreated, which would delete its images.
- Discovery first failed for two reasons. The Pi's ufw lets in only SSH and
  a few TCP ports from the Mac, so a test rule let UDP in from the VM
  (10.0.0.229) for the runs. And Cyclone DDS in the VM picked the NAT
  interface, so `wifi_runs.sh` gained `--laptop-iface` and `--pi-iface`.
- The full series: 12 runs of 5 minutes, files in `results/network/`
  (commit 11496cc). Numbers and the RMW proposal (keep Fast DDS) are in
  `docs/decisions.md`, "Wi-Fi link results, and the RMW".
- An earlier series the same evening recorded its commit as `unknown`. Run
  from a git worktree, the probe's container can't read the clone's
  metadata. The runner now passes the commit in, and new result files no
  longer mark later runs `-dirty`. That series wasn't kept.

**Next**
- SP accepts or changes the RMW proposal; then `RMW_IMPLEMENTATION` in
  `.env.example` if it changes.
- Pick `ROS_DOMAIN_ID` at the sync.
- If the rover's room has a different network, run the series there before
  SP-10.

**Blockers**
- Merging waits on the stack below this branch (#1 first).

## 2026-12-05: MM drove (MM-3, setup on the real Pi 5)

Branch: `mm/feat/pi-os-support` (#22).

**Done**
- Ran `sudo scripts/pi/setup.sh --no-build` on MM's Pi 5 (Raspberry Pi OS,
  Debian 13, aarch64). The first run stopped without a message at the
  agent service step. Debian 13 ships the `docker` command in `docker-cli`,
  which `docker.io` only recommends, so `--no-install-recommends` left it
  out and `command -v docker` failed under `set -e`. `setup.sh` now
  installs `docker-cli` when the command is missing, and the second run
  finished.
- After setup: Docker 26.1.5 and buildx 0.13.1 (overlay2, cgroup v2); the
  user is in `docker` and `dialout`; ssh, avahi-daemon and
  systemd-timesyncd are enabled and active, and NTP is synchronized. The
  agent service is off, since there is no `.env` and no ESP32 yet.
- Built `ros2-rover:robot` on the Pi from 5096f2f in 298 s, nothing cached:
  2.76 GB, Ubuntu 24.04.5 with Jazzy on aarch64, `ROVER_COMMIT` set.
  `ros2 doctor` in the image: all 5 checks passed. Its only warnings are
  that some Jazzy packages have newer patch releases.
- On this Mac, SSH to the Pi from the Claude app's terminal panel fails
  with "No route to host" while Terminal.app works. That looks like macOS's
  Local Network privacy setting; Terminal.app is the way round it.

**Next**
- With the ESP32 and lidar plugged in: `scripts/pi/usb_ids.sh`, set the IDs
  in `.env`, run `setup.sh` again for `/dev/esp32`, `/dev/rplidar` and the
  agent service.
- MM-6 Wi-Fi runs: colima in bridged mode on this Mac (see 2026-12-01),
  then `wifi_runs.sh --pi USER@HOST --driver MM`.
- MM-9 `cpu_load` on the Pi with slam_toolbox and Nav2, once ZP's PRs are
  in.

**Blockers**
- Merging waits on the stack below this branch (#1 first).

## 2026-12-01: MM drove (MM-6, Wi-Fi test runner)

Branch: `mm/feat/wifi-test-runner`, stacked on `mm/feat/bringup-launch`.

**Done**
- `scripts/network/wifi_runs.sh --pi USER@HOST --driver MM` runs the MM-6
  protocol: both RMWs, `twist` (50 Hz, reliable) and `scan` (10 Hz, best
  effort), 3 runs of 5 minutes, with the echo started on the Pi over SSH
  for each run. `--pi local` runs both ends here, and `--dry-run` prints
  the commands.
- Checked with `--pi local` on this Mac (colima, both ends in one VM, 5 s
  runs): all four RMW and message cases wrote `results/network/` files with
  the `reliability` column. Those were loopback numbers, so they were
  deleted. With `ROS_AUTOMATIC_DISCOVERY_RANGE=OFF`, neither RMW found the
  echo; with `LOCALHOST`, Cyclone did. A failed run stops the series with
  a message and removes the echo container. shellcheck is clean.
- Removed the stale local `ros2-rover:deps` image (5 GB). Docker's disk was
  full (30 of 30 GB) and the robot image build failed with apt signature
  errors.

**Next**
- The real runs, which need the laptop on the Pi's Wi-Fi. On this Mac,
  colima's VM is behind NAT (192.168.5.x), so its containers can't reach the
  Pi. Try `colima stop && colima start --network-address --network-mode
  bridged --network-interface en0` (this restarts Docker, and the first run
  may ask for sudo to set up socket_vmnet), or use a Linux laptop. Not
  tried yet.
- Pick `ROS_DOMAIN_ID` at the sync; then the RMW decision entry from the
  results.

**Blockers**
- The laptop's network path to the Pi (above).

## 2026-12-01: MM drove (MM-7, bringup launch files)

Branch: `mm/feat/bringup-launch`, stacked on `mm/fix/review-followups`.

**Done**
- `sim.launch.py`: Gazebo (rover_gazebo), base controller, twist_mux with
  the link monitor, slam_toolbox in `mode:=mapping`, and the laptop view
  (`monitor:=false` to skip). `robot.launch.py`: robot_state_publisher,
  base controller, twist_mux with the link monitor, slam_toolbox in
  `mode:=mapping`.
- `sim_cmd_vel`: Gazebo's DiffDrive keeps the last `/cmd_vel`, so in sim
  neither `/e_stop` nor a stopped teleop stopped the rover (0.6 m in 3 s
  with `/e_stop` on). `sim.launch.py` now sends Gazebo zeros once
  `/cmd_vel` is 0.5 s old, as the base controller does on the rover.
- Checked with ZP's four branches copied into a local workspace (not
  pushed): headless `sim.launch.py` gave `/clock`, `/wheel_states`, `/scan`
  and `/odom`. The link lock released, teleop through twist_mux moved the
  rover 1.0 m, and it stopped when teleop stopped and under `/e_stop`. It
  drove again after release, and slam_toolbox published `/map`.
  `robot.launch.py` started all five nodes, with `/link_lock` true because
  there is no ESP32. A wrong `mode` stops the launch.
- `colcon test`: 51 of 51 pass, including the new launch and `sim_cmd_vel`
  tests. ruff is clean.

**Next**
- After ZP's PRs merge: add their packages to `rover_bringup`'s
  `package.xml`, put `rover_gazebo` in `ROBOT_SKIP_KEYS`, and run the launch
  files from `main`.
- Navigation mode once ZP-5 has Nav2's launch file; lidar driver from ZP-7.
- Ask ZP whether the sim should drive Gazebo from `/wheel_cmd` instead.

**Blockers**
- ZP's #6, #8, #9 and #10 must merge before these launch files run from the
  repo alone.

## 2026-12-01: MM drove (fixes from Zeel's reviews)

Branch: `mm/fix/review-followups`, stacked on `mm/feat/monitor-view`.

**Done**
- #1: on a Linux host, `docker/run.sh` runs the container as the caller
  (`--user`, `HOME=/tmp`), so `build/`, `install/` and `log/` stay theirs.
  macOS and rootless Docker keep root; `ROVER_AS_ROOT=1` forces root.
- #3: `ROVER_ESP32_USB_PATH` and `ROVER_LIDAR_USB_PATH` add a match on the
  USB port (udev `ID_PATH`). `setup.sh` stops when both devices share an ID
  with no different serial or port, checks the rules with `udevadm verify`,
  and the rules now match the same udev properties `usb_ids.sh` prints.
  `usb_ids.sh` prints the port path, flags devices that can't be told apart
  by serial, and says when a serial can't be used.
- #4: the agent service runs `/usr/local/lib/rover/agent.sh`, a root-owned
  copy that `setup.sh` installs, not the script in the clone.
- #5: `git_commit()` finds the clone from the installed package, so results
  record the right commit wherever `ros2 run` starts; in the robot image it
  falls back to `ROVER_COMMIT`, which `setup.sh` passes at build time. Git
  runs with `--no-optional-locks`, so it never rewrites `.git/index` as
  root. Default output goes to `results/<area>` in the clone. The probe's
  reliability is now the last `network` CSV column and part of the run ID.
  The decision entry gives the measured message sizes and proposes the QoS
  per message for L-2.
- #7: README note on the VNC port with `ROVER_NET=host` on Linux.
- Checked: `setup.sh` in the Ubuntu 24.04 VM (bad settings stop it; two
  devices on different ports pass `udevadm verify`; the udp agent runs from
  the installed copy; `off` removes it); `usb_ids.sh` with a stub
  `udevadm`; shellcheck clean; ruff clean; colcon tests in `ros2-rover:dev`.

**Next**
- Reply on #1, #3, #4, #5 and #7 with a link to this PR.
- L-1 and plan section 7.4 need the `reliability` column in `network`.
- Run `setup.sh` on the real Pi 5 (MM now has one).

**Blockers**
- Merging waits on the setup PR (#13) and the stack below this branch.

## 2026-12-01: MM drove (MM-9, laptop view)

Branch: `mm/feat/monitor-view`, stacked on `mm/feat/monitoring-tools`.

**Done**
- `rover_bringup/launch/monitor.launch.py` starts `diagnostic_aggregator`
  (with `config/diagnostics.yaml`), `rqt_robot_monitor` and RViz with
  `rviz/monitor.rviz`. It shows the map, scan (best effort), odometry,
  robot model, TF, Nav2's `/plan`, and the initial-pose and goal tools.
- `rqt_robot_monitor` added to the robot image's `ROBOT_SKIP_KEYS`.
- Checked in `ros2-rover:dev`:
  - `rover_bringup` tests pass 8 of 8, including a real
    `diagnostic_aggregator` that files the link monitor's status under
    `/Rover/ESP32 link`;
  - on a virtual display (Xvnc), `rviz2 -d monitor.rviz` loads with no
    warnings, and `monitor.launch.py` keeps all three processes up for 12 s;
  - ruff 0.17.6 is clean.

**Next**
- Look at it with real data once MM-7's launch files exist (sim first).
- The rest of MM-9 needs the Pi: `cpu_load` runs with slam_toolbox and
  Nav2, and the README numbers from `results/pi_cpu/`.

**Blockers**
- Merging waits on the setup PR (#13) and the stack below this branch.

## 2026-12-01: MM drove (MM-9, tools only: bag recording and CPU load)

Branch: `mm/feat/monitoring-tools`, stacked on `mm/feat/link-monitor`.

**Done**
- `ros2 run rover_network record_bag [--label X] [-- ros2 bag args]`
  records the rover's topics to an MCAP bag in `rosbag2_<date>_<time>_X`.
  Words that aren't after `--` are rejected, so a typo can't become a
  topic.
- `ros2 run rover_network cpu_load` samples the CPU (percent of one core)
  and RSS of the rover's processes, plus the whole system, and writes
  `results/pi_cpu/<run_id>.csv` and `.json` with a per-process summary.
- Checked in `ros2-rover:dev`:
  - `colcon test` passes 36 of 36;
  - a 6 s `record_bag` run with the link monitor running gave an MCAP bag
    with `/link_lock` and `/diagnostics`;
  - a 3 s `cpu_load` run matched only the real `link_monitor` process, not
    its `ros2 run` wrapper or the shell.
  - ruff 0.17.6 is clean.

**Next**
- The rest of MM-9: the laptop view, deciding between RViz in
  `rover-desktop` with a diagnostics panel and Foxglove. Then the Pi runs of
  `cpu_load` with slam_toolbox and Nav2 (W6-W7). Those need the Pi and ZP's
  launch files.
- Plan section 7.4 and L-1 need a `pi_cpu` row.

**Blockers**
- Merging waits on the setup PR (#13) and the stack below this branch.

## 2026-12-01: MM drove (MM-8, software part: link monitor and twist_mux)

Branch: `mm/feat/link-monitor`, stacked on `mm/fix/agent-baud`.

**Done**
- `rover_network/link_watch.py`: the lock decision as plain Python. It
  locks while `/wheel_states` is over 0.5 s old and for 1 s after it comes
  back, and it starts locked. 11 unit tests, including gaps shorter than the
  check period and the sim clock jumping back.
- `rover_network/link_monitor.py`: a node that publishes `link_lock` at
  10 Hz and `/diagnostics` at 1 Hz.
- New package `rover_bringup` with `config/twist_mux.yaml` (teleop, nav,
  `e_stop` and `link_lock` locks) and `launch/twist_mux.launch.py`. MM-7's
  `robot.launch.py` and `sim.launch.py` will include that launch file.
- `rover_bringup` tests run the real twist_mux 4.5.0 with this config:
  - teleop is blocked until `/wheel_states` has arrived for 1 s, and stops
    once it goes stale;
  - a dead monitor locks twist_mux through the lock timeout;
  - `/e_stop` stops and releases.
- In `ros2-rover:dev` (colima on the Mac), `colcon test` passed 23 of 23,
  and ruff 0.17.6 is clean.

**Next**
- MM-7: `robot.launch.py` and `sim.launch.py` include
  `twist_mux.launch.py`. They wait on ZP's packages (#6, #8, #9, #10).
- MM-8 trials (plan section 6, link drop): on the rover with SP present,
  once SP-4's firmware publishes `/wheel_states`. Still needed: a trial
  script that writes `results/link_drop/`.
- L-1: add `/link_lock` (`std_msgs/Bool`, link monitor to twist_mux, 10 Hz)
  to the topic table. I'll ask Shradha on her L-1 PR.

**Blockers**
- Merging waits on the setup PR (#13) and the stack below this branch.

## 2026-12-01: MM drove (MM-4 follow-up: agent baud rate)

Branch: `mm/fix/agent-baud`, stacked on `mm/fix/robot-image-deps`.

**Done**
- `docker/agent.sh serial DEVICE` now passes `-b 460800` unless a rate is
  given, so the bench agent and the Pi service match the ESP32 link in
  SP's L-1 draft (`docs/interfaces.md`, USB serial at 460800). Before, it
  fell back to the agent's own 115200. `ROVER_AGENT_BAUD` still overrides
  it on the Pi.
- Checked under bash 5.2 in `ros2-rover:dev` with a stub `docker`: no rate
  gives `-b 460800`, an explicit rate wins, options after `--` still pass
  through, and `udp [PORT]` is unchanged.

**Next**
- If L-1 changes the rate before it merges, change the default here too.
- `docker/agent.sh` stops at its usage message under macOS's bash 3.2, even
  for `udp 9999` (it did before this change too). It's documented as
  Linux-only, so this only matters if someone tries it on a Mac.

**Blockers**
- None for this branch. Merging waits on the setup PR (#13) and the stack
  below it.

## 2026-11-30: MM drove (MM-2 follow-up: robot image dependencies)

Branch: `mm/fix/robot-image-deps`, stacked on `mm/feat/dev-desktop`.

**Done**
- Reviewing Zeel's PR #6 showed that `rover_description`'s RViz,
  joint_state_publisher and `liburdfdom-tools` dependencies would be
  installed in the robot image. The robot image now installs build and run
  dependencies only, skips `ROBOT_SKIP_KEYS`, and builds without tests.
- Checked with Zeel's `src/rover_description` added in a scratch copy of the
  repo (not committed here). In the robot image: rosdep now adds nothing,
  where it added those three packages before; the workspace builds; xacro
  turns the URDF into 6 links. In the dev image: all three are installed,
  and `docker/build_and_test.sh` passes (16 tests).

**Next**
- The review draft for PR #6 is ready for MM to post from MM's account.
  Its S6 note ("I'll skip those keys in the robot image") is this change.

**Blockers**
- None new.

## 2026-11-30: MM drove (MM-2 follow-up: desktop for RViz and Gazebo)

Branch: `mm/feat/dev-desktop`, stacked on `mm/feat/network-rtt-test`.

**Done**
- `rover-desktop` in the dev image (TigerVNC, openbox, noVNC) and
  `ROVER_GUI=1` for `docker/run.sh`. On MM's Mac: RViz and Gazebo's
  `shapes.sdf` render in the browser; a terminal opens from the desktop
  menu with ROS set up; with `ROVER_NET=host` the page still loads and
  listens on 127.0.0.1 only. `docker/test_desktop.sh` passes.
- The local `ros2-rover:dev` image is rebuilt with it, so `rover-desktop`
  also works from branches without these scripts:
  `docker run --rm -it -p 127.0.0.1:6080:6080 -v "$PWD:/ws" -w /ws ros2-rover:dev rover-desktop`.
- Zeel accepted the GitHub invite, so the setup PR's review is no longer
  blocked on it.

**Next**
- Zeel's ZP-1 RViz check can use it now.
- Gazebo's `shapes.sdf` ran at about 76% of real time with the Docker VM at
  4 CPUs and 6 GiB. Consider a bigger VM before ZP-2 and ZP-5.

**Blockers**
- None new.

## 2026-11-30: MM drove (MM-1, MM-3, MM-4 Pi part, MM-6)

Branches, stacked in this order on `mm/feat/microros-agent`:
`mm/feat/pi-setup`, `mm/feat/pi-agent-service`, `mm/feat/network-rtt-test`.

**Done**
- MM-1 complete: labels (`owner:*`, `ws:*`, `type:*`, `blocked`) and
  milestones W1 to W9 (each due on its Friday) on GitHub, besides the branch
  protection and merge settings.
- MM-3: `scripts/pi/setup.sh` and `scripts/pi/usb_ids.sh`. In an Ubuntu
  24.04 arm64 VM (Lima): a fresh run passed in 127 s including the robot
  image build, and `ros2 doctor` passed all checks. A second run took 7 s;
  a reboot kept the hostname; a bad hostname or USB ID stops the script
  before it changes anything.
- MM-4, Pi part: `rover-microros-agent.service` from `setup.sh`. In the VM,
  UDP mode runs, listens on 8888 and starts again after a reboot; serial
  mode starts and stops with simulated plug and unplug events (udev add and
  remove on a VM serial port named `/dev/esp32` by a test rule).
- MM-6, tool only: `rover_network` with `rtt_probe` and `rtt_echo`; 7 tests
  pass in the dev image; a smoke run between two containers with
  `ROVER_NET=host docker/run.sh` wrote a CSV and JSON as planned.

**Next**
- Once the Pi arrives (SP-1): run `scripts/pi/setup.sh` on a fresh SD card
  (MM-3's done-when), set the ESP32 and lidar USB IDs, and check the agent
  service with the real ESP32 (MM-4's done-when).
- MM-6 runs wait for L-2 and the Pi. MM's laptop is a Mac: Docker's VM is
  not on the Wi-Fi network by default, so try colima's bridged network mode
  or use a Linux laptop for the probe side.
- MM-5 waits for SP-2; MM-7 for ZP-3 and ZP-4; MM-8 for MM-7, SP-4 and L-2;
  MM-9 for MM-6 and MM-7.
- After the setup PR merges, rebase the whole stack onto `main` (one
  `git rebase --update-refs`), force-pushing only MM's own branches. PR #2
  and the branches above it do not have PR #1's last three commits yet (the
  required-check job and its docs); the rebase brings them in.
- `CODEOWNERS`: add `/scripts/pi/` for MM once the plan's `CODEOWNERS`
  update has merged.
- `rover_network`'s license is `TODO`: the repo has no license yet; the
  team should pick one.

**Blockers**
- The Raspberry Pi 5 (SP-1).
- Zeel's GitHub invite, which the setup PR's review waits on.

## 2026-11-30: MM drove (MM-4)

Branch: `mm/feat/microros-agent` (stacked on `mm/feat/docker-image`). Plan
task MM-4, laptop part.

**Done**
- Draft PR #1 (MM-2, Docker image) is open; its CI passed on amd64 and arm64.
- Protected `main` (part of MM-1): pull requests only, 1 approval, required
  checks `Lint and secret scan` and `colcon build and test (Jazzy)`, linear
  history, admins included. PR #1 got a job with that build check name that
  passes only when both architectures pass (decision entry "Branch
  protection on `main`").
- Repo merge settings: "Rebase and merge" only; merged branches are deleted
  automatically.
- `docker/agent.sh`: runs the official micro-ROS agent image, pinned by
  digest, over serial (`--device`) or UDP, on the host network.
- `docker/test_agent.sh` with `docker/agent-test/` (micro-ROS's `ping_pong`
  demo built for Linux): passes locally on arm64 (colima) in about 20 s.
  The client exits with an error when no agent runs, so it cannot bypass the
  agent.
- Serial path: the agent opened a passed-through VM serial port and then
  failed only because that port has no hardware behind it. Not tested with
  an ESP32.
- `docker stop` stops the agent in under a second (`--init`).
- Decision entry "micro-ROS agent"; README section; `CONTRIBUTIONS.md`.

**Next**
- SP: settle the serial baud rate and the UDP port in L-1; the agent's
  defaults are 115200 and 8888.
- MM: agent as a boot service on the Pi (MM-4 part 2, after MM-3). Check
  then what the agent does when the ESP32 is unplugged and plugged back in
  (`--device` is fixed at container start); this matters for MM-8.
- MM-6: ROS 2 containers that use `--net=host` also need `--ipc=host` (see
  the decision entry).

**Blockers**
- Which laptop runs SP's bench tests? On macOS the agent container cannot
  reach a real ESP32 (no USB passthrough, VM network). Then the bench agent
  runs on the Pi or a Linux laptop.

## 2026-11-30: MM drove

Branch: `mm/feat/docker-image` (stacked on `sp/chore/team-setup`; rebase onto
`main` after the setup PR merges). Plan task MM-2.

**Done**
- `Dockerfile` with `robot` (Pi, no Gazebo, workspace built) and `dev`
  (adds Gazebo Harmonic, `nav2_bringup`, RViz) targets; `docker/run.sh`,
  `docker/build_and_test.sh`, `docker/entrypoint.sh`; `.dockerignore`.
- CI `build-test` now builds both images natively on amd64 and arm64 runners
  and runs `docker/build_and_test.sh` inside `dev`.
- Checked locally on arm64 (colima): hadolint, shellcheck and actionlint
  pass; both images build; `docker/run.sh docker/build_and_test.sh` passes on
  the current workspace. With a two-package fixture, the robot image builds
  the normal package, skips `rover_gazebo`, has no Gazebo, and rosdep
  installs a declared dependency; the dev image has `ros_gz_sim`; build and
  test passes with 2 tests and fails when a test fails.

**Next**
- MM: open the PR (ZP reviews). Its CI run is the first amd64 build; amd64
  was not built locally (not enough disk in the colima VM for an emulated
  build).
- MM: MM-4 (micro-ROS agent container for SP's bench tests) in W2; MM-3 once
  the Pi is on hand.

**Blockers**
- Setup PR not opened yet (SP); ZP has not accepted the collaborator invite.

## 2026-11-29: MM drove

Branch: `sp/chore/team-setup` (plan draft on `sp/docs/plan`)

**Done**
- Created the local repo with an empty root commit and the setup branch.
- Added the team rules, `CODEOWNERS`, PR template, `CONTRIBUTIONS.md`, these
  docs, `.gitignore`, `.env.example`, pre-commit hooks and the CI workflow.
- Checked in `python:3.12-slim` and `ros:jazzy` containers: all hooks pass,
  gitleaks and detect-private-key reject a planted fake key, and the colcon
  job passes with no packages, passes with a dummy package, and fails when a
  test fails.
- Created the public repo `MayureshMore/ros2-rover`, pushed the root commit
  as `main` and pushed this branch; invited ZP and SP as collaborators with
  write access.
- Drafted `docs/plan.md` on `sp/docs/plan`, which is stacked on this branch.

**Next**
- SP: accept the invite, then open the setup PR from your own account with
  the title and body in `/tmp/pr-sp-chore-team-setup.md` (a copy sits next
  to the repo folder in `Robotics Projects/ROS 2 Rover/`). ZP reviews it (MM
  wrote the commits); SP merges with "Rebase and merge".
- ZP: accept the invite and review the setup PR.
- MM: labels, milestones and branch protection, when MM decides.
- All: review `docs/plan.md` on `sp/docs/plan`; after SP approves, create the
  issues.

**Blockers**
- ZP's commit email is not confirmed yet.
- Team `CLAUDE.md` section 4 (keep the AI co-author trailer) conflicts with
  MM's own rules; no trailer was added. The team needs to pick one.
