# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-11-30: SP drove (L-1 interfaces draft)

Branch: `sp/docs/interfaces`, based on `sp/chore/team-setup` (`main` is still
empty). Session ran on SP's Mac. SP-2 firmware work from the same day is on
`sp/feat/firmware-skeleton` with its own handoff entries.

**Done**
- `docs/interfaces.md`: packages, frames, topics with QoS, ESP32 link rules,
  shared geometry keys with owners, calibration definitions, results formats,
  sim/real differences, open items. Checked against #2–#6, #8–#10.
- `docs/decisions.md`: Proposed entry for the ESP32 link (USB serial, 460800
  baud), QoS, `/wheel_states` timestamps and calibration definitions.

**Next**
- After the setup PR merges: rebase onto `main`, open the PR; reviewers MM and
  ZP (all three per `CODEOWNERS`).
- ZP: open items in section 8 (ESP32 reboot jump in odometry, Gazebo
  JointStatePublisher rate). MM: set `ROVER_AGENT_BAUD=460800`.
- Rebasing this and the firmware branch will both touch the top of this file
  and `CONTRIBUTIONS.md`; keep both entries.

**Blockers**
- Setup PR not opened yet, so nothing can merge.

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
