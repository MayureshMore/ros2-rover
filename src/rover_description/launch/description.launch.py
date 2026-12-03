"""robot_state_publisher with the rover URDF, and nothing else.

    ros2 launch rover_description description.launch.py [use_sim_time:=true]

For bringup (robot.launch.py, sim.launch.py) and display.launch.py to
include: the URDF command lives only here. No joint_state_publisher, because
the base controller publishes /joint_states, and no RViz, because the Pi has
no display.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    xacro_file = PathJoinSubstitution(
        [FindPackageShare('rover_description'), 'urdf', 'rover.urdf.xacro']
    )
    robot_description = ParameterValue(Command(['xacro ', xacro_file]), value_type=str)
    use_sim_time = ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                'use_sim_time',
                default_value='false',
                description='Use /clock from Gazebo instead of the system clock',
            ),
            Node(
                package='robot_state_publisher',
                executable='robot_state_publisher',
                parameters=[
                    {'robot_description': robot_description, 'use_sim_time': use_sim_time}
                ],
            ),
        ]
    )
