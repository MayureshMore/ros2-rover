# P3 ros2-rover plan

**Draft for team review**, written by MM on 2026-11-29. The lead (SP) approves
it; no GitHub issues are created until then. Weeks are rough and count from
the week of 2026-11-30.

Goal: the rover maps a room with slam_toolbox and drives to goals with Nav2,
in Gazebo and on the real robot. Every number in the README comes from a
script that writes to `results/`.

## 1. Milestones

| # | Milestone | Weeks | Done when | Depends on |
|---|---|---|---|---|
| M0 | Setup and interfaces | 1 | Setup PR and interfaces PR merged; repo on GitHub with branch protection; issues created | - |
| M1 | Foundations, in parallel | 1-3 | ZP: rover drives and maps in Gazebo. SP: firmware drives the motors on the bench. MM: Docker image, Pi on Jazzy, laptop and Pi talk over Wi-Fi, agent built | Parts on hand (SP), Pi (MM) |
| M2 | Real base | 3-5 | Pi and ESP32 linked over micro-ROS; odometry node runs; PID tuned with step plots; geometry measured; a dropped link stops the motors | M1 |
| M3 | Drift tests and real map | 5-6 | Odometry drift results in `results/`; lidar on the Pi; slam_toolbox map of a real room | M2 |
| M4 | Nav2 on the real rover | 6-8 | Nav2 tuned; goal trials with a trial count and confidence interval in `results/` | M3 (team rule: real Nav2 tuning waits for working odometry) |
| M5 | Results and docs | 8-9 | README with wiring, PID plots, results tables generated from `results/`, "What failed and how I fixed it", demo GIF | M4 |

Sim Nav2 work (ZP) runs from M1 and does not wait for hardware.

## 2. Packages and owners

| Path | Owner | Contents |
|---|---|---|
| `src/rover_description/` | ZP | URDF/xacro, RViz config, display launch; `config/rover_geometry.yaml` (shared with SP) |
| `src/rover_gazebo/` | ZP | Gazebo Harmonic worlds, `ros_gz_bridge` config, sim launch |
| `src/rover_navigation/` | ZP | slam_toolbox and Nav2 params, launch files, saved maps |
| `src/rover_base/` | SP | Odometry node, PID step-test and drift-test tools |
| `firmware/` | SP | ESP32 PlatformIO project (micro-ROS, motors, encoders, PID) |
| `hardware/`, `docs/wiring.md` | SP | BOM, wiring diagram, photos |
| `src/rover_network/` | MM | micro-ROS agent launch, DDS profiles, link monitor node, network tests |
| `src/rover_bringup/` | MM (lead to confirm) | One launch file for the real robot and one for sim; twist_mux config |
| `Dockerfile`, `docker/`, `.github/workflows/` | MM | Dev and CI image, CI jobs |

## 3. Interfaces (to agree first, in `docs/interfaces.md`)

These let the three workstreams run in parallel. Everything here is a
proposal for the interfaces PR; numbers that need measuring are
`TODO(measure)`.

### 3.1 Frames (REP 105)

`map` → `odom` (slam_toolbox) → `base_link` (odometry node, SP) → wheel
links (robot_state_publisher from `/joint_states`) and `lidar_link` (URDF,
ZP). `base_link` is the midpoint between the drive wheels on the floor plane,
x forward, z up.

### 3.2 Topics

| Topic | Type | From → to | Rate |
|---|---|---|---|
| `/cmd_vel/teleop` | `geometry_msgs/Twist` | teleop → twist_mux (priority 100) | on demand |
| `/cmd_vel/nav` | `geometry_msgs/Twist` | Nav2 collision_monitor → twist_mux (priority 10) | on demand |
| `/e_stop` | `std_msgs/Bool` | operator → twist_mux lock (priority 255) | on change |
| `/cmd_vel` | `geometry_msgs/Twist` | twist_mux → ESP32 (real) or Gazebo DiffDrive (sim) | on demand |
| `/wheel_states` | `sensor_msgs/JointState` | ESP32 (real) or Gazebo (sim) → odometry node | 50 Hz |
| `/odom` + TF `odom`→`base_link` | `nav_msgs/Odometry` | odometry node → slam_toolbox, Nav2 | 50 Hz |
| `/joint_states` | `sensor_msgs/JointState` | odometry node → robot_state_publisher | 50 Hz |
| `/scan` | `sensor_msgs/LaserScan` | RPLIDAR driver (real) or Gazebo (sim) → slam_toolbox, Nav2 | TODO(measure) |
| `/map` | `nav_msgs/OccupancyGrid` | slam_toolbox → Nav2, RViz | slam default |
| `/wheel_debug` | `std_msgs/Float32MultiArray` | ESP32 → PID tools | 50 Hz |
| `/motor_config` | `std_msgs/Float32MultiArray` | PID tools → ESP32 | on demand |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | link monitor → monitoring | 1 Hz |

