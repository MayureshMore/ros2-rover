"""Goal list, statistics and results files for the Nav2 goal trials. No ROS imports.

Results follow plan section 7.4: results/nav_goals/<run_id>.csv with the
columns below (only ever appended to) and <run_id>.json beside it.
"""

import csv
import json
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml

CSV_COLUMNS = ['trial', 'env', 'goal_x_m', 'goal_y_m', 'result', 'time_s', 'final_error_m']
ENVS = ('sim', 'real')
SUCCEEDED = 'SUCCEEDED'


@dataclass(frozen=True)
class Pose2D:
    x: float
    y: float
    yaw: float = 0.0


def load_goals(path):
    """Read a goal list file: returns (map name, start pose, list of goal poses)."""
    data = yaml.safe_load(Path(path).read_text())
    start = Pose2D(data['start']['x'], data['start']['y'], data['start'].get('yaw', 0.0))
    goals = [Pose2D(*g) for g in data['goals']]
    if not goals:
        raise ValueError(f'{path} has no goals')
    return data.get('map', ''), start, goals


def wilson_interval(successes, n, z=1.959963984540054):
    """Wilson score interval for a binomial proportion; (low, high), or (None, None) if n is 0.

    z defaults to the two-sided 95% normal quantile.
    """
    if n == 0:
        return None, None
    if not 0 <= successes <= n:
        raise ValueError(f'successes must be between 0 and n, got {successes} of {n}')
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def trial_row(trial, env, goal, result, time_s, final_error_m):
    """One CSV row. time_s and final_error_m are rounded to mm and ms; None leaves them empty."""
    if env not in ENVS:
        raise ValueError(f'env must be one of {ENVS}, got {env!r}')
    return {
        'trial': trial,
        'env': env,
        'goal_x_m': goal.x,
        'goal_y_m': goal.y,
        'result': result,
        'time_s': '' if time_s is None else round(time_s, 3),
        'final_error_m': '' if final_error_m is None else round(final_error_m, 3),
    }


def summarise(rows):
    """Success rate with its Wilson 95% interval, and medians over the successful trials."""
    n = len(rows)
    ok = [r for r in rows if r['result'] == SUCCEEDED]
    low, high = wilson_interval(len(ok), n)

    def median(values):
        values = sorted(values)
        if not values:
            return None
        mid = len(values) // 2
        return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2

    return {
        'trials': n,
        'succeeded': len(ok),
        'success_rate': len(ok) / n if n else None,
        'success_ci95': [low, high],
        'median_time_s': median([float(r['time_s']) for r in ok if r['time_s'] != '']),
        'median_final_error_m': median(
            [float(r['final_error_m']) for r in ok if r['final_error_m'] != '']
        ),
    }


def git_commit(cwd='.'):
    """Return HEAD's SHA, with -dirty if there are uncommitted changes."""
    try:
        sha = subprocess.run(
            ['git', 'rev-parse', 'HEAD'], cwd=cwd, capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ['git', 'status', '--porcelain'], cwd=cwd, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return 'unknown'
    return f'{sha}-dirty' if dirty else sha


def write_results(out_dir, run_id, rows, meta):
    """Write <run_id>.csv (one row per trial) and <run_id>.json; return both paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f'{run_id}.csv'
    json_path = out_dir / f'{run_id}.json'
    with csv_path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    with json_path.open('w') as f:
        json.dump(meta, f, indent=2)
        f.write('\n')
    return csv_path, json_path
