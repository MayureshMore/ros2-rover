"""Nav2 with Nav2's loopback simulator instead of Gazebo, for test_nav2_runs.py.

    ros2 launch src/rover_navigation/test/nav2_loopback.launch.py map:=/abs/room.yaml

The loopback simulator integrates /cmd_vel into odom->base_link, publishes
map->odom from the initial pose and fakes /scan from the map. This file adds
the map server and the base_link->lidar_link transform the URDF would give,
and includes navigation.launch.py with localization:=none.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare('rover_navigation')
    params = PathJoinSubstitution([share, 'config', 'nav2_params.yaml'])
    return LaunchDescription(
        [
            DeclareLaunchArgument('map'),
            Node(
                package='nav2_map_server',
                executable='map_server',
                name='map_server',
                parameters=[{'yaml_filename': LaunchConfiguration('map')}],
            ),
            Node(
                package='nav2_lifecycle_manager',
                executable='lifecycle_manager',
                name='lifecycle_manager_test_map',
                parameters=[{'autostart': True, 'node_names': ['map_server']}],
            ),
            Node(
                package='tf2_ros',
                executable='static_transform_publisher',
                arguments=[
                    '--z',
                    '0.12',
                    '--frame-id',
                    'base_link',
                    '--child-frame-id',
                    'lidar_link',
                ],
            ),
            Node(
                package='nav2_loopback_sim',
                executable='loopback_simulator',
                name='loopback_simulator',
                parameters=[params, {'publish_clock': False}],
            ),
            IncludeLaunchDescription(
                PathJoinSubstitution([share, 'launch', 'navigation.launch.py']),
                launch_arguments={'localization': 'none', 'use_sim_time': 'false'}.items(),
            ),
        ]
    )
