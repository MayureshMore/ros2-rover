# Decisions

Dated entries for every design or evaluation decision. The lead (SP) owns this
file. An entry marked **Proposed** becomes **Accepted** when the lead merges
the PR that adds it, or is changed in that PR's review.

## 2026-11-29: Project scope is the cut-down version

**Accepted** (team kickoff). P3 covers URDF, Gazebo simulation, ESP32 motor
control, wheel odometry, slam_toolbox, Nav2 and CI. Face recognition and line
following are out of scope.

## 2026-11-29: ROS 2 Jazzy, Ubuntu 24.04, Gazebo Harmonic

**Proposed** by MM. Jazzy is the current ROS 2 LTS release and targets Ubuntu
24.04, which runs on the Raspberry Pi 5. Gazebo Harmonic is the Gazebo release
paired with Jazzy (`ros_gz` packages from apt). Everyone develops in the same
`ros:jazzy` based image so laptop, CI and Pi match.

## 2026-11-29: Repository layout

**Proposed** by MM. The repo root is the colcon workspace: ROS packages live
under `src/`, the ESP32 PlatformIO project under `firmware/` (outside `src/`,
so colcon never crawls the micro-ROS sources PlatformIO downloads). Build with
`colcon build --base-paths src`. Package names and owners are in
`.github/CODEOWNERS`.

## 2026-11-29: Linting, formatting and secret scanning

**Proposed** by MM (CI owner). pre-commit runs on every commit and in CI:
- Python: ruff for lint and format, in ROS 2 style (single quotes, 99
  columns). Packages do not add the `ament_flake8`, `ament_pep257` or
  `ament_copyright` tests that `ros2 pkg create` generates; delete them, so
  two linters never disagree.
- C and C++ (firmware): clang-format, Google style with 100 columns.
- Secrets: gitleaks on staged changes locally, and on the full git history
  in CI.
- Basic hygiene hooks: trailing whitespace, final newline, YAML and XML
  syntax, merge markers, private keys, files over 1 MB.

## 2026-11-29: The pre-kickoff draft is reference only

