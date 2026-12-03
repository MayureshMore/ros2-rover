"""The laptop's view of the rover: RViz and a diagnostics monitor.

Runs on the laptop, for example in `rover-desktop` (docker/desktop.sh). It
reads the rover's topics over DDS, so it sees what the Wi-Fi delivers.
diagnostic_aggregator runs here too, so the Pi doesn't spend CPU on it.

    ros2 launch rover_bringup monitor.launch.py [rviz:=false] [robot_monitor:=false]
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare('rover_bringup')
    use_sim_time = ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                'use_sim_time',
                default_value='false',
                description='Use /clock from Gazebo instead of the system clock',
            ),
            DeclareLaunchArgument(
                'rviz', default_value='true', description='Start RViz with monitor.rviz'
            ),
            DeclareLaunchArgument(
                'robot_monitor',
                default_value='true',
                description='Start rqt_robot_monitor for /diagnostics',
            ),
            Node(
                package='diagnostic_aggregator',
                executable='aggregator_node',
                name='analyzers',
                parameters=[
                    PathJoinSubstitution([share, 'config', 'diagnostics.yaml']),
                    {'use_sim_time': use_sim_time},
                ],
                output='screen',
            ),
            Node(
                package='rqt_robot_monitor',
                executable='rqt_robot_monitor',
                parameters=[{'use_sim_time': use_sim_time}],
                condition=IfCondition(LaunchConfiguration('robot_monitor')),
            ),
            Node(
                package='rviz2',
                executable='rviz2',
                arguments=['-d', PathJoinSubstitution([share, 'rviz', 'monitor.rviz'])],
                parameters=[{'use_sim_time': use_sim_time}],
                condition=IfCondition(LaunchConfiguration('rviz')),
            ),
        ]
    )
