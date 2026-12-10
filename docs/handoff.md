# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-12-09: MM drove (Zeel's review of #27, reviews of #8 and #10)

Branch: `mm/docs/restructure-2026-12-07` (#27)

**Done**
- #27, Zeel's review: SP's real-rover tasks (SP-8 to SP-11) are in the 2026-12-07 decision
  entry, `/src/rover_navigation/` is ZP and SP in `CODEOWNERS`, and the closed trailer entry is in
  the past tense. `CLAUDE.md` is unchanged, so it stays identical in all four repos.
- Reviewed Zeel's new commits on #8 (35ab2c6, clean stop under `ros2 launch`) and #10 (4fadfbe,
  the saved sim map; 11 of 11 tests pass and the map matches the world).

**Next**
- MM: approve #6, #9 and #10 from MM's own account (nothing blocking left in MM's reviews).
- SP: review #27; merge #24 (approved 2026-12-06); merge #25 into #14 and rebase #14 onto `main`;
  accept or change the RMW proposal in #26.
- Next rules PR, in all four repos: `CLAUDE.md` section 4 still says all work happens on MM's
  machine, but ZP now works on ZP's own laptop with ZP's own identity.

**Blockers**
- None for #27.

## 2026-12-07: MM drove (restructure, PR #27)

Branch: `mm/docs/restructure-2026-12-07`

**Done**
- Team restructure: SP stays lead, MM becomes backup. `CLAUDE.md` (new shared rules),
  `.github/CODEOWNERS` and a decision entry; the open trailer question is closed (no
  tool-attribution lines).

**Next**
- SP: review and approve #27. SP owns all physical work, now including chassis printing (chassis v3
  STEP/STL in `Robotics Projects/ROS 2 Rover/chassis-design/v3/` on MM's Mac).
- MM: networking, CI, Docker. ZP: simulation only, off the critical path.
- **Picking up the new rules:** they take effect in a Claude Code session once this PR is merged
  and you `git switch main && git pull`. Claude Code reads `CLAUDE.md` at the start of every
  session, so nothing else needs installing. A branch made before the merge still has the old
  `CLAUDE.md`: rebase it onto `main` (or merge `main` into it) before the next session on it.

**Blockers**
- None. A GitHub Actions incident from 19:29 UTC held CI up; it ran green at 19:48 UTC the same day.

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
