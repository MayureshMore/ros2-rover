import csv
import json
import subprocess

import pytest
from rover_network.rtt_results import (
    CSV_COLUMNS,
    git_commit,
    percentile,
    summarise,
    write_results,
)

from rover_network import rtt_results


def test_percentile_interpolates_like_numpy():
    values = [4.0, 1.0, 3.0, 2.0]
    assert percentile(values, 0) == 1.0
    assert percentile(values, 50) == 2.5
    assert percentile(values, 95) == pytest.approx(3.85)
    assert percentile(values, 100) == 4.0


def test_percentile_edge_cases():
    assert percentile([], 50) is None
    assert percentile([7.0], 95) == 7.0
    with pytest.raises(ValueError):
        percentile([1.0], 101)


def test_summarise_counts_unanswered_messages_as_lost():
    rtts_ms = [1.0, 2.0, 3.0]
    row = summarise(2, 'rmw_fastrtps_cpp', 'twist', 50.0, 5, rtts_ms, 'reliable')
    assert row == {
        'run': 2,
        'rmw': 'rmw_fastrtps_cpp',
        'msg': 'twist',
        'rate_hz': 50.0,
        'sent': 5,
        'received': 3,
        'rtt_p50_ms': 2.0,
        'rtt_p95_ms': 2.9,
        'reliability': 'reliable',
    }


def test_summarise_with_nothing_received_leaves_times_empty():
    row = summarise(1, 'rmw_fastrtps_cpp', 'scan', 10.0, 4, [], 'reliable')
    assert row['received'] == 0
    assert row['rtt_p50_ms'] == ''
    assert row['rtt_p95_ms'] == ''


def test_write_results_matches_plan_columns(tmp_path):
    row = summarise(
        1, 'rmw_fastrtps_cpp', 'twist', 50.0, sent=2, rtts_ms=[1.0, 3.0], reliability='best_effort'
    )
    meta = {'commit': 'abc', 'config': None, 'date': '2026-11-30T00:00:00+00:00'}
    csv_path, json_path = write_results(tmp_path / 'network', 'run-1', row, meta)

    with csv_path.open() as f:
        rows = list(csv.reader(f))
    # plan section 7.4, results area "network"
    assert rows[0] == [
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
    assert rows[0] == CSV_COLUMNS
    assert rows[1] == [
        '1',
        'rmw_fastrtps_cpp',
        'twist',
        '50.0',
        '2',
        '2',
        '2.0',
        '2.9',
        'best_effort',
    ]
    assert json.loads(json_path.read_text()) == meta


def _repo(path):
    """Make a git repo with one commit; return its HEAD SHA."""

    def git(*args):
        return subprocess.run(
            ['git', '-C', str(path), *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    path.mkdir()
    git('init', '-q')
    (path / 'a.txt').write_text('a\n')
    git('add', 'a.txt')
    git('-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '-m', 'a')
    return git('rev-parse', 'HEAD')


def test_git_commit_does_not_depend_on_the_current_directory(tmp_path, monkeypatch):
    sha = _repo(tmp_path / 'repo')
    elsewhere = tmp_path / 'elsewhere'
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert git_commit(tmp_path / 'repo') == sha
    # A results file from an earlier run is untracked and keeps it clean.
    (tmp_path / 'repo' / 'run1.csv').write_text('run\n1\n')
    assert git_commit(tmp_path / 'repo') == sha
    (tmp_path / 'repo' / 'a.txt').write_text('changed\n')
    assert git_commit(tmp_path / 'repo') == f'{sha}-dirty'


def test_git_commit_falls_back_to_rover_commit(tmp_path, monkeypatch):
    monkeypatch.setattr(rtt_results, 'find_repo', lambda: None)
    monkeypatch.setenv('ROVER_COMMIT', 'abc123')
    assert git_commit() == 'abc123'
    monkeypatch.delenv('ROVER_COMMIT')
    assert git_commit() == 'unknown'
    # A path that is not a clone also falls back.
    monkeypatch.setenv('ROVER_COMMIT', 'abc123')
    assert git_commit(tmp_path) == 'abc123'


def test_results_dir_is_in_the_clone(tmp_path, monkeypatch):
    monkeypatch.setattr(rtt_results, 'find_repo', lambda: tmp_path / 'repo')
    assert rtt_results.results_dir('network') == tmp_path / 'repo' / 'results' / 'network'
    monkeypatch.setattr(rtt_results, 'find_repo', lambda: None)
    monkeypatch.chdir(tmp_path)
    assert rtt_results.results_dir('pi_cpu') == tmp_path / 'results' / 'pi_cpu'
