"""Statistics and results files for the round-trip test. No ROS imports."""

import csv
import json
import math
import os
import subprocess
from pathlib import Path

# docs/plan.md section 7.4: columns are only ever appended.
CSV_COLUMNS = [
    'run',
    'rmw',
    'msg',
    'rate_hz',
    'sent',
    'received',
    'rtt_p50_ms',
    'rtt_p95_ms',
    'reliability',
]


def percentile(values, q):
    """Return the q-th percentile (0 to 100) of values, or None if empty.

    Linear interpolation between the closest ranks, the same as numpy's
    default method.
    """
    if not 0 <= q <= 100:
        raise ValueError(f'q must be between 0 and 100, got {q}')
    if not values:
        return None
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def summarise(run, rmw, msg, rate_hz, sent, rtts_ms, reliability):
    """Build the CSV row for one run. Messages never echoed count as lost."""

    def ms(q):
        value = percentile(rtts_ms, q)
        return '' if value is None else round(value, 3)

    return {
        'run': run,
        'rmw': rmw,
        'msg': msg,
        'rate_hz': rate_hz,
        'sent': sent,
        'received': len(rtts_ms),
        'rtt_p50_ms': ms(50),
        'rtt_p95_ms': ms(95),
        'reliability': reliability,
    }


def _git(where, *args):
    # A container running as root reads a clone that belongs to the host user,
    # and git refuses that unless the directory is trusted. It is our own clone,
    # and these commands only read it: --no-optional-locks stops `git status`
    # from rewriting .git/index, which would leave it owned by root.
    return subprocess.run(
        ['git', '-c', 'safe.directory=*', '--no-optional-locks', '-C', str(where), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def find_repo():
    """Return the git work tree this code runs from, or None.

    The colcon workspace is the repo itself, so the installed package (in
    install/, or linked into src/) is inside the clone wherever `ros2 run` is
    started from. The current directory is the fallback.
    """
    for start in (Path(__file__).resolve().parent, Path.cwd()):
        try:
            return Path(_git(start, 'rev-parse', '--show-toplevel'))
        except (OSError, subprocess.CalledProcessError):
            continue
    return None


def git_commit(repo=None):
    """Return the commit of the code that runs.

    HEAD's SHA of repo (default find_repo()), with -dirty if tracked files
    have uncommitted changes. Untracked files don't count, so the results an
    earlier run of a series wrote don't mark the next run dirty. Without a
    clone it is ROVER_COMMIT: scripts/pi/setup.sh sets it in the robot image,
    and scripts/network/wifi_runs.sh passes it to the probe, whose container
    can't read a git worktree's metadata.
    """
    repo = repo or find_repo()
    if repo is not None:
        try:
            sha = _git(repo, 'rev-parse', 'HEAD')
            dirty = _git(repo, 'status', '--porcelain', '--untracked-files=no')
        except (OSError, subprocess.CalledProcessError):
            pass
        else:
            return f'{sha}-dirty' if dirty else sha
    return os.environ.get('ROVER_COMMIT') or 'unknown'


def results_dir(area):
    """Return results/<area> in the clone (or the current directory)."""
    return (find_repo() or Path.cwd()) / 'results' / area


def write_results(out_dir, run_id, row, meta):
    """Write <run_id>.csv (one row) and <run_id>.json; return both paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f'{run_id}.csv'
    json_path = out_dir / f'{run_id}.json'
    with csv_path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerow(row)
    with json_path.open('w') as f:
        json.dump(meta, f, indent=2)
        f.write('\n')
    return csv_path, json_path
