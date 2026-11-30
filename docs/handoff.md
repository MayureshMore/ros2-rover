# Handoff

Updated at the end of every session. Newest first. Each entry: who drove,
branch, done, next, blockers.

## 2026-11-29: MM drove

Branch: `sp/chore/team-setup`

**Done**
- Created the local repo with an empty root commit and the setup branch.
- Added the team rules, `CODEOWNERS`, PR template, `CONTRIBUTIONS.md`, these
  docs, `.gitignore`, `.env.example`, pre-commit hooks and the CI workflow.
- Checked in `python:3.12-slim` and `ros:jazzy` containers: all hooks pass,
  gitleaks and detect-private-key reject a planted fake key, and the colcon
  job passes with no packages, passes with a dummy package, and fails when a
  test fails.

**Next**
- MM: draft `docs/plan.md` on `sp/docs/plan` for the team to review.
- SP: review the setup PR. Once the GitHub repo exists, push the root commit
  as `main`, push both branches, and open the setup PR from SP's account.
- MM: create the GitHub repo once its location is decided, then (after MM's
  yes) labels, milestones and branch protection.
- All: review `docs/plan.md`; after approval, create the issues.

**Blockers**
- Repo location (`<github-org>`) and ZP's commit email are not settled.
- Team `CLAUDE.md` section 4 (keep the AI co-author trailer) conflicts with
  MM's own rules; no trailer was added. The team needs to pick one.
