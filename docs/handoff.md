# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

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
- CI did not start on 2026-12-07 (GitHub Actions incident from 19:29 UTC); re-run once it clears.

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
