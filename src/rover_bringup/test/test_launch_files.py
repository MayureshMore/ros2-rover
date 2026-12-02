"""The launch files load and start the nodes they say they start."""

import re
from pathlib import Path

import pytest
import yaml
from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.launch_description_sources import get_launch_description_from_python_launch_file
from launch_ros.actions import Node, SetRemap

SHARE = Path(get_package_share_directory('rover_bringup'))


def load(name):
    return get_launch_description_from_python_launch_file(str(SHARE / 'launch' / name))


def walk(entities):
    # Into GroupActions, not into the included files: those need ZP's packages.
    for entity in entities:
        yield entity
        if isinstance(entity, GroupAction):
            yield from walk(entity.get_sub_entities())


def text(substitutions):
    if not isinstance(substitutions, list | tuple):
        substitutions = [substitutions]
    return ''.join(f"'{s}'" if isinstance(s, str) else s.describe() for s in substitutions)


def included(description):
    """Return {'package/file.launch.py': {argument: value}} for each include."""
    found = {}
    for entity in walk(description.entities):
        if isinstance(entity, IncludeLaunchDescription):
            where = text(entity.launch_description_source.location)
            package = re.search(r"pkg='(\w+)'", where).group(1)
            launch_file = re.search(r"'(\w+\.launch\.py)'", where).group(1)
            arguments = {
                text(key).strip("'"): text(value).strip("'")
                for key, value in entity.launch_arguments
            }
            found[f'{package}/{launch_file}'] = arguments
    return found


def mode_argument(description):
    return next(
        e
        for e in description.entities
        if isinstance(e, DeclareLaunchArgument) and e.name == 'mode'
    )


def test_twist_mux_launch_starts_twist_mux_and_the_link_monitor():
    description = get_launch_description_from_python_launch_file(
        str(SHARE / 'launch' / 'twist_mux.launch.py')
    )
    nodes = [e for e in description.entities if isinstance(e, Node)]
    assert sorted(n.node_package for n in nodes) == ['rover_network', 'twist_mux']


def test_monitor_launch_starts_the_aggregator_robot_monitor_and_rviz():
    description = get_launch_description_from_python_launch_file(
        str(SHARE / 'launch' / 'monitor.launch.py')
    )
    nodes = [e for e in description.entities if isinstance(e, Node)]
    assert sorted(n.node_package for n in nodes) == [
        'diagnostic_aggregator',
        'rqt_robot_monitor',
        'rviz2',
    ]


def test_monitor_rviz_shows_the_rover_topics():
    config = yaml.safe_load((SHARE / 'rviz' / 'monitor.rviz').read_text())
    manager = config['Visualization Manager']
    topics = {d['Topic']['Value'] for d in manager['Displays'] if 'Topic' in d}
    assert topics == {'/map', '/scan', '/odom', '/plan'}
    scan = next(d for d in manager['Displays'] if d['Name'] == 'LaserScan')
    assert scan['Topic']['Reliability Policy'] == 'Best Effort'
    tools = {t['Class']: t.get('Topic', {}).get('Value') for t in manager['Tools']}
    assert tools['rviz_default_plugins/SetGoal'] == '/goal_pose'


def test_config_blocks_every_source_with_both_locks():
    params = yaml.safe_load((SHARE / 'config' / 'twist_mux.yaml').read_text())
    params = params['twist_mux']['ros__parameters']
    assert params['use_stamped'] is False
    highest = max(t['priority'] for t in params['topics'].values())
    for lock in ('e_stop', 'link'):
        assert params['locks'][lock]['priority'] > highest
    # The link lock must expire, so a dead link monitor locks twist_mux.
    assert params['locks']['link']['timeout'] > 0.0
    assert params['locks']['link']['topic'] == 'link_lock'


def test_sim_launch_brings_up_the_whole_stack_on_sim_time():
    description = load('sim.launch.py')
    includes = included(description)
    assert sorted(includes) == [
        'rover_base/base_controller.launch.py',
        'rover_bringup/monitor.launch.py',
        'rover_bringup/twist_mux.launch.py',
        'rover_gazebo/gazebo.launch.py',
        'rover_navigation/slam.launch.py',
    ]
    assert all(arguments['use_sim_time'] == 'true' for arguments in includes.values())
    nodes = [e for e in walk(description.entities) if isinstance(e, Node)]
    assert [(n.node_package, n.node_executable) for n in nodes] == [
        ('rover_bringup', 'sim_cmd_vel')
    ]


def test_sim_gazebo_takes_velocity_from_sim_cmd_vel():
    # Gazebo's DiffDrive keeps the last command, so it must not read /cmd_vel.
    group = next(e for e in load('sim.launch.py').entities if isinstance(e, GroupAction))
    entities = group.get_sub_entities()
    remap = next(e for e in entities if isinstance(e, SetRemap))
    assert (text(remap.src), text(remap.dst)) == ("'cmd_vel'", "'cmd_vel_sim'")
    assert any(isinstance(e, IncludeLaunchDescription) for e in entities)


def test_robot_launch_brings_up_the_rover_stack_on_wall_time():
    description = load('robot.launch.py')
    includes = included(description)
    assert sorted(includes) == [
        'rover_base/base_controller.launch.py',
        'rover_bringup/twist_mux.launch.py',
        'rover_navigation/slam.launch.py',
    ]
    assert all(arguments['use_sim_time'] == 'false' for arguments in includes.values())
    nodes = [e for e in description.entities if isinstance(e, Node)]
    assert [n.node_package for n in nodes] == ['robot_state_publisher']


@pytest.mark.parametrize('name', ['sim.launch.py', 'robot.launch.py'])
def test_mode_defaults_to_mapping(name):
    mode = mode_argument(load(name))
    assert mode.choices == ['mapping', 'none']
    assert text(mode.default_value) == "'mapping'"