**Accepted** by MM. Before the team kickoff, MM ran a session that drafted all
workstreams in one folder outside this repo (`ros2-rover-draft`, next to the
repo folder in `Robotics Projects/ROS 2 Rover/` on MM's machine). It is not
committed here. Owners build their own workstreams;
the draft may be read for ideas. Any file copied from it is committed with MM
as the author and listed under MM in `CONTRIBUTIONS.md`.

## 2026-11-29: The repo is public, at github.com/MayureshMore/ros2-rover

**Accepted** by MM. The repo sits on MM's personal account, like the other
team repos so far. It is public because branch protection on a free personal
account works only on public repos (a private team repo returned "Upgrade to
GitHub Pro or make this repository public"). ZP and SP are collaborators with
write access. Labels, milestones and branch protection are not set up yet;
MM decides when. Until then nobody pushes to `main` by hand. The
`<github-org>` placeholder in `CLAUDE.md` is left for the team to fill in all
four repos at once.

## 2026-11-29: The root commit becomes `main`

**Accepted** by MM; done 2026-11-29. The repo starts with one empty root commit. Setup work is
on `sp/chore/team-setup`, not `main`. When the GitHub repo is created, the
root commit is pushed as `main` so the setup PR has a base, and nothing else
is pushed to `main` directly.

## 2026-11-29: Commit trailer for AI assistance (open)

**Open.** Team `CLAUDE.md` section 4 says to keep the `Co-Authored-By` trailer
Claude Code adds. MM's own Claude Code settings say never to add AI
attribution to commits or PRs, so the setup commits have no such trailer. The
team needs to pick one rule and update `CLAUDE.md` in all four repos.

## Test protocols (L-2)

The five entries below are plan section 6 (version 2.1), written out so a
run can follow them step by step. They are fixed before any run. Changing
one later needs a new dated entry that says what changed and why; results
taken under the old protocol stay labelled with it. Every result file
follows `docs/interfaces.md` section 6: `results/<area>/<run_id>.csv` with a
`.json` beside it (commit SHA, config path, date, driver, notes). Values
still marked `TODO(measure)` are filled from a measurement and recorded in
the `.json`; filling them does not change the protocol.

## 2026-12-01: Test protocol: PID step response

**Proposed** by SP (L-2). Owner: SP. Used by SP-6. Area: `pid_step`.

- **Setup:** rover on a stand, both wheels off the ground, battery charged,
  firmware and gains recorded in the `.json`. SP confirms the rover is clear
  before any motor command.
- **Max wheel speed:** measured once at full duty before the step runs and
  recorded in each `.json` (`TODO(measure)` until then).
- **Steps:** from rest to 25%, 50% and 75% of max wheel speed, sent through
  `/wheel_cmd`, logged from `/wheel_debug` at 50 Hz. Each step is held until
  the speed has settled, then the wheel returns to rest before the next.
- **Trials:** 3 per step size per wheel, 18 runs in all.
- **Metrics,** computed by script from the log, per run:
  - rise time: from 10% to 90% of the step;
  - overshoot: highest speed above the target, as % of the target;
  - steady-state error: mean |target − measured| over the settled part of
    the step, in rad/s.
- **Report:** mean and spread of each metric per step size and wheel, and the
  gains that produced them.

## 2026-12-01: Test protocol: odometry drift

**Proposed** by SP (L-2). Owner: SP. Used by SP-7. Area: `odom_drift`.
After UMBmark (Borenstein and Feng, 1996), as used for the calibration
definitions in `docs/interfaces.md` section 5.

- **Setup:** a start mark and heading line on the floor. The side length L is
  the largest square the room allows, measured and recorded in each `.json`.
  The rover drives the square on odometry alone, by script, at the same
  speed for every run (recorded in the `.json`).
- **Trials:** 5 clockwise and 5 counter-clockwise, before calibration
  (`calibrated=false`) and again after (`calibrated=true`): 20 runs.
- **Per run:** after the square, measure the rover's `base_link` point (axle
  midpoint) against the start mark: `x_err_m`, `y_err_m` along and across
  the heading line, and `theta_err_deg` against the heading line.
- **Metrics:** the centre of gravity of the clockwise errors and of the
  counter-clockwise errors; the largest systematic error is the larger of
  their two distances from the start mark. E_d and E_b come from these
  clusters (SP-7).
- **Report:** largest systematic error before and after calibration, with all
  20 runs plotted.

## 2026-12-01: Test protocol: Wi-Fi link

**Proposed** by SP (L-2), from MM's round-trip tool and runner (#5, #21).
Owner: MM. Used by MM-6. Area: `network`.

- **Setup:** laptop and Pi on the Wi-Fi the rover will use, in the positions
  recorded in the `.json` (distance to the access point). An echo node on the
  Pi returns each message to the laptop, so the two clocks need not match.
- **Messages:** Twist-sized at 50 Hz with reliable QoS (like `/cmd_vel`) and
  LaserScan-sized at 10 Hz with best-effort QoS (like `/scan`'s
  subscribers). Each run records its QoS in `reliability`.
- **Trials:** 5 minutes per run, 3 runs per RMW (Fast DDS, Cyclone DDS) per
  message, run by `scripts/network/wifi_runs.sh`.
- **Metrics:** loss %, round-trip p50 and p95. With reliable QoS, Wi-Fi loss
  shows up as resends and higher round-trip times, not lost messages, so the
  two QoS settings are compared on their own terms.
- **Report:** per RMW and message, mean and spread over the 3 runs; the RMW
  choice (decision 6) is made from these files in a new entry.

## 2026-12-01: Test protocol: link drop

**Proposed** by SP (L-2). Owner: MM, with SP present (motor commands). Used
by MM-8. Area: `link_drop`.

- **Setup:** rover on a stand, wheels off the ground, driven by teleop at 50%
  of max wheel speed (the value from the PID protocol).
- **Causes:** laptop Wi-Fi switched off during teleop; ESP32 USB unplugged
  from the Pi; micro-ROS agent killed.
- **Trials:** 10 per cause, 30 in all.
- **Metrics:** `stopped` (both wheels stop, yes or no) and `stop_time_ms`, from
  the cause to both wheels at rest.
- **Pass:** every trial stops. A single trial that does not stop fails the
  test; the fix gets its own entry and all 30 trials run again.
- **Open, for MM before the first run:** how `stop_time_ms` is measured when
  the cause cuts the data path (USB unplugged, agent killed), since
  `/wheel_states` stops arriving then. Options: the ESP32 logs its own stop
  time over serial, or a video at a known frame rate. Also record whether the
  ESP32 is powered from the Pi's USB or the rover battery (SP-3): if from
  USB, unplugging it removes its power, and that cause tests the power cut,
  not the firmware stop.

## 2026-12-01: Test protocol: Nav2 goals

**Proposed** by SP (L-2). Owners: ZP (sim, ZP-5 and ZP-11), SP (real,
SP-10). Area: `nav_goals`.

- **Setup:** a fixed goal list per map, kept in `rover_navigation` and
  committed before the first trial, and a fixed start pose (a floor mark on
  the rover). Sim and real use the same trial script and columns.
- **Success:** the goal returns `SUCCEEDED` within 120 s.
- **Trials:** sim 20 goals, real 10 goals, 1 attempt each, no retries; a
  failed goal is recorded and the next one starts from where the rover is
  (or from the start pose if it cannot continue, noted in `notes`).
- **Metrics:** success rate with a Wilson 95% confidence interval; time to
  goal for the successful goals; final position error between the goal and
  where the rover ends, measured against Gazebo's true pose in sim and
  against floor marks on the rover. Each `.json` records the error source.
  #23 currently uses the `map` → `base_link` estimate in sim; ZP-5 switches
  to Gazebo's true pose so sim and real measure the same thing.
- **Report:** success rate and CI per environment, with the trial count.

## Pitfalls seen in the pre-kickoff draft (2026-11-29)

Not decisions; things the draft hit on Jazzy, recorded so nobody loses time on
them again. Each was observed in a `ros:jazzy` container.

- **twist_mux 4.5 publishes `TwistStamped` by default.** A base expecting
  `geometry_msgs/Twist` never moved until `use_stamped: false` was set in the
  twist_mux parameters.
- **xacro `$(dirname)` inside `xacro.load_yaml(...)`** failed with "Cannot
  substitute $(dirname)". A path relative to the xacro file
  (`'../config/rover_geometry.yaml'`) with `lazy_eval="false"` on the property
  worked.
- **slam_toolbox is a lifecycle node.** Started as a plain `Node` it stays
  unconfigured; including its own `online_async_launch.py` brings it up.
- **The micro-ROS agent is not in the Jazzy apt repos.** The draft built it
  with `micro_ros_setup` (`create_agent_ws.sh`, `build_agent.sh`).
- **micro_ros_platformio needs PlatformIO's own virtualenv** at
  `~/.platformio/penv` (create it with `python3 -m venv` if PlatformIO came
  from pip) and, on macOS, GNU binutils. Building inside an `ubuntu:24.04`
  container avoided the binutils problem.
- **Gazebo in CI needs headless rendering** for the GPU lidar: run the server
  with `gz sim -s --headless-rendering`.
- **Unresolved:** a Nav2 goal in simulation ended `ABORTED`; bt_navigator
  timed out waiting for `compute_path_to_pose`. That run shared the CPU with a
  firmware build, so the cause is not known yet.
