"""Nav2 parameters and launch file: frames, plain Twist, controller and robot size."""

import importlib.util
import math
from pathlib import Path

import pytest
import yaml

PKG = Path(__file__).resolve().parents[1]
PARAMS = PKG / 'config' / 'nav2_params.yaml'
LAUNCH = PKG / 'launch' / 'navigation.launch.py'
GEOMETRY = PKG.parent / 'rover_description' / 'config' / 'rover_geometry.yaml'

# Nodes that publish or read velocity commands (nav2_util TwistPublisher/Subscriber).
TWIST_NODES = [
    'controller_server',
    'behavior_server',
    'velocity_smoother',
    'collision_monitor',
    'docking_server',
]
FRAME_KEYS = {'robot_base_frame', 'base_frame_id', 'base_frame'}


@pytest.fixture(scope='module')
def params():
    return yaml.safe_load(PARAMS.read_text())


def node(params, name):
    return params[name]['ros__parameters']


def walk(tree, path=()):
    if isinstance(tree, dict):
        for key, value in tree.items():
            yield path + (key,), value
            yield from walk(value, path + (key,))


def test_every_base_frame_is_base_link(params):
    found = [(p, v) for p, v in walk(params) if p[-1] in FRAME_KEYS]
    assert len(found) >= 8
    for path, value in found:
        assert value == 'base_link', '/'.join(path)  # no base_footprint (plan 7.2)
    assert node(params, 'amcl')['global_frame_id'] == 'map'
    assert node(params, 'amcl')['odom_frame_id'] == 'odom'


def test_velocity_commands_stay_plain_twist(params):
    for name in TWIST_NODES:
        assert node(params, name)['enable_stamped_cmd_vel'] is False, name
    assert node(params, 'collision_monitor')['cmd_vel_out_topic'] == 'cmd_vel'


def test_controller_is_rpp_within_the_smoother_limits(params):
    ctrl = node(params, 'controller_server')
    rpp = ctrl['FollowPath']
    assert rpp['plugin'].endswith('RegulatedPurePursuitController')
    smoother = node(params, 'velocity_smoother')
    assert rpp['desired_linear_vel'] <= smoother['max_velocity'][0]
    assert rpp['rotate_to_heading_angular_vel'] <= smoother['max_velocity'][2]
    assert rpp['regulated_linear_scaling_min_speed'] < rpp['desired_linear_vel']
    assert rpp['min_lookahead_dist'] <= rpp['lookahead_dist'] <= rpp['max_lookahead_dist']


def test_both_costmaps_use_the_same_robot_radius(params):
    local = params['local_costmap']['local_costmap']['ros__parameters']
    glob = params['global_costmap']['global_costmap']['ros__parameters']
    assert local['robot_radius'] == glob['robot_radius']
    for costmap in (local, glob):
        assert costmap['inflation_layer']['inflation_radius'] > costmap['robot_radius']


def footprint_radius(geom):
    """Farthest point of the chassis, wheels and caster from base_link."""
    x0 = geom['chassis_x_offset_m'] - geom['chassis_length_m'] / 2
    x1 = geom['chassis_x_offset_m'] + geom['chassis_length_m'] / 2
    half_w = geom['chassis_width_m'] / 2
    chassis = max(math.hypot(x, half_w) for x in (x0, x1))
    wheel_y = geom['wheel_separation_m'] / 2 + geom['wheel_width_m'] / 2
    wheels = math.hypot(geom['wheel_radius_m'], wheel_y)
    caster = abs(geom['caster_x_m']) + geom['caster_radius_m']
    return max(chassis, wheels, caster)


@pytest.mark.skipif(not GEOMETRY.exists(), reason='rover_description is not in this workspace yet')
def test_robot_radius_covers_the_geometry(params):
    geom = yaml.safe_load(GEOMETRY.read_text())
    needed = footprint_radius(geom)
    radius = params['local_costmap']['local_costmap']['ros__parameters']['robot_radius']
    # Covers the rover, but not so loosely that narrow gaps close for no reason.
    assert needed <= radius <= needed + 0.05, f'needs {needed:.3f} m'


def test_launch_declares_its_arguments():
    pytest.importorskip('launch_ros')
    pytest.importorskip('nav2_common')
    spec = importlib.util.spec_from_file_location('navigation_launch', LAUNCH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ld = module.generate_launch_description()
    names = {a.name for a in ld.get_launch_arguments()}
    assert {'use_sim_time', 'map', 'params_file', 'localization', 'cmd_vel_topic'} <= names