- `/wheel_states`: joint names `left_wheel_joint`, `right_wheel_joint`;
  position in rad (cumulative), velocity in rad/s.
- `/wheel_debug` layout: `[esp_time_s, l_target, l_meas, l_duty, r_target,
  r_meas, r_duty]`, velocities in rad/s, duty from -1 to 1.
- `/motor_config` layout: `[kp, ki, kd, kff, max_accel]`.
- Plain `Twist`, not `TwistStamped`: twist_mux needs `use_stamped: false`
  (see the pitfalls in `docs/decisions.md`).
- Sim runs SP's odometry node too, with Gazebo's own odom TF turned off, so
  sim and real share one odometry path.

### 3.3 Shared geometry: `src/rover_description/config/rover_geometry.yaml`

Keys: `wheel_radius_m`, `wheel_separation_m`, `encoder_ticks_per_wheel_rev`,
`lidar_xyz_m`, `lidar_rpy_rad`, chassis size. SP measures them
(TODO(measure)); until then ZP uses values marked `placeholder: true`. The
URDF and the odometry node read this file; a CI check keeps the firmware's
constants in sync with it.

### 3.4 Pi to ESP32 link

micro-ROS over USB serial first, Wi-Fi (UDP) as the option MM tests. Agent on
the Pi; the ESP32 shows up as `/dev/esp32` through a udev rule. Baud rate and
QoS decided in the interfaces PR. Safety on the ESP32: motors stop if no
`/cmd_vel` arrives for 0.5 s or the agent stops answering pings, then it
reconnects.

### 3.5 Results files

`results/<area>/<run_id>.csv` with a `<run_id>.json` beside it (commit SHA,
config path, date, driver initials, notes). Columns are only ever appended.

| Area | Columns | Owner |
|---|---|---|
| `pid_step` | `t_s, wheel, target_rad_s, measured_rad_s, duty` | SP |
| `odom_drift` | `trial, direction, x_err_m, y_err_m, theta_err_deg` | SP |
| `network` | `test, transport, rate_hz, sent, received, latency_p50_ms, latency_p95_ms` | MM |
| `link_drop` | `trial, link, cause, stop_latency_ms` | MM |
| `nav_goals` | `trial, env, goal_x_m, goal_y_m, result, time_s, final_error_m` | ZP |

Trial counts and pass criteria for each area are decided in
`docs/decisions.md` before the runs (team rule).

## 4. Issues

IDs are draft numbers; "blocked by" becomes `#` links when the issues are
created. Labels: `owner:<initials>`, the `ws:` label below, `type:<type>`.
"Rover" means the physical owner (SP) is present, because motor commands run
only with her there.

### Lead (SP): `ws:lead`

| ID | Issue | Blocked by | Done when |
|---|---|---|---|
| P-01 | Interfaces doc `docs/interfaces.md` from section 3 | setup PR | Merged with review from MM and ZP |
| P-02 | Final README pass (wiring, plots, results, what failed) | P-14, P-17, P-20, P-27 | README tables come only from P-14's script |

### MM: `ws:networking-ci`

