#!/usr/bin/env bash
# Check for sync-fork.sh: builds throwaway upstream, fork and clone repos in a
# temp folder and runs the script against them. Run: scripts/test-sync-fork.sh
set -euo pipefail

SYNC="$(cd "$(dirname "$0")" && pwd)/sync-fork.sh"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

fail() { echo "FAIL: $*"; exit 1; }
sha() { git -C "$1" rev-parse "$2"; }
commit() { # repo, file
  echo "$RANDOM" >>"$1/$2"
  git -C "$1" add "$2"
  git -C "$1" commit -qm "change $2"
}

git init -q --bare -b main "$T/up.git"
git init -q --bare -b main "$T/fork.git"
git clone -q "$T/up.git" "$T/team" 2>/dev/null
commit "$T/team" a.txt
git -C "$T/team" push -q origin main
git -C "$T/team" push -q "$T/fork.git" main

git clone -q "$T/fork.git" "$T/work"
git -C "$T/work" remote add upstream "$T/up.git"
git -C "$T/work" switch -qc sp/x
commit "$T/work" x.txt

# 1. Team main moves on; fork main, local main (not checked out) follow.
commit "$T/team" b.txt
git -C "$T/team" push -q origin main
out="$(cd "$T/work" && "$SYNC")" || fail "sync exited non-zero: $out"
want="$(sha "$T/up.git" main)"
[ "$(sha "$T/fork.git" main)" = "$want" ] || fail "fork main not moved"
[ "$(sha "$T/work" main)" = "$want" ] || fail "local main not moved"
grep -q 'behind sp/x: 1 behind, 1 ahead' <<<"$out" || fail "no behind report: $out"

# 2. Already level: still exit 0.
(cd "$T/work" && "$SYNC" >/dev/null) || fail "level repo should exit 0"

# 3. Checked-out main with uncommitted changes: refuse, leave it alone.
git -C "$T/work" switch -q main
echo dirty >>"$T/work/a.txt"
commit "$T/team" c.txt
git -C "$T/team" push -q origin main
before="$(sha "$T/work" main)"
if (cd "$T/work" && "$SYNC" >/dev/null 2>&1); then fail "dirty main should refuse"; fi
[ "$(sha "$T/work" main)" = "$before" ] || fail "dirty main was moved"
git -C "$T/work" checkout -q -- a.txt

# 4. Clean checked-out main: moved forward.
(cd "$T/work" && "$SYNC" >/dev/null) || fail "clean main should sync"
[ "$(sha "$T/work" main)" = "$(sha "$T/up.git" main)" ] || fail "checked-out main not moved"

# 5. Fork main has its own commit: refuse, never force.
git clone -q "$T/fork.git" "$T/other"
commit "$T/other" own.txt
git -C "$T/other" push -q origin main
forked="$(sha "$T/fork.git" main)"
if (cd "$T/work" && "$SYNC" >/dev/null 2>&1); then fail "diverged fork should refuse"; fi
[ "$(sha "$T/fork.git" main)" = "$forked" ] || fail "diverged fork main was changed"

echo "PASS: sync-fork (5 cases)"
