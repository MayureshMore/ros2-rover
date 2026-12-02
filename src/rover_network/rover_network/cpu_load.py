"""Sample CPU and memory of the rover's processes and write a results file.

For the Pi CPU check in plan task MM-9: run it on the Pi while slam_toolbox
and Nav2 run, to decide on the laptop fallback (plan decision 7).

    ros2 run rover_network cpu_load --duration 300 --driver MM [--match NAME ...]

Run it where it can see every process: on the Pi itself, or in the robot
image with --pid=host. Writes results/pi_cpu/<run_id>.csv and .json. Each
sample has one row per matching process and one row named "system".
cpu_core_percent is in percent of one core, so 400 means all four cores of a
Pi 5 are busy. A process matches if a --match string is in its program path:
the executable, or for Python the script, module or -c code. So `ros2 run`
wrappers and shells that only mention a node's name don't count.
"""

import argparse
import csv
import json
import os
import socket
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import psutil

from rover_network.rtt_results import git_commit, percentile, results_dir

# Only ever append columns (plan section 7.4).
CSV_COLUMNS = ['t_s', 'name', 'pid', 'cpu_core_percent', 'rss_mb']

# Executables of the rover stack. Nav2 runs in a component container when
# composition is on, so that name is here too.
DEFAULT_MATCHES = [
    'slam_toolbox',
    'component_container',
    'controller_server',
    'planner_server',
    'bt_navigator',
    'base_controller',
    'twist_mux',
    'link_monitor',
    'micro_ros_agent',
    'rplidar',
]


def program(cmdline):
    """What a process runs: the executable, or what a Python interpreter runs."""
    if not cmdline:
        return ''
    if not os.path.basename(cmdline[0]).startswith('python'):
        return cmdline[0]
    args = iter(cmdline[1:])
    for arg in args:
        if arg in ('-m', '-c'):
            return next(args, '')
        if not arg.startswith('-'):
            return arg
    return cmdline[0]


def match_name(cmdline, matches):
    """The first match string found in the process's program, or None."""
    prog = program(cmdline)
    for match in matches:
        if match in prog:
            return match
    return None


def summarise(rows):
    """Mean, p95 and max of cpu_core_percent per name."""
    by_name = {}
    for row in rows:
        by_name.setdefault(row['name'], []).append(row['cpu_core_percent'])
    return {
        name: {
            'samples': len(values),
            'mean': round(sum(values) / len(values), 1),
            'p95': round(percentile(values, 95), 1),
            'max': round(max(values), 1),
        }
        for name, values in sorted(by_name.items())
    }


class Sampler:
    def __init__(self, matches):
        self.matches = matches
        self._own_pid = os.getpid()
        self._procs = {}
        psutil.cpu_percent()  # the first call only starts the measurement

    def _matching(self):
        found = {}
        for proc in psutil.process_iter(['pid', 'cmdline']):
            if proc.info['pid'] == self._own_pid:
                continue
            name = match_name(proc.info['cmdline'] or [], self.matches)
            if name is not None:
                found[proc.info['pid']] = (name, proc)
        return found

    def prime(self):
        """Start the CPU counters; the first sample covers the time since."""
        for pid, (name, proc) in self._matching().items():
            try:
                proc.cpu_percent()
            except psutil.Error:
                continue
            self._procs[pid] = (name, proc)

    def sample(self, t_s):
        rows = []
        current = self._matching()
        for pid, (name, proc) in current.items():
            known = self._procs.get(pid)
            if known is None:
                # Started since the last sample: measure from now on.
                try:
                    proc.cpu_percent()
                except psutil.Error:
                    continue
                self._procs[pid] = (name, proc)
                continue
            try:
                with proc.oneshot():
                    cpu = proc.cpu_percent()
                    rss_mb = proc.memory_info().rss / 2**20
            except psutil.Error:
                continue
            rows.append(
                {
                    't_s': round(t_s, 3),
                    'name': name,
                    'pid': pid,
                    'cpu_core_percent': round(cpu, 1),
                    'rss_mb': round(rss_mb, 1),
                }
            )
        for pid in set(self._procs) - set(current):
            del self._procs[pid]
        rows.append(
            {
                't_s': round(t_s, 3),
                'name': 'system',
                'pid': '',
                'cpu_core_percent': round(psutil.cpu_percent() * psutil.cpu_count(), 1),
                'rss_mb': round(psutil.virtual_memory().used / 2**20, 1),
            }
        )
        return rows


def run(matches, duration_s, interval_s, out_dir, run_id, driver, notes):
    sampler = Sampler(matches)
    sampler.prime()
    rows = []
    start = time.monotonic()
    next_t = start + interval_s
    while next_t <= start + duration_s + 1e-9:
        time.sleep(max(0.0, next_t - time.monotonic()))
        rows.extend(sampler.sample(time.monotonic() - start))
        next_t += interval_s

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f'{run_id}.csv'
    with csv_path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    meta = {
        'run_id': run_id,
        'commit': git_commit(),
        'config': None,
        'date': datetime.now(UTC).isoformat(timespec='seconds'),
        'driver': driver,
        'notes': notes,
        'host': socket.gethostname(),
        'cpu_count': psutil.cpu_count(),
        'params': {
            'matches': matches,
            'duration_s': duration_s,
            'interval_s': interval_s,
        },
        'summary': summarise(rows),
    }
    json_path = csv_path.with_suffix('.json')
    json_path.write_text(json.dumps(meta, indent=2) + '\n')
    return csv_path, meta


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog='cpu_load', description='Sample CPU and memory of the rover processes.'
    )
    parser.add_argument('--duration', type=float, default=300.0, help='seconds (default 300)')
    parser.add_argument('--interval', type=float, default=1.0, help='seconds (default 1)')
    parser.add_argument(
        '--match',
        action='append',
        help='command-line substring to record; repeat it (default: the rover stack)',
    )
    parser.add_argument('--out-dir', default=None, help='default: results/pi_cpu in the clone')
    parser.add_argument('--run-id', default=None, help='default: pi_cpu_<UTC time>')
    parser.add_argument('--driver', default='', help='initials of who ran it')
    parser.add_argument('--notes', default='')
    args = parser.parse_args(argv)
    if args.duration <= 0 or args.interval <= 0 or args.interval > args.duration:
        parser.error('need 0 < interval <= duration')
    return args


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    run_id = args.run_id or datetime.now(UTC).strftime('pi_cpu_%Y%m%dT%H%M%SZ')
    matches = args.match or DEFAULT_MATCHES
    print(f'sampling every {args.interval} s for {args.duration} s: {", ".join(matches)}')
    csv_path, meta = run(
        matches,
        args.duration,
        args.interval,
        args.out_dir or results_dir('pi_cpu'),
        run_id,
        args.driver,
        args.notes,
    )
    print(f'wrote {csv_path} and {csv_path.with_suffix(".json")}')
    for name, stats in meta['summary'].items():
        print(f'  {name}: mean {stats["mean"]}%, p95 {stats["p95"]}%, max {stats["max"]}%')