| ID | Issue | Blocked by | Done when |
|---|---|---|---|
| P-03 | GitHub labels, milestones, branch protection | MM's yes | Settings match team rules section 3 |
| P-04 | Dev and CI Docker image (Jazzy, Gazebo Harmonic, deps) | - | CI build-test job runs in it; builds on arm64 and amd64 |
| P-05 | CI job: firmware build and native tests | P-15 | CI builds the ESP32 env and runs `pio test -e native` |
| P-06 | Pi 5 setup script (Ubuntu 24.04, Jazzy, SSH, hostname) | Pi on hand | Fresh SD card to working `ros2 doctor` with the script alone |
| P-07 | DDS over Wi-Fi, laptop and Pi; network test script | P-06 | Teleop from the laptop works; `results/network/` file |
| P-08 | micro-ROS agent on the Pi (build, launch, udev, service) | P-06; checked with P-16 | Agent starts on boot; ESP32 topics visible from the laptop |
| P-09 | Link-drop handling: twist_mux timeouts and e-stop lock, link monitor, stop-latency tests | P-08, P-16; rover | Motors stop for Wi-Fi drop and serial unplug; `results/link_drop/` file |
| P-10 | Remote access and monitoring (RViz or Foxglove, diagnostics, bag recording) | P-07 | Documented in README; works from the laptop |
| P-11 | `rover_bringup`: one launch file each for robot and sim | P-08, P-19, P-23, P-25 | One command brings up the full stack in each |
| P-12 | CI job: headless Gazebo smoke test | P-24 | CI fails if `/scan`, `/odom`, `/map` or a Nav2 goal fails in sim |
| P-14 | Results tables script (`results/` to README tables) | P-01 | Script regenerates every README table |

### ZP: `ws:sim-nav`

| ID | Issue | Blocked by | Done when |
|---|---|---|---|
| P-21 | URDF from `rover_geometry.yaml`, RViz display, URDF test | P-01 | `check_urdf` passes in CI; RViz shows the model |
| P-22 | Gazebo world, DiffDrive, lidar, `ros_gz_bridge`; teleop in sim | P-21 | Teleop through twist_mux moves the sim rover |
| P-23 | slam_toolbox in sim; save a map | P-22 | Map saved from a teleop run |
| P-24 | Nav2 in sim, goal trial script, sim smoke script | P-23 | Goals reached in sim; `results/nav_goals/` file (env=sim) |
| P-25 | RPLIDAR driver on the Pi, `/scan` matches the URDF mount | P-06, P-13 | `/scan` lines up with walls in RViz |
| P-26 | Real-room map with slam_toolbox | P-25, P-19, P-08; rover | Map saved; drive log in the PR |
| P-27 | Nav2 tuning on the real rover; goal trials | P-26, P-20; rover | `results/nav_goals/` file (env=real) with trial count and CI |

### SP: `ws:hardware-firmware`

| ID | Issue | Blocked by | Done when |
|---|---|---|---|
| P-13 | BOM, chassis build, `docs/wiring.md`, labelled power supplies | parts on hand | Wiring diagram and photos merged |
| P-15 | Firmware skeleton: PlatformIO, motors, encoders; kinematics and PID as plain code with native tests | - | `pio test -e native` passes; builds for the ESP32 |
| P-16 | micro-ROS firmware: `/cmd_vel` in, `/wheel_states` at 50 Hz, 0.5 s stop, reconnect | P-15, P-01 | Bench test on the rover with wheels off the ground |
| P-17 | PID tuning: step-response tool and plots | P-13, P-16; rover | `results/pid_step/` files and plots |
| P-18 | Measure geometry; fill `rover_geometry.yaml`; firmware sync check | P-13 | Measured values replace placeholders; CI check passes |
| P-19 | Odometry node: `/wheel_states` to `/odom`, TF, `/joint_states`; unit tests | P-01 | Unit tests pass; works in sim with P-22 |
| P-20 | Odometry drift tests (square path, CW and CCW) and calibration | P-17, P-18, P-19; rover | `results/odom_drift/` files before and after calibration |

## 5. What can start now

- **Now, no hardware:** P-01 (SP), P-03 when MM says yes and P-04 (MM), P-15 (SP), and P-21 once P-01 is merged (ZP).
- **After P-01:** P-19 (SP), P-21 to P-24 (ZP), P-14 (MM).
- **Wait on hardware:** P-06 (Pi), P-13 (parts), then P-16 bench tests and
  everything marked "rover".
- **Wait on other workstreams:** P-05 on P-15; P-09 on P-08 and P-16; P-12
  on P-24; P-26 and P-27 on SP's odometry.

## 6. Open questions for the team

1. Which parts are on hand (motors and encoders, motor driver, battery,
   lidar model, Pi)? TODO(SP).
2. Who owns `rover_bringup`? Proposed: MM, because it wires the agent,
   twist_mux and link-drop pieces together. SP decides.
3. Sim odometry: use SP's odometry node in sim (proposed) or Gazebo's own?
4. Trial counts and pass criteria for PID, drift, link-drop and Nav2 tests.
