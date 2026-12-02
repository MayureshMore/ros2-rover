"""sim_cmd_vel passes a fresh /cmd_vel on to Gazebo and zeros a stale one."""

import time
import uuid

import pytest
import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from rover_bringup.sim_cmd_vel import SimCmdVel, command


def twist(x):
    msg = Twist()
    msg.linear.x = x
    return msg


def test_command_passes_a_fresh_twist():
    assert command(10.2, twist(0.3), 10.0, 0.5).linear.x == 0.3


def test_command_zeros_a_stale_or_missing_twist():
    assert command(10.6, twist(0.3), 10.0, 0.5) == Twist()
    assert command(1.0, None, 0.0, 0.5) == Twist()


def test_command_zeros_when_the_clock_goes_back():
    # A sim restart resets /clock; an old command must not count as fresh.
    assert command(9.0, twist(0.3), 10.0, 0.5) == Twist()


@pytest.fixture
def ros():
    rclpy.init()
    yield
    rclpy.try_shutdown()


def test_node_forwards_then_zeros(ros):
    namespace = f'/t{uuid.uuid4().hex[:8]}'
    node = SimCmdVel(
        namespace=namespace,
        parameter_overrides=[
            Parameter('timeout_s', value=0.3),
            Parameter('rate_hz', value=50.0),
        ],
    )
    probe = rclpy.create_node('probe', namespace=namespace)
    received = []
    probe.create_subscription(Twist, 'cmd_vel_sim', lambda m: received.append(m.linear.x), 10)
    pub = probe.create_publisher(Twist, 'cmd_vel', 10)
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    executor.add_node(probe)

    def spin(seconds, send=False):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if send:
                pub.publish(twist(0.3))
            executor.spin_once(timeout_sec=0.02)

    try:
        spin(1.0, send=True)
        assert 0.3 in received
        received.clear()
        spin(0.8)  # nothing sent: past the 0.3 s timeout
        assert received and received[-1] == 0.0
    finally:
        executor.shutdown()
        node.destroy_node()
        probe.destroy_node()
