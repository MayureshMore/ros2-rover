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

- Nothing merged yet.

## Shradha Pujari (SP): lead; hardware, ESP32 firmware and PID, odometry

- 2026-11-30: L-1 interfaces draft (`sp/docs/interfaces`): `docs/interfaces.md`
  from plan section 7, checked against the ZP and MM draft branches; settled the
  ESP32 link (USB serial, 460800 baud), QoS, wheel sign, timestamp and calibration
  definitions; decision entry in `docs/decisions.md`.
