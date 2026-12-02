"""record_bag builds the right command; cpu_load measures a busy process."""

import csv
import json
import subprocess
import sys
import time
import uuid
from datetime import datetime

import psutil
import pytest

from rover_network import cpu_load, record_bag


def test_bag_name_is_ignored_by_git_and_path_safe():
    now = datetime(2027, 1, 5, 14, 3, 9)
    assert record_bag.bag_name(now) == 'rosbag2_2027-01-05_140309'
    assert record_bag.bag_name(now, 'drift run/3') == 'rosbag2_2027-01-05_140309_drift-run-3'


def test_record_command_records_the_plan_topics_as_mcap():
    command = record_bag.record_command('/data/rosbag2_x', ['--max-bag-duration', '60'])
    assert command[:3] == ['ros2', 'bag', 'record']
    assert command[command.index('--storage') + 1] == 'mcap'
    assert command[command.index('--output') + 1] == '/data/rosbag2_x'
    for topic in ('/cmd_vel', '/wheel_states', '/odom', '/scan', '/map', '/link_lock', '/tf'):
        assert topic in command
    assert command[-2:] == ['--max-bag-duration', '60']


def test_record_bag_passes_args_after_the_separator():
    args = record_bag.parse_args(['--label', 'x', '--', '--max-bag-duration', '60'])
    assert args.label == 'x'
    assert args.extra == ['--max-bag-duration', '60']


def test_record_bag_rejects_stray_words():
    with pytest.raises(SystemExit):
        record_bag.parse_args(['--label', 'smoke', 'test'])


@pytest.mark.parametrize(
    ('cmdline', 'expected'),
    [
        (['/opt/ros/jazzy/lib/slam_toolbox/async_slam_toolbox_node'], 'slam_toolbox'),
        (['/usr/bin/python3', '/ws/lib/rover_network/link_monitor'], 'link_monitor'),
        (['/usr/bin/python3', '-u', '/ws/lib/rover_base/base_controller'], 'base_controller'),
        (['python3', '-m', 'twist_mux_fake'], 'twist_mux'),
        # Wrappers and shells that only mention a node are not that node.
        (['/usr/bin/python3', '/opt/ros/jazzy/bin/ros2', 'run', 'x', 'link_monitor'], None),
        (['bash', '-c', 'ros2 run rover_network link_monitor'], None),
        ([], None),
    ],
)
def test_match_name_uses_the_program(cmdline, expected):
    matches = ['slam_toolbox', 'link_monitor', 'base_controller', 'twist_mux']
    assert cpu_load.match_name(cmdline, matches) == expected


def test_summarise_per_name():
    rows = [
        {'name': 'a', 'cpu_core_percent': 10.0},
        {'name': 'a', 'cpu_core_percent': 30.0},
        {'name': 'system', 'cpu_core_percent': 50.0},
    ]
    summary = cpu_load.summarise(rows)
    assert summary['a'] == {'samples': 2, 'mean': 20.0, 'p95': 29.0, 'max': 30.0}
    assert summary['system']['samples'] == 1


def test_cpu_load_measures_a_busy_process(tmp_path):
    token = f'busy_{uuid.uuid4().hex[:8]}'
    busy = subprocess.Popen(
        [sys.executable, '-c', f'import time  # {token}\nwhile True: pass'],
    )
    try:
        # On a slow (emulated arm64) CI runner the new process can still be
        # starting when Popen returns; the sampler would then only find it at
        # the first sample and leave that sample out.
        deadline = time.monotonic() + 10.0
        while cpu_load.match_name(psutil.Process(busy.pid).cmdline(), [token]) is None:
            assert time.monotonic() < deadline, 'the busy process never showed its command line'
            time.sleep(0.05)
        csv_path, meta = cpu_load.run(
            [token], 2.0, 0.5, tmp_path, 'test_run', driver='test', notes=''
        )
    finally:
        busy.kill()
        busy.wait()

    with csv_path.open() as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == cpu_load.CSV_COLUMNS
    busy_rows = [r for r in rows if r['name'] == token]
    system_rows = [r for r in rows if r['name'] == 'system']
    assert len(system_rows) == 4
    assert len(busy_rows) == 4
    assert all(int(r['pid']) == busy.pid for r in busy_rows)
    # A busy loop keeps about one core busy; allow for a loaded CI runner.
    assert max(float(r['cpu_core_percent']) for r in busy_rows) > 20.0
    saved = json.loads(csv_path.with_suffix('.json').read_text())
    assert saved['driver'] == 'test'
    assert saved['params']['matches'] == [token]
    assert saved['summary'][token]['samples'] == 4
    assert meta['cpu_count'] >= 1
