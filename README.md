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
