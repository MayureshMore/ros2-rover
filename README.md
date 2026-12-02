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

```bash
pip install pre-commit   # once per machine
pre-commit install       # once per clone
pre-commit run --all-files
```

ROS packages live in `src/`; build and test from the repo root inside a
`ros:jazzy` environment:

```bash
colcon build --base-paths src
colcon test --base-paths src && colcon test-result --verbose
```

## Results

Generated from `results/` by scripts; nothing here is typed in by hand.
TODO(measure).

## What failed and how I fixed it

Each owner adds entries for their workstream.

### SLAM ignored a rover that only turned (Zeel, ZP-4)

**What failed.** `test_slam_runs.py` feeds slam_toolbox a synthetic 4 x 3 m
room from a fake robot turning on the spot. The map never grew: every map
slam_toolbox published over 90 s was the same 80 x 60 grid with 46 occupied
cells, and its log showed nothing wrong after "Activating".

**Why.** In slam_toolbox's `shouldProcessScan` (jazzy,
`src/slam_toolbox_common.cpp`), with `check_min_dist_and_heading_precisely:
false`, the default, a new scan is taken only after the robot has *moved*
`minimum_travel_distance`. `minimum_travel_heading` is not checked at that
point, so turning in place never adds a scan.

**Fix.** `check_min_dist_and_heading_precisely: true` in
`src/rover_navigation/config/slam_toolbox.yaml`, so either distance or heading
counts. The test now passes, and `test_slam_config.py` pins the setting. This
also matters on the real rover: turning on the spot to look around a room is
how it would start a map.
