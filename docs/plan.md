# P3 ros2-rover plan

**Version 2, 2026-11-29.** MM wrote this replan; it replaces the first draft.
SP (lead) approves it in this PR, and no GitHub issues are created before
then. Weeks start on Mondays: W1 is the week of 2026-11-30, and W9 ends on
2027-01-29. Session counts are rough planning estimates, not measurements.

## 1. What we ship by the end of W9

1. One command brings up the full stack on the rover
   (`ros2 launch rover_bringup robot.launch.py`) and one in Gazebo
   (`sim.launch.py`). Laptop, CI and Pi use the same Docker image.
2. The rover maps a real room with slam_toolbox and drives to goals with
   Nav2, in sim and on the real rover.
3. Measured results, written by scripts to `results/`: PID step response,
   odometry drift before and after calibration, Wi-Fi latency and loss,
   link-drop stop time, Nav2 goal success with trial count and 95% CI.
4. README with wiring, PID plots, results tables generated from `results/`,
   one section per owner, "What failed and how I fixed it" and a demo GIF.
5. CI green on every PR: lint, secret scan, colcon tests, firmware native
   tests and a headless sim smoke test.

## 2. Who does what

| Person | Owns in P3 | In one line |
|---|---|---|
| MM | Networking, CI and Docker | Everything between machines and around the build: Docker, CI, Pi setup, micro-ROS agent, DDS over Wi-Fi, link-drop safety, remote monitoring, the bringup launch files |
| ZP | URDF, simulation, SLAM and Nav2 | Everything the robot computes: URDF, Gazebo, the base controller (kinematics and odometry), lidar driver, slam_toolbox, Nav2 |
| SP | Lead; hardware, firmware, drift tests | Everything physical: parts, build, wiring, ESP32 firmware and PID, measured geometry, drift tests and calibration. Plus the lead's jobs: interfaces, test protocols, weekly status, merges, final README |

