"""twist_mux and the link monitor: the safety layer in front of /cmd_vel.

Every velocity source publishes to its own topic (cmd_vel/teleop,
cmd_vel/nav); twist_mux forwards the highest-priority one to /cmd_vel unless
a lock is on. robot.launch.py and sim.launch.py (plan task MM-7) include this
file.

    ros2 launch rover_bringup twist_mux.launch.py [use_sim_time:=true]
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    use_sim_time = ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)
    config = PathJoinSubstitution([FindPackageShare('rover_bringup'), 'config', 'twist_mux.yaml'])
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                'use_sim_time',
                default_value='false',
                description='Use /clock from Gazebo instead of the system clock',
            ),
            Node(
                package='twist_mux',
                executable='twist_mux',
                name='twist_mux',
                parameters=[config, {'use_sim_time': use_sim_time}],
                remappings=[('cmd_vel_out', 'cmd_vel')],
                output='screen',
            ),
            Node(
                package='rover_network',
                executable='link_monitor',
                name='link_monitor',
                parameters=[{'use_sim_time': use_sim_time}],
                output='screen',
            ),
        ]
    )
