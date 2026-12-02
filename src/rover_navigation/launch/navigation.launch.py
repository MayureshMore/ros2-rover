"""Nav2 for the rover: AMCL on a saved map, plus planning and control.

    ros2 launch rover_navigation navigation.launch.py use_sim_time:=true \\
        map:=$PWD/src/rover_navigation/maps/rover_room_sim.yaml

Includes nav2_bringup's own localization_launch.py and navigation_launch.py
(lifecycle managers included) with this package's nav2_params.yaml.

Arguments:
- map: the saved map's .yaml (from map_saver_cli, ZP-4).
- localization: 'amcl' (default) or 'none', when something else provides
  map->odom (slam_toolbox while mapping, or the loopback simulator in tests).
- cmd_vel_topic: where the collision monitor publishes. 'cmd_vel' (default)
  until twist_mux (MM-7) exists, then '/cmd_vel/nav' (plan 7.2).
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import (
    EqualsSubstitution,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.substitutions import FindPackageShare
from nav2_common.launch import RewrittenYaml


def generate_launch_description():
    share = FindPackageShare('rover_navigation')
    bringup = FindPackageShare('nav2_bringup')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')

    # Only the collision monitor has cmd_vel_out_topic, so this rewrite touches nothing else.
    params = RewrittenYaml(
        source_file=LaunchConfiguration('params_file'),
        param_rewrites={'cmd_vel_out_topic': LaunchConfiguration('cmd_vel_topic')},
        convert_types=True,
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument('use_sim_time', default_value='false'),
            DeclareLaunchArgument('autostart', default_value='true'),
            DeclareLaunchArgument(
                'params_file',
                default_value=PathJoinSubstitution([share, 'config', 'nav2_params.yaml']),
            ),
            DeclareLaunchArgument(
                'map', default_value=PathJoinSubstitution([share, 'maps', 'rover_room_sim.yaml'])
            ),
            DeclareLaunchArgument('localization', default_value='amcl', choices=['amcl', 'none']),
            DeclareLaunchArgument('cmd_vel_topic', default_value='cmd_vel'),
            IncludeLaunchDescription(
                PathJoinSubstitution([bringup, 'launch', 'localization_launch.py']),
                launch_arguments={
                    'map': LaunchConfiguration('map'),
                    'use_sim_time': use_sim_time,
                    'params_file': params,
                    'autostart': autostart,
                }.items(),
                condition=IfCondition(
                    EqualsSubstitution(LaunchConfiguration('localization'), 'amcl')
                ),
            ),
            IncludeLaunchDescription(
                PathJoinSubstitution([bringup, 'launch', 'navigation_launch.py']),
                launch_arguments={
                    'use_sim_time': use_sim_time,
                    'params_file': params,
                    'autostart': autostart,
                }.items(),
            ),
        ]
    )