Default reviewers (never the workstream owner): ZP reviews MM's PRs (the
bringup launches ZP's nodes), SP reviews ZP's PRs (the base controller uses
SP's calibration), MM reviews SP's PRs (the firmware talks to MM's agent).
All three review interface changes.

## 3. Decisions this plan makes

**Proposed**; SP accepts them by merging this PR. They answer the first
draft's open questions.

1. **Kinematics run on the Pi, not the ESP32.** The ESP32 only runs the
   wheel-speed PID: it takes `/wheel_cmd` in rad/s and publishes
   `/wheel_states`. ZP's base controller turns `/cmd_vel` into wheel speeds
   and wheel states into `/odom`. Why: wheel radius, wheel separation and the
   calibration factors live in one YAML file, changing them needs no
   reflash, and the firmware stays small and unit-testable. The ESP32 keeps
   the 0.5 s stop: no `/wheel_cmd` for 0.5 s means motors off.
2. **The base controller is ZP's.** It runs the same in sim and on the
   rover and feeds SLAM and Nav2, so ZP can build and test it in sim before
   the hardware exists. SP owns the physical side: encoders, measured
   geometry, the drift tests and the calibration factors the controller
   reads.
3. **`rover_bringup` is MM's.** It wires the agent, twist_mux and link
   monitor together with ZP's nodes.
4. **The lidar driver on the Pi is ZP's**, run remotely over SSH; it sends no
   motor commands. SP mounts and wires the lidar.
5. **Sim shares the odometry path.** Gazebo's DiffDrive moves the robot, but
   its odom TF is off; Gazebo's wheel joint states are bridged to
   `/wheel_states`, and ZP's base controller publishes `/odom` as on the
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
| W5 (Dec 28) | MM-7 robot launch; MM-8 link-drop starts | ZP-5 sim goal trials done; ZP-7 lidar on the Pi | SP-6 PID tuning |
| W6 (Jan 4) | MM-8 link-drop tests (with SP) | ZP-6 sim smoke CI; ZP-8 real-room map (with SP) | SP-7 drift test before calibration |
| W7 (Jan 11) | MM-9 monitoring and Pi CPU check | ZP-9 Nav2 tuning on the rover (with SP) | SP-7 calibration and drift test after |
| W8 (Jan 18) | Buffer and fixes | ZP-9 real goal trials | L-3 results tables script |
| W9 (Jan 25) | README section, "What failed" entries | README section, "What failed" entries | L-3 final README, demo GIF, `v1.0` tag |

## 5. Tasks (each becomes one GitHub issue)

"Rover" means SP is present, because motor commands run only with the
physical owner there. Labels: `owner:<initials>`, the `ws:` label in each
heading, `type:<type>`, and `blocked` while a blocker is open.

### SP, lead tasks: `ws:lead`

| ID | Task | Week | Sessions | Blocked by | Done when |
|---|---|---|---|---|---|
| L-1 | `docs/interfaces.md` from section 7 | W1 | 1 | setup PR | Merged with review from MM and ZP |
| L-2 | Test protocols from section 6 into `docs/decisions.md` | W2 | 1 | this plan | One dated entry per test, before any run |
| L-3 | Results tables script; final README; demo GIF; `v1.0` tag | W8-W9 | 2 | all results | Every README table regenerates from `results/` |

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

### ZP: `ws:sim-nav`

| ID | Task | Week | Sessions | Blocked by | Done when |
|---|---|---|---|---|---|
| ZP-1 | URDF from `rover_geometry.yaml` (placeholders until SP-5), RViz display launch, URDF test | W1 | 1-2 | - (uses the L-1 draft) | `check_urdf` passes in CI; RViz shows the model |
| ZP-2 | Gazebo Harmonic world, DiffDrive, lidar, `ros_gz_bridge` (wheel joint states to `/wheel_states`); teleop in sim | W2 | 2 | ZP-1 | Teleop moves the sim rover |
| ZP-3 | Base controller: `/cmd_vel` to `/wheel_cmd` (zeros after 0.5 s without `/cmd_vel`); `/wheel_states` to `/odom`, TF and `/joint_states`; reads geometry and calibration from the YAML; unit tests | W2-W3 | 2 | L-1 | Unit tests pass; drives the sim rover's odometry |
| ZP-4 | slam_toolbox in sim; save a map | W3 | 1 | ZP-2, ZP-3 | Map saved from a teleop run |
| ZP-5 | Nav2 in sim; find why the pre-kickoff draft's goals aborted; goal trial script | W4-W5 | 3 | ZP-4, L-2 | `results/nav_goals/` file with env=sim |
| ZP-6 | Headless sim smoke test script and its CI job | W6 | 1 | ZP-5, MM-2 | CI fails if `/scan`, `/odom`, `/map` or a Nav2 goal fails |
| ZP-7 | RPLIDAR driver on the Pi; `/scan` matches the URDF mount | W5 | 1 | MM-3, SP-3 | `/scan` lines up with walls in RViz |
| ZP-8 | Real-room map with slam_toolbox | W6 | 1 | ZP-7, SP-4, MM-7 | Map saved; rover |
| ZP-9 | Nav2 tuning on the rover; real goal trials | W7-W8 | 3 | ZP-8, SP-7 calibration applied | `results/nav_goals/` file with env=real; rover |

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

Estimated sessions: MM 16, ZP 15-16, SP 17 including the lead tasks.

## 6. Test protocols (fixed before any run)

SP copies these into `docs/decisions.md` in L-2; changing one later needs a
new decision entry. Every result file follows section 7.4.

| Test | Owner | Setup | Trials | Metrics |
|---|---|---|---|---|
| PID step response | SP | Wheels off the ground; steps to 25, 50 and 75% of max wheel speed (max: TODO(measure)) | 3 per step per wheel | Rise time, overshoot, steady-state error, computed by script from the log |
| Odometry drift | SP | Square path driven on odometry, CW and CCW; side length set by the room and recorded | 5 CW and 5 CCW, before and after calibration | Final position error against a floor mark; largest systematic error |
| Wi-Fi link | MM | Laptop and Pi; Twist-sized messages at 50 Hz and LaserScan-sized at 10 Hz; 5 min per run; round-trip through an echo node, so clocks need not match | 3 runs per RMW | Loss %, round-trip p50 and p95 |
| Link drop | MM (SP present) | Wheels off the ground at 50% wheel speed; causes: laptop Wi-Fi off during teleop, ESP32 USB unplugged, agent killed | 10 per cause | Stopped (yes/no), time to stop; pass only if every trial stops |
| Nav2 goals | ZP | Fixed goal list per map, fixed start pose; success = `SUCCEEDED` within 120 s | Sim: 20 goals. Real: 10 goals. 1 attempt each | Success rate with Wilson 95% CI, time to goal, final position error |

## 7. Interfaces (L-1 turns this into `docs/interfaces.md`)

### 7.1 Packages

| Path | Owner | Contents |
|---|---|---|
| `src/rover_description/` | ZP | URDF/xacro, RViz config, display launch; `config/rover_geometry.yaml` (shared with SP) |
| `src/rover_gazebo/` | ZP | Worlds, `ros_gz_bridge` config, sim launch |
| `src/rover_base/` | ZP | Base controller node (kinematics and odometry) and its tests |
| `src/rover_navigation/` | ZP | slam_toolbox and Nav2 params, launch, saved maps, goal trial script |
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
| `/e_stop` | `std_msgs/Bool` | operator or link monitor → twist_mux lock (priority 255) | on change |
| `/cmd_vel` | `geometry_msgs/Twist` | twist_mux → base controller (real) or DiffDrive (sim) | on demand |
| `/wheel_cmd` | `std_msgs/Float32MultiArray` | base controller → ESP32: `[left_rad_s, right_rad_s]` | 50 Hz |
| `/wheel_states` | `sensor_msgs/JointState` | ESP32 or Gazebo → base controller: `left_wheel_joint`, `right_wheel_joint`; position rad, velocity rad/s | 50 Hz |
| `/odom` and TF `odom`→`base_link` | `nav_msgs/Odometry` | base controller → slam_toolbox, Nav2 | 50 Hz |
| `/joint_states` | `sensor_msgs/JointState` | base controller → robot_state_publisher | 50 Hz |
| `/scan` | `sensor_msgs/LaserScan` | RPLIDAR driver or Gazebo → slam_toolbox, Nav2 | TODO(measure) |
| `/wheel_debug` | `std_msgs/Float32MultiArray` | ESP32 → PID tool: `[esp_time_s, l_target, l_meas, l_duty, r_target, r_meas, r_duty]` | 50 Hz |
| `/motor_config` | `std_msgs/Float32MultiArray` | PID tool → ESP32: `[kp, ki, kd, kff, max_accel]` | on demand |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | link monitor → monitoring | 1 Hz |

Velocity commands are plain `Twist`; twist_mux needs `use_stamped: false`
(see the pitfalls in `docs/decisions.md`). The base controller sends
`/wheel_cmd` only while `/cmd_vel` is under 0.5 s old and sends zeros once it
goes stale, so the ESP32's own 0.5 s stop is a second, independent stop. QoS
and the serial baud rate are settled in L-1.

### 7.3 Shared geometry: `src/rover_description/config/rover_geometry.yaml`

Keys: `wheel_radius_m`, `wheel_separation_m`, `lidar_xyz_m`, `lidar_rpy_rad`,
chassis size, and `calibration: {wheel_diameter_ratio, wheelbase_scale}`
(both 1.0 until SP-7). SP writes the measured values (TODO(measure)); until
SP-5, ZP's values carry `placeholder: true`. The URDF and the base controller
read this file. Encoder ticks per wheel revolution live only in the firmware
config, because only the firmware converts ticks to radians.

### 7.4 Results files

`results/<area>/<run_id>.csv` with `<run_id>.json` beside it (commit SHA,
config path, date, driver initials, notes). Columns are only ever appended.

| Area | Columns | Owner |
|---|---|---|
| `pid_step` | `t_s, wheel, target_rad_s, measured_rad_s, duty` | SP |
| `odom_drift` | `trial, direction, calibrated, x_err_m, y_err_m, theta_err_deg` | SP |
| `network` | `run, rmw, msg, rate_hz, sent, received, rtt_p50_ms, rtt_p95_ms` | MM |
| `link_drop` | `trial, cause, stopped, stop_time_ms` | MM |
| `nav_goals` | `trial, env, goal_x_m, goal_y_m, result, time_s, final_error_m` | ZP |

## 8. Can start now, gates and risks

- **Start now, no hardware:** SP merges the setup PR, approves this plan,
  then L-1, SP-1, SP-2. MM: MM-1 (when MM says yes), MM-2. ZP: ZP-1 with
  placeholder geometry.
- **Hardware gate (SP-1, W1):** if parts must be ordered, SP-3 and every task
  marked "rover" slide by the delivery time; sim, CI and firmware native work
  do not.
- **Pi gate:** MM-3, MM-4 (Pi part), ZP-7 and everything after them wait for
  the Pi. Until then the agent runs on the laptop.
- **Nav2 in sim** aborted goals in the pre-kickoff draft for an unknown
  reason; ZP-5 has three sessions for it.
- **Pi CPU:** if slam_toolbox and Nav2 don't keep up on the Pi, use the
  laptop fallback (decision 7).
- **Holidays (W4-W5):** physical tasks there may slip; the W8 buffer absorbs
  one week.
