# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-12-01: MM drove

Branch: `mm/docs/plan-split`, into `sp/docs/plan` (the plan PR)

**Done**
- Plan version 2.1 with the split agreed in the plan PR's comments:
  - ZP-7 to ZP-9 become SP-8 to SP-10, and there's a new SP-11 (base
    controller on the rover).
  - New ZP-10 (the sim matches the rover) and ZP-11 (sim-to-real
    comparison).
  - The results tables script leaves L-3 and becomes MM-10.
  - Decisions 2 and 4, the reviewer rules, the week table and the session
    estimates changed to match.
- ZP's review points:
  - Wi-Fi test QoS (twist reliable, scan best effort).
  - The source of the Nav2 final error (Gazebo's true pose in sim, floor
    marks on the rover).
  - `/link_lock`, `/diagnostics`, the `pi_cpu` area and the
    `network.reliability` column.
  - Section 7.3 points to `docs/interfaces.md` section 5 for the
    calibration definitions.
- `CODEOWNERS`: `rover_base` and `rover_navigation` list both SP and ZP.
- The P3 row in `CLAUDE.md`.
- A decision entry for version 2.1.

**Next**
- SP: review and merge this into `sp/docs/plan`; then ZP approves the plan
  PR, and SP merges it after the setup PR.
- SP: create the GitHub issues from section 5 (L-1 to L-3, SP-1 to SP-11,
  ZP-1 to ZP-6, ZP-10, ZP-11, MM-1 to MM-10).
- MM: copy the new P3 row into `CLAUDE.md` in the other three repos.

**Blockers**
- The setup PR needs one approval before anything can merge.

## 2026-11-29: MM drove

Branches: `sp/chore/team-setup`, `sp/docs/plan` (stacked on the setup branch)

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
- Wrote `docs/plan.md` on `sp/docs/plan`, then replanned it as version 2:
  week-by-week tasks for MM, ZP and SP (28 issues), eight decisions,
  test protocols and interfaces. CODEOWNERS follows its package table.

**Next**
- SP: accept the invite, then open the setup PR from your own account with
  the title and body in `/tmp/pr-sp-chore-team-setup.md` (a copy sits next
  to the repo folder in `Robotics Projects/ROS 2 Rover/`). ZP reviews it (MM
  wrote the commits); SP merges with "Rebase and merge".
- ZP: accept the invite and review the setup PR.
- MM: labels, milestones and branch protection, when MM decides.
- All: review `docs/plan.md` version 2; after SP approves, create the
  issues and start the W1 tasks. After the setup PR merges, run
  `git rebase main` on `sp/docs/plan` before opening its PR.

**Blockers**
- ZP's commit email is not confirmed yet.
- Team `CLAUDE.md` section 4 (keep the AI co-author trailer) conflicts with
  MM's own rules; no trailer was added. The team needs to pick one.
