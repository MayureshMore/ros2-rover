"""Goal list, Wilson interval and results files for the Nav2 goal trials. No ROS needed."""

import csv
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG))  # run from source as well as from the installed package

from rover_navigation.goal_trials import (  # noqa: E402
    CSV_COLUMNS,
    Pose2D,
    load_goals,
    summarise,
    trial_row,
    wilson_interval,
    write_results,
)

SIM_GOALS = PKG / 'config' / 'nav_goals' / 'rover_room_sim.yaml'
WORLD = PKG.parent / 'rover_gazebo' / 'worlds' / 'rover_room.sdf'
Z = 1.959963984540054


def test_wilson_interval_closed_forms():
    # With 0 or n successes the Wilson bounds reduce to z^2 / (n + z^2).
    n = 20
    assert wilson_interval(0, n) == pytest.approx((0.0, Z * Z / (n + Z * Z)))
    assert wilson_interval(n, n) == pytest.approx((n / (n + Z * Z), 1.0))


def test_wilson_interval_values():
    low, high = wilson_interval(10, 20)
    assert low == pytest.approx(1 - high)  # symmetric around 0.5
    assert (low, high) == pytest.approx((0.2993, 0.7007), abs=1e-4)
    assert wilson_interval(8, 10) == pytest.approx((0.4902, 0.9433), abs=1e-4)
    assert wilson_interval(0, 0) == (None, None)
    with pytest.raises(ValueError):
        wilson_interval(11, 10)


def test_sim_goal_list_follows_the_protocol():
    map_name, start, goals = load_goals(SIM_GOALS)
    assert map_name == 'rover_room_sim'
    assert start == Pose2D(0.0, 0.0, 0.0)
    assert len(goals) == 20  # plan section 6: 20 sim goals
    assert len(set((g.x, g.y) for g in goals)) == 20


def world_boxes():
    """(name, x, y, size_x, size_y) of every box in the sim world."""
    world = ET.parse(WORLD).getroot().find('world')
    boxes = []
    for model in world.findall('model'):
        size = model.find('.//collision/geometry/box/size')
        if size is None:
            continue
        x, y = (float(v) for v in model.findtext('pose').split()[:2])
        sx, sy = (float(v) for v in size.text.split()[:2])
        boxes.append((model.get('name'), x, y, sx, sy))
    return boxes


@pytest.mark.skipif(not WORLD.exists(), reason='rover_gazebo is not in this workspace yet')
def test_sim_goals_are_clear_of_walls_and_obstacles():
    _, start, goals = load_goals(SIM_GOALS)
    boxes = world_boxes()
    assert len(boxes) >= 8  # four walls, four obstacles
    for g in goals:
        for name, x, y, sx, sy in boxes:
            dx = max(abs(g.x - x) - sx / 2, 0.0)
            dy = max(abs(g.y - y) - sy / 2, 0.0)
            assert math.hypot(dx, dy) >= 0.5 - 1e-9, f'goal ({g.x}, {g.y}) is too close to {name}'
        assert math.hypot(g.x - start.x, g.y - start.y) >= 0.75


def test_trial_row_and_summary():
    goal = Pose2D(1.0, -0.5)
    rows = [
        trial_row(1, 'sim', goal, 'SUCCEEDED', 12.3456, 0.0789),
        trial_row(2, 'sim', goal, 'SUCCEEDED', 20.0, 0.12),
        trial_row(3, 'sim', goal, 'TIMEOUT', 120.0, None),
    ]
    assert list(rows[0]) == CSV_COLUMNS
    assert rows[0]['time_s'] == 12.346 and rows[0]['final_error_m'] == 0.079
    assert rows[2]['final_error_m'] == ''
    s = summarise(rows)
    assert (s['trials'], s['succeeded']) == (3, 2)
    assert s['success_rate'] == pytest.approx(2 / 3)
    assert s['success_ci95'] == pytest.approx(list(wilson_interval(2, 3)))
    # Medians count successful trials only.
    assert s['median_time_s'] == pytest.approx((12.346 + 20.0) / 2)
    assert s['median_final_error_m'] == pytest.approx((0.079 + 0.12) / 2)
    with pytest.raises(ValueError):
        trial_row(1, 'gazebo', goal, 'SUCCEEDED', 1.0, 0.0)


def test_results_files(tmp_path):
    rows = [trial_row(1, 'real', Pose2D(0.5, 0.5), 'FAILED', 30.0, 0.4)]
    csv_path, json_path = write_results(tmp_path / 'nav_goals', 'real_x', rows, {'driver': 'SP'})
    with csv_path.open() as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == CSV_COLUMNS  # plan 7.4; columns only ever appended
        assert next(reader)['result'] == 'FAILED'
    assert json.loads(json_path.read_text()) == {'driver': 'SP'}
