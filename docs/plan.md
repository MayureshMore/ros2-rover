# P3 ros2-rover plan

**Version 2.1, 2026-12-01.** MM wrote this replan; it replaces the first
draft. Version 2.1 applies the split all three agreed on in the plan PR's
comments: the tasks that run on the rover move to SP, ZP keeps simulation, and
the results tables script moves from L-3 to MM. It also takes in the review
points from that PR. SP (lead) approves it in this PR, and no GitHub issues
are created before then. Weeks start on Mondays: W1 is the week of
2026-11-30, and W9 ends on 2027-01-29. Session counts are rough planning
estimates, not measurements.

## 1. What we ship by the end of W9

1. One command brings up the full stack on the rover
   (`ros2 launch rover_bringup robot.launch.py`) and one in Gazebo
   (`sim.launch.py`). Laptop, CI and Pi use the same Docker image.
2. The rover maps a real room with slam_toolbox and drives to goals with
   Nav2, in sim and on the real rover, and the sim and real goal results are
   compared.
3. Measured results, written by scripts to `results/`: PID step response,
   odometry drift before and after calibration, Wi-Fi latency and loss,
   link-drop stop time, Pi CPU load, Nav2 goal success with trial count and
   95% CI.
4. README with wiring, PID plots, results tables generated from `results/`,
   one section per owner, "What failed and how I fixed it" and a demo GIF.
5. CI green on every PR: lint, secret scan, colcon tests, firmware native
   tests and a headless sim smoke test.

## 2. Who does what

| Person | Owns in P3 | In one line |
|---|---|---|
| MM | Networking, CI and Docker | Everything between machines and around the build: Docker, CI, Pi setup, micro-ROS agent, DDS over Wi-Fi, link-drop safety, remote monitoring, the bringup launch files, the results tables script |
| ZP | URDF, simulation, SLAM and Nav2 in sim | Everything in simulation: URDF, Gazebo, the base controller (kinematics and odometry) until it moves to the rover, slam_toolbox and Nav2 configs and the goal trial script, the sim smoke test, matching the sim to the real rover and comparing the two |
| SP | Lead; hardware, firmware, everything on the rover | Everything physical and everything that runs on the rover: parts, build, wiring, ESP32 firmware and PID, measured geometry, drift tests and calibration, the lidar on the Pi, the base controller on the rover, the real-room map, Nav2 tuning and goal trials on the rover. Plus the lead's jobs: interfaces, test protocols, weekly status, merges, final README |

