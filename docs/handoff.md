# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-12-01: ZP drove (ZP-5 Nav2 in sim, first part)

Branch: `zp/feat/nav2-sim`, stacked on `zp/feat/slam-sim` (PR #23, draft).

**Done**
- `config/nav2_params.yaml` from nav2_bringup's jazzy file: `base_link`
  everywhere, Regulated Pure Pursuit instead of MPPI (parameter names checked
  against jazzy's source), `enable_stamped_cmd_vel: false` set explicitly,
  `robot_radius` 0.16 m covering `rover_geometry.yaml`, placeholder speeds.
- `launch/navigation.launch.py`: Nav2's own localization (AMCL) and
  navigation launches; `cmd_vel_topic` sets the collision monitor's output
  (`/cmd_vel/nav` once twist_mux exists); `localization:=none` when
  something else gives `map`->`odom`.
- Goal trials: `config/nav_goals/rover_room_sim.yaml` (start pose and 20
  goals, each 0.5 m clear of the sim world's walls and obstacles),
  `rover_navigation/goal_trials.py` (Wilson 95% interval, results files per
  plan 7.4) and `scripts/nav_goal_trials.py` (nav2_simple_commander runner).
- Decision entry (Proposed): AMCL on the saved map, RPP controller.
- CI test with Nav2's loopback simulator (no Gazebo): Nav2 comes up on a
  5 x 4 m map and a goal ends SUCCEEDED near the target.

**Next**
- The draft's aborted goals: the loopback test passes, so the remaining
  suspects are Gazebo-side (CPU, real-time factor, `use_sim_time`).
- Real sim trials need the saved sim map (ZP-4), #8, #9 and L-2's protocol
  (final position source: Gazebo's true pose or the estimate).
- MM-7: launch `rover_navigation/navigation.launch.py` with
  `cmd_vel_topic:=/cmd_vel/nav`.

**Blockers**
- No Docker on ZP's laptop for Gazebo runs; L-2 not written yet.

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
