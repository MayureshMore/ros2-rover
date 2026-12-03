"""Show the rover model: description.launch.py plus joint_state_publisher and RViz.

    ros2 launch rover_description display.launch.py
    ros2 launch rover_description display.launch.py rviz:=false

joint_state_publisher holds the wheel joints at zero so the TF tree is
complete without the base controller. Leave it off (jsp:=false) once the base
controller publishes /joint_states. Bringup includes description.launch.py
instead of this file.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare('rover_description')
    use_sim_time = LaunchConfiguration('use_sim_time')
    sim_time_param = {'use_sim_time': ParameterValue(use_sim_time, value_type=bool)}

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                'use_sim_time',
                default_value='false',
                description='Use /clock from Gazebo instead of the system clock',
            ),
            DeclareLaunchArgument(
                'rviz', default_value='true', description='Start RViz with display.rviz'
            ),
            DeclareLaunchArgument(
                'jsp',
                default_value='true',
                description='Start joint_state_publisher (off once the base controller runs)',
            ),
            IncludeLaunchDescription(
                PathJoinSubstitution([share, 'launch', 'description.launch.py']),
                launch_arguments={'use_sim_time': use_sim_time}.items(),
            ),
            Node(
                package='joint_state_publisher',
                executable='joint_state_publisher',
                parameters=[sim_time_param],
                condition=IfCondition(LaunchConfiguration('jsp')),
            ),
            Node(
                package='rviz2',
                executable='rviz2',
                arguments=['-d', PathJoinSubstitution([share, 'rviz', 'display.rviz'])],
                parameters=[sim_time_param],
                condition=IfCondition(LaunchConfiguration('rviz')),
            ),
        ]
    )