Default reviewers (never the workstream owner): MM's PRs go to whichever of
SP and ZP is free first. SP reviews ZP's PRs (the base controller uses SP's
calibration). ZP reviews SP's PRs to `rover_base` and `rover_navigation`
(both start from ZP's code) and MM reviews SP's other PRs (the firmware talks
to MM's agent). All three review interface changes.

## 3. Decisions this plan makes

**Proposed**; SP accepts them by merging this PR. They answer the first
draft's open questions.

1. **Kinematics run on the Pi, not the ESP32.** The ESP32 only runs the
   wheel-speed PID: it takes `/wheel_cmd` in rad/s and publishes
   `/wheel_states`. The base controller turns `/cmd_vel` into wheel speeds
   and wheel states into `/odom`. Why: wheel radius, wheel separation and the
   calibration factors live in one YAML file, changing them needs no
   reflash, and the firmware stays small and unit-testable. The ESP32 keeps
   the 0.5 s stop: no `/wheel_cmd` for 0.5 s means motors off.
2. **ZP writes the base controller; SP owns it on the rover.** It runs the
   same in sim and on the rover and feeds SLAM and Nav2, so ZP builds and
   tests it in sim before the hardware exists (ZP-3). ZP-3 also handles the
   ESP32 reboot, whose wheel positions restart at 0, before it merges. After
   ZP-3 merges, `rover_base` moves to SP, who brings it up on the rover and
   owns its changes from then on (SP-11). SP also owns the physical side:
   encoders, measured geometry, the drift tests and the calibration factors
   the controller reads. ZP reviews SP's `rover_base` PRs.
3. **`rover_bringup` is MM's.** It wires the agent, twist_mux and link
   monitor together with ZP's and SP's nodes.
4. **Everything that runs on the rover is SP's:** the lidar driver on the
   Pi (SP-8), the real-room map (SP-9), Nav2 tuning and goal trials on the
   rover (SP-10) and the base controller on the rover (SP-11). Motor
   commands need SP there anyway, so the rover path waits on one person
   instead of two. ZP keeps simulation, reviews SP's `rover_navigation` and
   `rover_base` PRs, and helps tune Nav2 remotely through the monitoring
   view (MM-9) during SP-10, with SP at the rover.
5. **Sim shares the odometry path.** Gazebo's DiffDrive moves the robot, but
   its odom TF is off; Gazebo's wheel joint states are bridged to
   `/wheel_states`, and the base controller publishes `/odom` as on the
   real rover.
6. **RMW:** Fast DDS (the Jazzy default) unless MM's measured comparison with
   Cyclone DDS (MM-6) says otherwise.
7. **Fallback if the Pi 5 is too slow** for slam_toolbox and Nav2: run them on
   the laptop over Wi-Fi. MM checks the Pi's CPU load in MM-9.
8. **Test protocols** are the ones in section 6, fixed before any run.

## 4. Week by week

W4 and W5 are the holiday weeks; anything physical planned there may slip.

| Week | MM | ZP | SP (lead) |
|---|---|---|---|
| W1 (Nov 30) | MM-1 GitHub settings; MM-2 Docker image | ZP-1 URDF and RViz (placeholder geometry) | Merge setup PR, approve this plan; L-1 interfaces; SP-1 parts inventory; SP-2 firmware skeleton starts |
| W2 (Dec 7) | MM-2 done; MM-3 Pi setup; MM-4 laptop agent | ZP-2 Gazebo world; ZP-3 base controller starts | SP-2 done; L-2 test protocols; SP-3 build starts |
| W3 (Dec 14) | MM-4 agent on the Pi; MM-5 firmware CI; MM-6 starts | ZP-3 done; ZP-4 SLAM in sim | SP-3 build and wiring done; SP-4 micro-ROS firmware starts |
| W4 (Dec 21) | MM-6 Wi-Fi tests done; MM-7 sim launch | ZP-5 Nav2 in sim starts | SP-4 bench test done; SP-5 measure geometry |
| W5 (Dec 28) | MM-7 robot launch; MM-8 link-drop starts | ZP-5 sim goal trials done; ZP-10 sim matches the rover starts | SP-6 PID tuning; SP-8 lidar on the Pi |
| W6 (Jan 4) | MM-8 link-drop tests (with SP) | ZP-6 sim smoke CI; ZP-10 done | SP-7 drift test before calibration; SP-9 real-room map; SP-11 base controller on the rover |
| W7 (Jan 11) | MM-9 monitoring and Pi CPU check | Reviews of SP-9 to SP-11; remote tuning help in SP-10 | SP-7 calibration and drift test after; SP-10 Nav2 on the rover starts |
| W8 (Jan 18) | MM-10 results tables script; buffer and fixes | ZP-11 sim-to-real comparison | SP-10 real goal trials |
| W9 (Jan 25) | README section, "What failed" entries | README section, "What failed" entries | L-3 final README, demo GIF, `v1.0` tag |

SP's rover work peaks in W5-W6 (SP-6, SP-8, SP-7, SP-9, SP-11, and MM-8's
trials), partly over the holidays. If that slips, SP-11's covariances and
SP-10's first tuning pass move into the W8 buffer.

## 5. Tasks (each becomes one GitHub issue)

"Rover" means SP is present, because motor commands run only with the
physical owner there. Labels: `owner:<initials>`, the `ws:` label in each
heading, `type:<type>`, and `blocked` while a blocker is open.

### SP, lead tasks: `ws:lead`

| ID | Task | Week | Sessions | Blocked by | Done when |
|---|---|---|---|---|---|
| L-1 | `docs/interfaces.md` from section 7 | W1 | 1 | setup PR | Merged with review from MM and ZP |
| L-2 | Test protocols from section 6 into `docs/decisions.md` | W2 | 1 | this plan | One dated entry per test, before any run |
| L-3 | Final README; demo GIF; `v1.0` tag (the results tables script moved to MM-10) | W9 | 1 | MM-10, all results | README tables come from MM-10's script; demo GIF in the README; `v1.0` tagged |

### SP: `ws:hardware-firmware`

| ID | Task | Week | Sessions | Blocked by | Done when |
|---|---|---|---|---|---|
| SP-1 | Parts inventory and BOM in `hardware/bom.md`; order what is missing | W1 | 1 | - | Every part listed as on hand or ordered, with links |
| SP-2 | Firmware skeleton: PlatformIO, pin map, motor driver, encoders, wheel-speed PID and 0.5 s stop as plain C++ with native tests | W1-W2 | 2 | - | `pio test -e native` passes; ESP32 build passes |
| SP-3 | Chassis build, wiring, `docs/wiring.md`, labelled power supplies, photos | W2-W3 | 3 | SP-1 parts | Wiring diagram and photos merged |
| SP-4 | micro-ROS firmware: `/wheel_cmd` in; `/wheel_states` and `/wheel_debug` out at 50 Hz; `/motor_config`; 0.5 s stop; reconnect | W3-W4 | 2 | SP-2, SP-3, L-1, MM-4 | Bench test with the wheels off the ground; rover |
| SP-5 | Measure wheel radius, wheel separation and encoder ticks per wheel revolution; fill `rover_geometry.yaml` and the firmware config | W4 | 1 | SP-3 | Measured values replace the placeholders |
| SP-6 | PID tuning with a step-response tool and plots | W5 | 2 | SP-4, L-2 | `results/pid_step/` files and plots; rover |
| SP-7 | Drift test before calibration, compute and apply calibration, drift test after | W6-W7 | 2 | SP-5, SP-6, ZP-3, MM-7 | `results/odom_drift/` before and after; rover |
| SP-8 | RPLIDAR driver on the Pi; `/scan` matches the URDF mount (was ZP-7) | W5 | 1 | MM-3, SP-3 | `/scan` lines up with walls in RViz; rover |
| SP-9 | Real-room map with slam_toolbox, using ZP-4's config (was ZP-8) | W6 | 1 | SP-8, SP-4, MM-7 | Map saved; rover |
| SP-10 | Nav2 tuning on the rover, starting from ZP-5's sim params if merged and Nav2's defaults if not; real goal trials with ZP-5's trial script (was ZP-9) | W7-W8 | 3 | SP-9, SP-7 calibration applied | `results/nav_goals/` file with env=real, in the same format as ZP-5's sim runs; rover |
| SP-11 | Base controller on the rover: bring up `rover_base` with the ESP32, and set the `/odom` covariances from SP-7's drift numbers (new) | W6-W7 | 1 | SP-4, ZP-3, MM-7; covariances: SP-7 | `rover_base` runs on the rover; covariances come from `results/odom_drift/`; rover |

### ZP: `ws:sim-nav`

| ID | Task | Week | Sessions | Blocked by | Done when |
|---|---|---|---|---|---|
| ZP-1 | URDF from `rover_geometry.yaml` (placeholders until SP-5), RViz display launch, URDF test | W1 | 1-2 | - (uses the L-1 draft) | `check_urdf` passes in CI; RViz shows the model |
| ZP-2 | Gazebo Harmonic world, DiffDrive, lidar, `ros_gz_bridge` (wheel joint states to `/wheel_states`); teleop in sim | W2 | 2 | ZP-1 | Teleop moves the sim rover |
| ZP-3 | Base controller: `/cmd_vel` to `/wheel_cmd` (zeros after 0.5 s without `/cmd_vel`); `/wheel_states` to `/odom`, TF and `/joint_states`; reads geometry and calibration from the YAML; unit tests | W2-W3 | 2 | L-1 | Unit tests pass; drives the sim rover's odometry |
| ZP-4 | slam_toolbox in sim; save a map | W3 | 1 | ZP-2, ZP-3 | Map saved from a teleop run |
| ZP-5 | Nav2 in sim; find why the pre-kickoff draft's goals aborted; goal trial script | W4-W5 | 3 | ZP-4, L-2 | `results/nav_goals/` file with env=sim |
| ZP-6 | Headless sim smoke test script and its CI job | W6 | 1 | ZP-5, MM-2 | CI fails if `/scan`, `/odom`, `/map` or a Nav2 goal fails |
| ZP-10 | Sim matches the real rover: the lidar model from SP-1 in the Gazebo lidar, measured geometry from SP-5 (through `rover_geometry.yaml`), `/wheel_states` at the ESP32's 50 Hz (done in ZP-2) | W5-W6 | 1 | SP-1, SP-5 | Gazebo's lidar and geometry match the parts list and the measured values; the differences left are listed in `docs/interfaces.md` |
| ZP-11 | Sim-to-real comparison: run SP-10's goal list in sim on SP-9's real-room map; compare success rate, time to goal and final error with SP-10's results | W8 | 2 | SP-9, SP-10, ZP-5 | `results/nav_goals/` file with env=sim for the real-room goal list; comparison table generated from `results/` |

ZP-7 to ZP-9 moved to SP as SP-8 to SP-10 in version 2.1; their IDs are not
reused. Nothing waits on ZP-10 or ZP-11.

### MM: `ws:networking-ci`

| ID | Task | Week | Sessions | Blocked by | Done when |
|---|---|---|---|---|---|
| MM-1 | GitHub labels, milestones and branch protection | W1 | 0.5 | MM's yes | Settings match team rules section 3; issues can be labelled |
| MM-2 | Dev and CI Docker image (Jazzy, Gazebo Harmonic, deps), arm64 and amd64; CI build-test runs in it | W1-W2 | 2 | - | Same image builds the workspace on the laptop, in CI and on the Pi |
| MM-3 | Pi 5 setup script: Ubuntu 24.04, Jazzy, SSH, hostname, time sync, udev rules for the ESP32 and the lidar | W2 | 1-2 | Pi on hand (SP-1) | Fresh SD card to a working `ros2 doctor` with the script alone |
| MM-4 | micro-ROS agent: container for laptop bench tests (W2), service on the Pi (W3) | W2-W3 | 2 | MM-2, MM-3 | Agent starts on boot; ESP32 topics visible from the laptop |
| MM-5 | CI job: build the ESP32 firmware and run its native tests | W3 | 1 | SP-2 | CI fails on a firmware build or test failure |
| MM-6 | DDS over Wi-Fi: Fast DDS vs Cyclone DDS, discovery settings, round-trip test script | W3-W4 | 2 | MM-3, L-2 | `results/network/` files; RMW decision entry |
| MM-7 | `rover_bringup`: `sim.launch.py` (W4) and `robot.launch.py` (W5), twist_mux config, mapping and navigation modes | W4-W5 | 2 | ZP-3, ZP-4, MM-4 | One command each brings up the full stack |
| MM-8 | Link-drop handling: twist_mux timeouts and e-stop lock, link monitor (stale `/wheel_states`, agent down) to `/diagnostics` and the lock; tests | W5-W6 | 3 | MM-7, SP-4, L-2 | `results/link_drop/` files; motors stop in every trial; rover |
| MM-9 | Remote monitoring from the laptop (Foxglove or RViz, diagnostics, bag recording script); Pi CPU load check for the laptop fallback | W6-W7 | 2 | MM-6, MM-7 | Documented in README; CPU numbers in `results/` |
| MM-10 | Results tables script (moved from L-3): every README results table is generated from `results/` | W8 | 1 | the areas in section 7.4 | Every README table regenerates from `results/` |

Estimated sessions: MM 17, ZP 13-14 plus reviews and remote tuning help in
SP-10, SP 22 including the lead tasks. Most of SP's added sessions run on the
rover, where SP had to be present anyway.

## 6. Test protocols (fixed before any run)

SP copies these into `docs/decisions.md` in L-2; changing one later needs a
new decision entry. Every result file follows section 7.4.

| Test | Owner | Setup | Trials | Metrics |
|---|---|---|---|---|
| PID step response | SP | Wheels off the ground; steps to 25, 50 and 75% of max wheel speed (max: TODO(measure)) | 3 per step per wheel | Rise time, overshoot, steady-state error, computed by script from the log |
| Odometry drift | SP | Square path driven on odometry, CW and CCW; side length set by the room and recorded | 5 CW and 5 CCW, before and after calibration | Final position error against a floor mark; largest systematic error |
| Wi-Fi link | MM | Laptop and Pi; Twist-sized messages at 50 Hz with reliable QoS (like `/cmd_vel`) and LaserScan-sized at 10 Hz with best-effort QoS (like `/scan`'s subscribers); 5 min per run; round-trip through an echo node, so clocks need not match | 3 runs per RMW | Loss %, round-trip p50 and p95; the QoS is recorded per run, because with reliable QoS Wi-Fi loss shows up as resends and higher round-trip times, not lost messages |
| Link drop | MM (SP present) | Wheels off the ground at 50% wheel speed; causes: laptop Wi-Fi off during teleop, ESP32 USB unplugged, agent killed | 10 per cause | Stopped (yes/no), time to stop; pass only if every trial stops |
| Nav2 goals | ZP (sim), SP (real) | Fixed goal list per map, fixed start pose; success = `SUCCEEDED` within 120 s; sim and real use the same trial script and results format | Sim: 20 goals. Real: 10 goals. 1 attempt each | Success rate with Wilson 95% CI, time to goal, final position error: in sim against Gazebo's true pose, on the rover against floor marks |

## 7. Interfaces (L-1 turns this into `docs/interfaces.md`)

### 7.1 Packages

| Path | Owner | Contents |
|---|---|---|
| `src/rover_description/` | ZP | URDF/xacro, RViz config, display launch; `config/rover_geometry.yaml` (shared with SP) |
| `src/rover_gazebo/` | ZP | Worlds, `ros_gz_bridge` config, sim launch |
| `src/rover_base/` | ZP until ZP-3 merges, then SP (ZP reviews) | Base controller node (kinematics and odometry) and its tests |
| `src/rover_navigation/` | ZP (sim) and SP (rover) | slam_toolbox and Nav2 params, launch, saved maps, goal lists, goal trial script |
| `src/rover_calibration/` | SP | PID step tool, drift test and calibration scripts, plots |
| `firmware/` | SP | ESP32 PlatformIO project |
| `hardware/`, `docs/wiring.md` | SP | BOM, wiring diagram, photos |
| `src/rover_network/` | MM | Agent launch, DDS profiles, link monitor, network test scripts |
| `src/rover_bringup/` | MM | `robot.launch.py`, `sim.launch.py`, twist_mux config |
| `Dockerfile`, `docker/`, `.github/workflows/` | MM | Dev and CI image, CI jobs |

### 7.2 Frames and topics

Frames (REP 105): `map` → `odom` (slam_toolbox) → `base_link` (base
controller) → wheel links (robot_state_publisher) and `lidar_link` (URDF).
`base_link` is the midpoint between the drive wheels on the floor plane, x
forward, z up.

| Topic | Type | From → to | Rate |
|---|---|---|---|
| `/cmd_vel/teleop` | `geometry_msgs/Twist` | teleop → twist_mux (priority 100) | on demand |
| `/cmd_vel/nav` | `geometry_msgs/Twist` | Nav2 collision_monitor → twist_mux (priority 10) | on demand |
| `/e_stop` | `std_msgs/Bool` | operator → twist_mux lock (priority 255); `true` stops everything until `false` is sent | on change |
| `/link_lock` | `std_msgs/Bool` | link monitor → twist_mux lock (priority 255); `true` while `/wheel_states` is over 0.5 s old | 10 Hz |
| `/cmd_vel` | `geometry_msgs/Twist` | twist_mux → base controller (real) or DiffDrive (sim) | on demand |
| `/wheel_cmd` | `std_msgs/Float32MultiArray` | base controller → ESP32: `[left_rad_s, right_rad_s]` | 50 Hz |
| `/wheel_states` | `sensor_msgs/JointState` | ESP32 or Gazebo → base controller: `left_wheel_joint`, `right_wheel_joint`; position rad, velocity rad/s | 50 Hz |
| `/odom` and TF `odom`→`base_link` | `nav_msgs/Odometry` | base controller → slam_toolbox, Nav2 | 50 Hz |
| `/joint_states` | `sensor_msgs/JointState` | base controller → robot_state_publisher | 50 Hz |
| `/scan` | `sensor_msgs/LaserScan` | RPLIDAR driver or Gazebo → slam_toolbox, Nav2 | TODO(measure) |
| `/wheel_debug` | `std_msgs/Float32MultiArray` | ESP32 → PID tool: `[esp_time_s, l_target, l_meas, l_duty, r_target, r_meas, r_duty]` | 50 Hz |
| `/motor_config` | `std_msgs/Float32MultiArray` | PID tool → ESP32: `[kp, ki, kd, kff, max_accel]` | on demand |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | link monitor, twist_mux → diagnostic_aggregator on the laptop (MM-9) | 1 Hz |

Velocity commands are plain `Twist`; twist_mux needs `use_stamped: false`
(see the pitfalls in `docs/decisions.md`). The base controller sends
`/wheel_cmd` only while `/cmd_vel` is under 0.5 s old and sends zeros once it
goes stale, so the ESP32's own 0.5 s stop is a second, independent stop. QoS
and the serial baud rate are settled in L-1.

The link monitor has its own lock topic instead of sharing `/e_stop`: it
publishes "all clear" (`false`) ten times a second, which on `/e_stop` would
cancel an operator's stop within 0.1 s. With two locks, either one stops the
rover on its own. The `/link_lock` lock has a 0.5 s timeout in twist_mux, so
driving also stops if the monitor itself dies.

### 7.3 Shared geometry: `src/rover_description/config/rover_geometry.yaml`

Keys: `wheel_radius_m`, `wheel_separation_m`, `lidar_xyz_m`, `lidar_rpy_rad`,
chassis size, and `calibration: {wheel_diameter_ratio, wheelbase_scale}`
(both 1.0 until SP-7). SP writes the measured values (TODO(measure)); until
SP-5, ZP's values carry `placeholder: true`. The URDF and the base controller
read this file. Encoder ticks per wheel revolution live only in the firmware
config, because only the firmware converts ticks to radians.

The full key list and the calibration definitions (what each factor means and
how the base controller applies it) live only in `docs/interfaces.md`
section 5, so this plan and L-1 cannot drift apart.

### 7.4 Results files

`results/<area>/<run_id>.csv` with `<run_id>.json` beside it (commit SHA,
config path, date, driver initials, notes). Columns are only ever appended.

| Area | Columns | Owner |
|---|---|---|
| `pid_step` | `t_s, wheel, target_rad_s, measured_rad_s, duty` | SP |
| `odom_drift` | `trial, direction, calibrated, x_err_m, y_err_m, theta_err_deg` | SP |
| `network` | `run, rmw, msg, rate_hz, sent, received, rtt_p50_ms, rtt_p95_ms, reliability` | MM |
| `link_drop` | `trial, cause, stopped, stop_time_ms` | MM |
| `pi_cpu` | `t_s, name, pid, cpu_core_percent, rss_mb` | MM |
| `nav_goals` | `trial, env, goal_x_m, goal_y_m, result, time_s, final_error_m` | ZP (sim), SP (real) |

`network.reliability` is `reliable` or `best_effort`. `pi_cpu.cpu_core_percent`
is percent of one core, so 400 means all four cores of the Pi 5 are busy; it
is the data behind decision 7. Sim and real `nav_goals` files use the same
columns, so ZP-11 can compare them.

## 8. Can start now, gates and risks

- **Start now, no hardware:** SP merges the setup PR, approves this plan,
  then L-1, SP-1, SP-2. MM: MM-1 (when MM says yes), MM-2. ZP: ZP-1 with
  placeholder geometry.
- **Hardware gate (SP-1, W1):** if parts must be ordered, SP-3 and every task
  marked "rover" slide by the delivery time; sim, CI and firmware native work
  do not.
- **Pi gate:** MM-3, MM-4 (Pi part), SP-8 and everything after them wait for
  the Pi. Until then the agent runs on the laptop.
- **Nav2 in sim** aborted goals in the pre-kickoff draft for an unknown
  reason; ZP-5 has three sessions for it.
- **Pi CPU:** if slam_toolbox and Nav2 don't keep up on the Pi, use the
  laptop fallback (decision 7).
- **Holidays (W4-W5):** physical tasks there may slip; the W8 buffer absorbs
  one week.
- **SP's load (W5-W8):** every rover task is SP's now, so a slip in SP-3 or
  SP-4 moves SP-8 to SP-11 with it. SP-11's covariances and SP-10's first
  tuning pass go into the W8 buffer first; real Nav2 goal trials can slide
  into W9.
