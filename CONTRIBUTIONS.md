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

## Zeel Patel (ZP): URDF, simulation, slam_toolbox and Nav2

- 2026-12-01: `rover_navigation` (ZP-4): slam_toolbox config and launch, and
  a CI test that maps a synthetic room through the launch file.
- 2026-12-01: Nav2 in sim (ZP-5, first part): Nav2 params and launch, the
  sim goal list, the goal trial script and results code, and a CI test that
  drives a goal with Nav2's loopback simulator.

## Shradha Pujari (SP): lead; hardware, ESP32 firmware and PID, odometry

- Nothing merged yet.
