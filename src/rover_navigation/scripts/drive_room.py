#!/usr/bin/env python3
"""Scripted teleop for mapping the sim room (ZP-4): publishes /cmd_vel like teleop_twist_keyboard.

The route stays on the y = 0 line, which the world's obstacles leave clear,
and turns on the spot at three points so the lidar sees every wall and
obstacle side. Timing uses sim time (/clock), so a slow sim drives the same
route.

    ros2 run rover_navigation drive_room.py
"""

import math

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.parameter import Parameter

SPIN = 0.5  # rad/s
SPEED = 0.2  # m/s
# (linear m/s, angular rad/s, sim seconds)
ROUTE = [
    (0.0, SPIN, 2 * math.pi / SPIN),  # full turn at the start
    (SPEED, 0.0, 1.2 / SPEED),  # forward to x = 1.2
    (0.0, SPIN, 2 * math.pi / SPIN),  # full turn
    (0.0, SPIN, math.pi / SPIN),  # face -x
    (SPEED, 0.0, 2.4 / SPEED),  # back to x = -1.2
    (0.0, SPIN, 2 * math.pi / SPIN),  # full turn
    (0.0, SPIN, math.pi / SPIN),  # face +x
    (SPEED, 0.0, 1.2 / SPEED),  # back to the start
    (0.0, 0.0, 2.0),  # stop and let SLAM catch up
]


class DriveRoom(Node):
    def __init__(self):
        super().__init__('drive_room', parameter_overrides=[Parameter('use_sim_time', value=True)])
        self._pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self._leg = 0
        self._leg_start = None
        self.done = False
        self.create_timer(0.05, self._tick)

    def _tick(self):
        now = self.get_clock().now().nanoseconds * 1e-9
        if now == 0.0:
            return  # no /clock yet
        if self._leg_start is None:
            self._leg_start = now
        linear, angular, duration = ROUTE[self._leg]
        if now - self._leg_start >= duration:
            self._leg += 1
            self._leg_start = now
            if self._leg == len(ROUTE):
                self._pub.publish(Twist())
                self.done = True
                return
            linear, angular, duration = ROUTE[self._leg]
            self.get_logger().info(f'leg {self._leg}: v={linear} w={angular} for {duration:.1f} s')
        cmd = Twist()
        cmd.linear.x = linear
        cmd.angular.z = angular
        self._pub.publish(cmd)


def main():
    rclpy.init()
    node = DriveRoom()
    while rclpy.ok() and not node.done:
        rclpy.spin_once(node, timeout_sec=0.05)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
