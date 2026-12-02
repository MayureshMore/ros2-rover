"""In sim, the base controller's stop on a stale /cmd_vel, in front of Gazebo.

On the rover the base controller sends /wheel_cmd only while /cmd_vel is less
than 0.5 s old, and zeros after that (docs/interfaces.md). So when twist_mux
locks, or teleop stops, the wheels stop. Gazebo's DiffDrive has no such
timeout and keeps the last /cmd_vel forever, so the sim rover would keep
driving. This node passes /cmd_vel on to cmd_vel_sim, which sim.launch.py
bridges to Gazebo instead, at a fixed rate, and sends zeros once /cmd_vel is
older than timeout_s.

Parameters: timeout_s (default 0.5), rate_hz (default 20).
"""

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node


def command(now_s, last, last_s, timeout_s):
    """Return the Twist to send: the last one while it is fresh, else zero."""
    if last is None or now_s - last_s > timeout_s or now_s < last_s:
        return Twist()
    return last


class SimCmdVel(Node):
    def __init__(self, **kwargs):
        super().__init__('sim_cmd_vel', **kwargs)
        self.timeout_s = self.declare_parameter('timeout_s', 0.5).value
        rate_hz = self.declare_parameter('rate_hz', 20.0).value
        self._last = None
        self._last_s = 0.0
        self._pub = self.create_publisher(Twist, 'cmd_vel_sim', 10)
        self.create_subscription(Twist, 'cmd_vel', self._on_cmd_vel, 10)
        self.create_timer(1.0 / rate_hz, self._send)

    def _now_s(self):
        return self.get_clock().now().nanoseconds / 1e9

    def _on_cmd_vel(self, msg):
        self._last = msg
        self._last_s = self._now_s()

    def _send(self):
        self._pub.publish(command(self._now_s(), self._last, self._last_s, self.timeout_s))


def main(args=None):
    rclpy.init(args=args)
    node = SimCmdVel()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
