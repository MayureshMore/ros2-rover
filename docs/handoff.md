# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-12-03: ZP drove (ZP-4 done: sim map saved)

Branch: `zp/feat/slam-sim` (#10).

**Done**
- Installed ROS 2 Jazzy and Gazebo Harmonic in ZP's WSL Ubuntu 24.04, so sim
  runs work on ZP's laptop without Docker.
- Saved `maps/rover_room_sim.{pgm,yaml}`: Gazebo headless, the base
  controller (#8) and `slam.launch.py` on sim time, driven by the new
  `scripts/drive_room.py`. 121 x 83 cells at 0.05 m (6.05 x 4.15 m for the
  6 x 4 m room); the walls and all four obstacles are where the world puts
  them, with no doubled walls. This is ZP-4's done-when.
- `test/test_saved_maps.py`: every saved map loads and the sim map is
  room-sized.

**Next**
- ZP-5 (#23) can use this map for the sim goal trials once L-2 lands.

**Blockers**
- None for this PR.

## 2026-12-01: ZP drove (ZP-4 slam_toolbox in sim, first version)

Branch: `zp/feat/slam-sim`, off `sp/chore/team-setup` (PR #10, draft).

**Done**
- `src/rover_navigation`: `config/slam_toolbox.yaml` (online async mapping,
  started from slam_toolbox's jazzy defaults, every change marked
  `# changed`), `launch/slam.launch.py` (includes slam_toolbox's own
  `online_async_launch.py`, so the lifecycle node is activated; args
  `use_sim_time`, `slam_params_file`) and `maps/`.
- `test/test_slam_runs.py` starts the launch in CI against a fake robot
  turning on the spot in a synthetic 4 x 3 m room and checks the map: room
  size, each wall at least half filled, nothing occupied inside.
- Found and fixed: with `check_min_dist_and_heading_precisely: false`,
  slam_toolbox's `shouldProcessScan` only checks distance travelled, so
  turning on the spot never adds a scan (CI showed 12 identical maps from
  the first scan). Set to `true`; pinned in `test_slam_config.py`.

**Next**
- Done-when: save a map from a teleop run in Gazebo (needs #8 and #9 and a
  sim run in the dev image).
- Tell MM the launch name and args for MM-7: `rover_navigation/slam.launch.py`,
  `use_sim_time`, `slam_params_file`.

**Blockers**
- No Docker on ZP's laptop for the Gazebo run.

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
