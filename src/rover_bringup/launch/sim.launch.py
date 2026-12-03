"""The whole stack in Gazebo with one command (plan task MM-7).

    ros2 launch rover_bringup sim.launch.py                          # Gazebo window and RViz
    ros2 launch rover_bringup sim.launch.py headless:=true monitor:=false   # no display (CI)

It starts, all on Gazebo's /clock:
- rover_gazebo's gazebo.launch.py: the world, the rover, the ros_gz bridge and
  robot_state_publisher;
- rover_base's base controller, which turns /wheel_states into /odom and the
  odom -> base_link transform;
- twist_mux and the link monitor (twist_mux.launch.py), the same safety layer
  as on the rover;
- sim_cmd_vel between /cmd_vel and Gazebo: it zeros a /cmd_vel older than
  0.5 s, as the base controller does on the rover. Gazebo's DiffDrive keeps
  the last command forever, so without it a twist_mux lock would not stop
  the sim rover;
- in mode:=mapping (the default), slam_toolbox through rover_navigation's
  slam.launch.py; mode:=none starts no mapping, for driving tests;
- the laptop view, monitor.launch.py (monitor:=false skips it).
mode:=navigation (Nav2 on a saved map) joins when ZP-5 adds Nav2's launch
file.

Drive through twist_mux from another terminal, as on the rover:

    ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=cmd_vel/teleop
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import EqualsSubstitution, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node, SetRemap
from launch_ros.substitutions import FindPackageShare


def include(package, launch_file, condition=None, **arguments):
    return IncludeLaunchDescription(
        PathJoinSubstitution([FindPackageShare(package), 'launch', launch_file]),
        launch_arguments={'use_sim_time': 'true', **arguments}.items(),
        condition=condition,
    )


def generate_launch_description():
    def arg(name):
        return LaunchConfiguration(name)

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                'headless', default_value='false', description='Gazebo server only, no window'
            ),
            DeclareLaunchArgument(
                'world',
                default_value=PathJoinSubstitution(
                    [FindPackageShare('rover_gazebo'), 'worlds', 'rover_room.sdf']
                ),
                description='Gazebo world file',
            ),
            DeclareLaunchArgument('x', default_value='0.0', description='Start x in m'),
            DeclareLaunchArgument('y', default_value='0.0', description='Start y in m'),
            DeclareLaunchArgument('yaw', default_value='0.0', description='Start yaw in rad'),
            DeclareLaunchArgument(
                'mode',
                default_value='mapping',
                choices=['mapping', 'none'],
                description='mapping: slam_toolbox builds a map; none: no mapping',
            ),
            DeclareLaunchArgument(
                'monitor',
                default_value='true',
                description='Start the laptop view (RViz and rqt_robot_monitor)',
            ),
            # Gazebo's bridge takes its velocity from sim_cmd_vel, not /cmd_vel.
            GroupAction(
                [
                    SetRemap('cmd_vel', 'cmd_vel_sim'),
                    include(
                        'rover_gazebo',
                        'gazebo.launch.py',
                        headless=arg('headless'),
                        world=arg('world'),
                        x=arg('x'),
                        y=arg('y'),
                        yaw=arg('yaw'),
                    ),
                ]
            ),
            Node(
                package='rover_bringup',
                executable='sim_cmd_vel',
                parameters=[{'use_sim_time': True}],
                output='screen',
            ),
            include('rover_base', 'base_controller.launch.py'),
            include('rover_bringup', 'twist_mux.launch.py'),
            include(
                'rover_navigation',
                'slam.launch.py',
                IfCondition(EqualsSubstitution(arg('mode'), 'mapping')),
            ),
            include('rover_bringup', 'monitor.launch.py', IfCondition(arg('monitor'))),
        ]
    )
