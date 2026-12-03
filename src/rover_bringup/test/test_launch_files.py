"""The launch files load and start the nodes they say they start."""

from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch.launch_description_sources import get_launch_description_from_python_launch_file
from launch_ros.actions import Node

SHARE = Path(get_package_share_directory('rover_bringup'))


def test_twist_mux_launch_starts_twist_mux_and_the_link_monitor():
    description = get_launch_description_from_python_launch_file(
        str(SHARE / 'launch' / 'twist_mux.launch.py')
    )
    nodes = [e for e in description.entities if isinstance(e, Node)]
    assert sorted(n.node_package for n in nodes) == ['rover_network', 'twist_mux']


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
