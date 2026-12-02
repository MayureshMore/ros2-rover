"""The stack on the rover's Pi with one command (plan task MM-7).

    ros2 launch rover_bringup robot.launch.py [mode:=none]

Run it on the Pi in the robot image, on the host's network so the laptop and
the micro-ROS agent see the nodes:

    docker run --rm -it --net=host --ipc=host ros2-rover:robot \\
        ros2 launch rover_bringup robot.launch.py

It starts:
- robot_state_publisher with rover_description's URDF;
- rover_base's base controller: /wheel_cmd to the ESP32, and /odom and the
  odom -> base_link transform from the ESP32's /wheel_states;
- twist_mux and the link monitor (twist_mux.launch.py), which stop the wheels
  when /wheel_states goes stale;
- in mode:=mapping (the default), slam_toolbox through rover_navigation's
  slam.launch.py; mode:=none starts no mapping, for bench and driving tests.

Not here:
- The micro-ROS agent runs as a systemd service (scripts/pi/setup.sh), so it
  starts when the ESP32 is plugged in and keeps running across launches.
- The lidar driver joins when ZP-7 picks it: the apt rplidar_ros (2.1.0) has
  no launch file for the RPLIDAR C1, while Slamtec's sllidar_ros2 lists it.
- mode:=navigation (Nav2 on a saved map) joins when ZP-5 adds Nav2's
  launch file.
- The laptop view (monitor.launch.py) runs on the laptop, not the Pi.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import (
    Command,
    EqualsSubstitution,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def include(package, launch_file, condition=None):
    return IncludeLaunchDescription(
        PathJoinSubstitution([FindPackageShare(package), 'launch', launch_file]),
        launch_arguments={'use_sim_time': 'false'}.items(),
        condition=condition,
    )


def generate_launch_description():
    description = FindPackageShare('rover_description')
    urdf = PathJoinSubstitution([description, 'urdf', 'rover.urdf.xacro'])
    robot_description = ParameterValue(Command(['xacro ', urdf]), value_type=str)
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                'mode',
                default_value='mapping',
                choices=['mapping', 'none'],
                description='mapping: slam_toolbox builds a map; none: no mapping',
            ),
            Node(
                package='robot_state_publisher',
                executable='robot_state_publisher',
                parameters=[{'robot_description': robot_description}],
                output='screen',
            ),
            include('rover_base', 'base_controller.launch.py'),
            include('rover_bringup', 'twist_mux.launch.py'),
            include(
                'rover_navigation',
                'slam.launch.py',
                IfCondition(EqualsSubstitution(LaunchConfiguration('mode'), 'mapping')),
            ),
        ]
    )
