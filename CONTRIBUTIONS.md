# Contributions

Who did what in `ros2-rover` (P3). Update your own section in every PR. Resume
bullets and any paper credit come from this file only.

Lead: SP. Team of 3; each person owns one workstream.

## Mayuresh More (MM): networking, CI and Docker

- 2026-11-29: Repository setup on the lead's branch `sp/chore/team-setup`:
  team rules (`CLAUDE.md`), `CODEOWNERS`, PR template, this file,
  `docs/STATUS.md`, `docs/handoff.md`, `docs/decisions.md`, `.gitignore`,
  `.env.example`, pre-commit hooks and the CI workflow. Setup is the lead's
  task; MM drove this session because SP was not at the keyboard, and SP
  reviews it.
- 2026-11-30: Dev and CI Docker image (plan task MM-2): `Dockerfile` with
  `robot` and `dev` targets, `docker/` scripts, and CI that builds both
  images on amd64 and arm64 and tests the workspace inside `dev`.
- 2026-11-30: micro-ROS agent for bench tests (plan task MM-4, laptop part):
  `docker/agent.sh` runs the official agent image over serial or UDP;
  `docker/test_agent.sh` and `docker/agent-test/` test it end to end with
  micro-ROS's demo client.
- 2026-11-30: Branch protection on `main` (plan task MM-1, part) and a CI
  job that keeps the required build check's name stable.
- 2026-11-30: Labels and weekly milestones W1-W9 on GitHub (plan task
  MM-1, rest).
- 2026-11-30: Raspberry Pi setup script (plan task MM-3):
  `scripts/pi/setup.sh` and `scripts/pi/usb_ids.sh`.
- 2026-11-30: micro-ROS agent as a boot service on the Pi (plan task MM-4,
  Pi part): the `rover-microros-agent` systemd unit from `setup.sh`.
- 2026-11-30: Wi-Fi round-trip test tool (plan task MM-6, tool only):
  `rover_network` with `rtt_probe` and `rtt_echo`, tests, and
  `ROVER_NET=host` for `docker/run.sh`.
- 2026-11-30: Robot image without test or screen dependencies (follow-up
  to MM-2): rosdep dependency types, `ROBOT_SKIP_KEYS`, and
  `-DBUILD_TESTING=OFF` in the `Dockerfile`.
- 2026-11-30: Browser desktop for RViz and Gazebo in the dev image
  (follow-up to MM-2): `rover-desktop`, `ROVER_GUI=1` for `docker/run.sh`,
  and `docker/test_desktop.sh`.
- 2026-12-01: The micro-ROS agent's serial link defaults to 460800 baud, the
  rate L-1 fixes, in `docker/agent.sh` and the Pi service (follow-up to MM-4).
- 2026-12-01: Link-drop handling, software part (plan task MM-8): the
  `link_monitor` node in `rover_network`, the `rover_bringup` package with
  the twist_mux config and launch file, and tests against a real twist_mux.
- 2026-12-01: Monitoring tools (plan task MM-9, tools only): `record_bag`
  for MCAP bags of the rover's topics, and `cpu_load`, which writes
  `results/pi_cpu/` for the Pi CPU check.
- 2026-12-01: Laptop monitoring view (plan task MM-9): `monitor.launch.py`
  with RViz (`monitor.rviz`), `rqt_robot_monitor` and `diagnostic_aggregator`.
- 2026-12-01: Fixes from Zeel's reviews of #1, #3, #4, #5 and #7:
  `docker/run.sh` runs as the host user on Linux; the Pi's udev rules can
  match the USB port when the ESP32 and lidar share an ID, and setup.sh
  stops when they would swap; the agent service runs a root-owned copy of
  `agent.sh`; result files record the right commit from any directory (and
  `ROVER_COMMIT` in the robot image) and the round-trip QoS; a README note
  on the desktop's VNC port.
- 2026-12-01: Bringup launch files (plan task MM-7): `sim.launch.py` and
  `robot.launch.py` with mapping and none modes, and `sim_cmd_vel`, which
  gives the sim the base controller's stop on a stale `/cmd_vel`.
- 2026-12-01: Wi-Fi test runner (plan task MM-6, runs not done yet):
  `scripts/network/wifi_runs.sh` runs the whole protocol from the laptop
  with the echo on the Pi over SSH; discovery through Jazzy's
  `ROS_AUTOMATIC_DISCOVERY_RANGE` and `ROS_STATIC_PEERS`.
- 2026-12-01: Raspberry Pi OS (Debian 13) support in `scripts/pi/setup.sh`
  (follow-up to MM-3), for MM's Pi 5.
- 2026-12-05: first `setup.sh` run on the real Pi 5, the `docker-cli` fix it
  turned up, and the robot image built there with `ros2 doctor` passing.
- 2026-12-06: the MM-6 Wi-Fi runs between the Mac and the Pi
  (`results/network/`, 12 runs), the runner's Cyclone DDS interface options
  and commit fix, and the RMW proposal.

## Zeel Patel (ZP): URDF, simulation, slam_toolbox and Nav2

- Nothing merged yet.

## Shradha Pujari (SP): lead; hardware, ESP32 firmware and PID, odometry

- Nothing merged yet.
