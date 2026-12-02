# Interfaces

**Draft (L-1), 2026-11-30.** Plan section 7 turned into the reference every
package builds against. It was checked against the code already on the draft
branches: `zp/feat/urdf` (#6), `zp/feat/base-controller` (#8),
`zp/feat/gazebo` (#9), `zp/feat/slam-sim` (#10), `mm/feat/microros-agent` (#2)
to `mm/feat/network-rtt-test` (#5), and `sp/feat/firmware-skeleton`.

Changing anything here needs a PR reviewed by all three (`CODEOWNERS`).
Numbers not measured yet are `TODO(measure)`.

## 1. Packages and owners

| Path | Owner | Contents |
|---|---|---|
| `src/rover_description/` | ZP | URDF/xacro, RViz config, display launch; `config/rover_geometry.yaml` (shared with SP, section 5) |
| `src/rover_gazebo/` | ZP | Worlds, `ros_gz_bridge` config, sim launch |
| `src/rover_base/` | SP and ZP | Base controller (kinematics and odometry) and its tests. ZP wrote it (ZP-3); SP owns changes after #8 merges (SP-11). Each reviews the other's PRs. |
| `src/rover_navigation/` | ZP and SP | slam_toolbox and Nav2 params, launch, saved maps, goal trial script. ZP: sim config and trials (ZP-4, ZP-5); SP: real-room map and Nav2 on the rover (SP-9, SP-10). |
| `src/rover_calibration/` | SP | PID step tool, drift test and calibration scripts, plots |
| `firmware/` | SP | ESP32 PlatformIO project |
| `hardware/`, `docs/wiring.md` | SP | BOM, wiring diagram, photos |
| `src/rover_network/` | MM | Agent launch, DDS profiles, link monitor, network test scripts |
| `src/rover_bringup/` | MM | `robot.launch.py`, `sim.launch.py`, twist_mux config |
| `Dockerfile`, `docker/`, `scripts/pi/`, `.github/workflows/` | MM | Images, Pi setup, CI jobs |

## 2. Frames

REP 105. There is no `base_footprint`.

```
map --> odom --> base_link --> left_wheel_link, right_wheel_link
                           \--> lidar_link
```

| Transform | Published by | Rate |
|---|---|---|
| `map` → `odom` | slam_toolbox (`transform_publish_period: 0.02`) | 50 Hz |
| `odom` → `base_link` | base controller, from `/wheel_states` (real and sim) | with each `/wheel_states` |
| `base_link` → wheel links | robot_state_publisher, from `/joint_states` | with each `/joint_states` |
| `base_link` → `lidar_link` | robot_state_publisher (fixed joint from `lidar_xyz_m`, `lidar_rpy_rad`) | static |

`base_link` is the midpoint between the drive wheels on the floor plane, x
forward, z up. `/scan` has `frame_id: lidar_link`, from the RPLIDAR driver and
from Gazebo alike. In sim, Gazebo DiffDrive's own odometry and TF are not
bridged (plan decision 5).

## 3. Topics

QoS: every topic below uses the ROS 2 default (reliable, keep last 10,
volatile) unless the row says otherwise. A best-effort subscriber receives
from a reliable publisher, never the other way round, so any subscriber may
choose best effort; no publisher may.

| Topic | Type | From → to | Rate | Notes |
|---|---|---|---|---|
| `/cmd_vel/teleop` | `geometry_msgs/Twist` | teleop → twist_mux (priority 100) | on demand | |
| `/cmd_vel/nav` | `geometry_msgs/Twist` | Nav2 collision_monitor → twist_mux (priority 10) | on demand | |
| `/e_stop` | `std_msgs/Bool` | operator → twist_mux lock (priority 255) | on change | `true` stops everything until `false` is sent |
| `/link_lock` | `std_msgs/Bool` | link monitor → twist_mux lock (priority 255) | 10 Hz | `true` while `/wheel_states` is over 0.5 s old; the lock has a 0.5 s timeout, so driving also stops if the monitor dies. Separate from `/e_stop` so the monitor's "all clear" never cancels an operator stop. |
| `/cmd_vel` | `geometry_msgs/Twist` | twist_mux → base controller (real); also bridged to Gazebo DiffDrive (sim) | on demand | Plain `Twist`; twist_mux `use_stamped: false` |
| `/wheel_cmd` | `std_msgs/Float32MultiArray` | base controller → ESP32 | 50 Hz, always | `[left_rad_s, right_rad_s]`; zeros once `/cmd_vel` is over 0.5 s old (section 4) |
| `/wheel_states` | `sensor_msgs/JointState` | ESP32 (real) or Gazebo (sim) → base controller | 50 Hz | Section 4 |
| `/odom` | `nav_msgs/Odometry` | base controller → slam_toolbox, Nav2 | with each `/wheel_states` | `odom` → `base_link` |
| `/joint_states` | `sensor_msgs/JointState` | base controller → robot_state_publisher | with each `/wheel_states` | |
| `/scan` | `sensor_msgs/LaserScan` | RPLIDAR driver or Gazebo → slam_toolbox, Nav2 | TODO(measure) | `frame_id: lidar_link`; subscribers use best effort (sensor data QoS) |
| `/wheel_debug` | `std_msgs/Float32MultiArray` | ESP32 → PID step tool | 50 Hz | `[esp_time_s, l_target, l_meas, l_duty, r_target, r_meas, r_duty]`; targets and speeds in rad/s, duty in [-1, 1] |
| `/motor_config` | `std_msgs/Float32MultiArray` | PID step tool → ESP32 | on demand | `[kp, ki, kd, kff, max_accel]`; section 4 |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | link monitor, twist_mux → diagnostic_aggregator on the laptop (MM-9) | 1 Hz | |
| `/clock` | `rosgraph_msgs/Clock` | Gazebo → all nodes | sim only | Nodes run with `use_sim_time: true` in sim |

## 4. ESP32 link

### Transport

| Setting | Value | Where it is set |
|---|---|---|
| Transport | USB serial to the Pi. UDP over Wi-Fi is not used: the ESP32 sits on the rover next to the Pi. | firmware, agent |
| Device | `/dev/esp32` (udev symlink from `scripts/pi/setup.sh` with `ROVER_ESP32_USB_ID`); `/dev/ttyUSB0` on a bench laptop | Pi setup (MM-3) |
| Baud rate | **460800** | firmware (SP-4) and `ROVER_AGENT_BAUD=460800` (agent service) or `docker/agent.sh serial DEVICE 460800` |
| UDP port | 8888, the agent default, if UDP is ever used | |

Why 460800: the ESP32 sends about 9 KB/s (`/wheel_states` ≈ 130 B and
`/wheel_debug` ≈ 50 B per message after XRCE framing, both at 50 Hz; an
estimate from message sizes, not a measurement). 115200 baud carries about
11.5 KB/s, which would run the link near 80% before reliable-stream
acknowledgements. SP-4 checks the real rates with `ros2 topic hz`.

### Rules for the firmware and the base controller

- **Wheel sign:** a positive wheel speed or position change, on either wheel,
  moves the rover forward. Both `/wheel_cmd` and `/wheel_states` use it. The
  firmware's per-wheel encoder and motor signs (`firmware/include/config.h`)
  exist to make this true.
- **`/wheel_states` contents:** `name = [left_wheel_joint, right_wheel_joint]`;
  `position` in rad, cumulative since the ESP32 booted; `velocity` in rad/s;
  `effort` empty.
- **Timestamps:** the firmware syncs time with the agent
  (`rmw_uros_sync_session`) and stamps `/wheel_states` with the synced time.
  Until the first sync succeeds it leaves the stamp at zero, and the base
  controller uses its receive time. It never stamps with the ESP32's own
  uptime, which would put odometry decades in the past.
- **Two independent stops:** the base controller publishes `/wheel_cmd` at
  50 Hz all the time, with zeros once `/cmd_vel` is stale. The firmware
  feeds its 0.5 s watchdog on every `/wheel_cmd` message, zeros included. So
  the ESP32 stop trips only when the base controller, the agent or the link
  is gone, and then the motors brake.
- **`/motor_config`:** applies to both wheels. `max_accel` is in rad/s²; 0
  means no limit. The firmware resets each PID's integral when new gains
  arrive. Gains are not stored: after a reboot the firmware uses its
  `config.h` defaults.
- **Reconnect:** when the agent goes away the firmware brakes, then recreates
  its node and entities once the agent answers again.

## 5. Shared geometry: `src/rover_description/config/rover_geometry.yaml`

The URDF and the base controller read this file; no other file holds these
numbers. All lengths in metres, angles in radians. Until SP-5 the values are
ZP's placeholders and the file says `placeholder: true`.

| Key | Owner | Used by |
|---|---|---|
| `placeholder` | SP removes it in SP-5 | readers may warn while true |
| `wheel_radius_m`, `wheel_separation_m` | SP measures (SP-5) | URDF, base controller |
| `wheel_width_m`, `wheel_mass_kg` | SP measures (SP-5) | URDF |
| `chassis_length_m`, `chassis_width_m`, `chassis_height_m`, `chassis_x_offset_m`, `chassis_bottom_z_m`, `chassis_mass_kg` | SP measures (SP-3/SP-5) | URDF |
| `caster_x_m`, `caster_radius_m`, `caster_mass_kg` | SP measures (SP-5) | URDF |
| `lidar_xyz_m`, `lidar_rpy_rad`, `lidar_mass_kg` | SP measures the mount (SP-3) | URDF (`base_link` → `lidar_link`) |
| `calibration.wheel_diameter_ratio` | SP computes (SP-7); 1.0 until then | base controller only |
| `calibration.wheelbase_scale` | SP computes (SP-7); 1.0 until then | base controller only |

Calibration definitions (UMBmark, Borenstein and Feng 1996), as implemented in
`rover_base/kinematics.py`:

- `wheel_diameter_ratio` E_d = D_right / D_left. The radii are scaled so their
  mean stays the nominal radius: r_left = r · 2 / (E_d + 1),
  r_right = r · 2 / (1 / E_d + 1).
- `wheelbase_scale` E_b: effective separation = `wheel_separation_m` · E_b.

The URDF always uses the nominal values. Encoder ticks per wheel revolution
live only in the firmware config, because only the firmware turns ticks into
radians.

## 6. Results files

`results/<area>/<run_id>.csv`, with `<run_id>.json` beside it holding
`commit_sha`, `config_path`, `date`, `driver` (initials) and `notes`. Columns
are only ever appended, never renamed or reordered.

| Area | Columns | Owner |
|---|---|---|
| `pid_step` | `t_s, wheel, target_rad_s, measured_rad_s, duty` | SP |
| `odom_drift` | `trial, direction, calibrated, x_err_m, y_err_m, theta_err_deg` | SP |
| `network` | `run, rmw, msg, rate_hz, sent, received, rtt_p50_ms, rtt_p95_ms, reliability` | MM |
| `link_drop` | `trial, cause, stopped, stop_time_ms` | MM |
| `nav_goals` | `trial, env, goal_x_m, goal_y_m, result, time_s, final_error_m` | ZP (`env=sim`), SP (`env=real`) |
| `pi_cpu` | `t_s, name, pid, cpu_core_percent, rss_mb` | MM |

- `network.reliability` is `reliable` or `best_effort`. Over Wi-Fi, reliable QoS turns loss into resends, so it shows as higher round-trip times rather than lost messages; each run records which QoS it used.
- `pi_cpu.cpu_core_percent` is percent of one core, so 400 means all four cores of the Pi 5 are busy. It is the data behind plan decision 7 (laptop fallback).
- `nav_goals`: sim and real runs use the same trial script and columns. `final_error_m` is measured against Gazebo's true pose in sim and against floor marks on the rover; each run's `.json` records which.

## 7. Sim and real differences

| Item | Real rover | Sim (now) |
|---|---|---|
| `/wheel_states` source | ESP32, 50 Hz | Gazebo JointStatePublisher, bridged; no `update_rate` set, so not held to 50 Hz |
| `/scan` | RPLIDAR model from SP-1, rate TODO(measure) | Placeholder: 10 Hz, 360 samples, 0.15–12 m |
| Robot motion | base controller → `/wheel_cmd` → ESP32 PID | Gazebo DiffDrive from `/cmd_vel` |
| Clock | wall time | `/clock`, `use_sim_time: true` |

## 8. Open items

| Item | Owner | Due |
|---|---|---|
| ESP32 reboot resets `/wheel_states` positions to 0. The base controller should drop that one delta (for example, reset its reference when position jumps back towards 0 or the stamp goes backwards) instead of adding a jump to the odometry. | ZP, in #8 | before #8 merges |
| Set the Gazebo JointStatePublisher `update_rate` to 50 (check that Harmonic's plugin takes it), so sim matches the rover's `/wheel_states` rate. | ZP | ZP-2 review |
| RPLIDAR model, `/scan` rate, sample count and range; then update the sim lidar placeholders. | SP (SP-1), then ZP (ZP-10) | W2, W5 |
| `ROS_DOMAIN_ID` and `RMW_IMPLEMENTATION` values (both in `.env.example`, empty). | MM (MM-6) | W4 |
| Confirm `micro_ros_platformio` builds on the pinned platform (`espressif32@9.0.0`, Arduino-ESP32 core 4.x). | SP (SP-4) | W3 |
