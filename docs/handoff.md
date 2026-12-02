# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-12-01: SP drove (L-2 test protocols)

Branch: `sp/docs/test-protocols`, based on `sp/chore/team-setup` (`main` is
still empty). Firmware and interfaces work is on `sp/feat/firmware-skeleton`
and `sp/docs/interfaces` with their own entries.

**Done**
- `docs/decisions.md`: a short preamble and one Proposed entry per test in
  plan 2.1 section 6, with setup, trials, metric definitions and report.
  Checked against MM's Wi-Fi runner (#21), link-drop entry (#16) and ZP's
  Nav2 trials (#23).

**Next**
- MM: before the first link-drop run, settle how `stop_time_ms` is measured
  when USB is unplugged or the agent is killed.
- ZP: switch #23's final error to Gazebo's true pose in sim.
- SP-3: record whether the ESP32 is powered from USB or the battery.
- After #13 merges: rebase, open the PR (MM and ZP review).

**Blockers**
- #13 waits on Zeel's approval.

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
