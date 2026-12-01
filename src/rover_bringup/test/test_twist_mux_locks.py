"""twist_mux with this package's config, the link monitor and a fake rover.

twist_mux runs as its own process with config/twist_mux.yaml. The link monitor
and a driver node that plays teleop and the ESP32's /wheel_states run in this
process. Each test runs in its own namespace, so parallel runs stay apart.
"""

import subprocess
import time
import uuid
from pathlib import Path

import pytest
import rclpy
import yaml
from ament_index_python.packages import get_package_prefix, get_package_share_directory
from geometry_msgs.msg import Twist
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rover_network.link_monitor import LinkMonitor
from sensor_msgs.msg import JointState
from std_msgs.msg import Bool

STALE_S = 0.5  # link_monitor's default stale_timeout_s
HOLD_S = 1.0  # link_monitor's default recover_hold_s
LOCK_TIMEOUT_S = 0.5  # config/twist_mux.yaml, locks.link.timeout
# Slack for timers, discovery and a busy CI runner.
SLACK_S = 0.5


@pytest.fixture
def ros():
    rclpy.init()
    yield
    rclpy.try_shutdown()


@pytest.fixture
def namespace():
    return f'/mux_test_{uuid.uuid4().hex[:8]}'


@pytest.fixture
def twist_mux(namespace, tmp_path):
    config = Path(get_package_share_directory('rover_bringup')) / 'config' / 'twist_mux.yaml'
    # The config is keyed by node name; '/**' applies it in the test namespace.
    params = yaml.safe_load(config.read_text())['twist_mux']
    params_file = tmp_path / 'twist_mux.yaml'
    params_file.write_text(yaml.safe_dump({'/**': params}))
    exe = Path(get_package_prefix('twist_mux')) / 'lib' / 'twist_mux' / 'twist_mux'
    log_path = tmp_path / 'twist_mux.log'
    with log_path.open('w') as log:
        proc = subprocess.Popen(
            [
                str(exe),
                '--ros-args',
                '--params-file',
                str(params_file),
                '-r',
                f'__ns:={namespace}',
                '-r',
                'cmd_vel_out:=cmd_vel',
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        yield log_path
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


class Driver(Node):
    """Plays teleop and the ESP32, and records when /cmd_vel messages arrive."""

    def __init__(self, namespace):
        super().__init__('mux_test_driver', namespace=namespace)
        self.send_wheel_states = False
        self.send_link_ok = False  # publish link_lock=false, as the monitor would
        self.e_stop = None  # None: publish nothing; True or False: publish that
        self.received = []
        self._teleop = self.create_publisher(Twist, 'cmd_vel/teleop', 10)
        self._wheels = self.create_publisher(JointState, 'wheel_states', 10)
        self._link = self.create_publisher(Bool, 'link_lock', 10)
        self._e_stop = self.create_publisher(Bool, 'e_stop', 10)
        self.create_subscription(Twist, 'cmd_vel', self._on_cmd_vel, 10)
        self.create_timer(0.05, self._tick_teleop)  # 20 Hz
        self.create_timer(0.02, self._tick_wheels)  # 50 Hz, as the ESP32
        self.create_timer(0.1, self._tick_locks)  # 10 Hz

    def _on_cmd_vel(self, _msg):
        self.received.append(time.monotonic())

    def _tick_teleop(self):
        msg = Twist()
        msg.linear.x = 0.1
        self._teleop.publish(msg)

    def _tick_wheels(self):
        if self.send_wheel_states:
            msg = JointState(name=['left_wheel_joint', 'right_wheel_joint'])
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.position = [0.0, 0.0]
            msg.velocity = [0.0, 0.0]
            self._wheels.publish(msg)

    def _tick_locks(self):
        if self.send_link_ok:
            self._link.publish(Bool(data=False))
        if self.e_stop is not None:
            self._e_stop.publish(Bool(data=self.e_stop))

    def received_since(self, t):
        return [r for r in self.received if r >= t]


def spin_for(executor, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.01)


def spin_until(executor, condition, timeout_s):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if condition():
            return True
        executor.spin_once(timeout_sec=0.01)
    return condition()


def make_executor(*nodes):
    executor = SingleThreadedExecutor()
    for node in nodes:
        executor.add_node(node)
    return executor


def wait_for_mux(executor, driver, log_path):
    def up():
        return (
            driver.count_subscribers('cmd_vel/teleop') >= 1
            and driver.count_subscribers('link_lock') >= 1
            and driver.count_subscribers('e_stop') >= 1
            and driver.count_publishers('cmd_vel') >= 1
        )

    assert spin_until(executor, up, 30.0), 'twist_mux did not start:\n' + log_path.read_text()


def test_link_monitor_gates_teleop(ros, namespace, twist_mux):
    monitor = LinkMonitor(namespace=namespace)
    driver = Driver(namespace)
    executor = make_executor(monitor, driver)
    try:
        wait_for_mux(executor, driver, twist_mux)

        # No /wheel_states yet: teleop is sent but nothing reaches /cmd_vel.
        spin_for(executor, 1.5)
        assert driver.received == []

        # The ESP32 link comes up: /cmd_vel flows once the hold has passed.
        driver.send_wheel_states = True
        t_up = time.monotonic()
        assert spin_until(executor, lambda: driver.received, HOLD_S + 3.0)
        first_s = driver.received[0] - t_up
        assert first_s >= HOLD_S - 0.05, f'unlocked {first_s:.3f} s after the link came up'
        spin_for(executor, 1.0)
        assert len(driver.received_since(t_up + HOLD_S + SLACK_S)) >= 10

        # The link drops: /cmd_vel stops while teleop keeps sending.
        driver.send_wheel_states = False
        t_down = time.monotonic()
        spin_for(executor, 2.0)
        last_s = driver.received[-1] - t_down
        print(f'unlock {first_s:.3f} s after the link came up; last /cmd_vel {last_s:.3f} s after')
        assert last_s < STALE_S + SLACK_S
        assert monitor.status.locked
        assert monitor.lock_events == 1
    finally:
        executor.shutdown()
        monitor.destroy_node()
        driver.destroy_node()


def test_link_lock_times_out_without_the_monitor(ros, namespace, twist_mux):
    driver = Driver(namespace)
    executor = make_executor(driver)
    try:
        wait_for_mux(executor, driver, twist_mux)
        driver.send_link_ok = True
        assert spin_until(executor, lambda: driver.received, 3.0)

        # The monitor's heartbeat stops (it crashed): twist_mux locks anyway.
        driver.send_link_ok = False
        t_quiet = time.monotonic()
        spin_for(executor, 2.0)
        last_s = driver.received[-1] - t_quiet
        print(f'last /cmd_vel {last_s:.3f} s after the link_lock heartbeat stopped')
        assert last_s < LOCK_TIMEOUT_S + SLACK_S
    finally:
        executor.shutdown()
        driver.destroy_node()


def test_e_stop_stops_and_releases(ros, namespace, twist_mux):
    driver = Driver(namespace)
    executor = make_executor(driver)
    try:
        wait_for_mux(executor, driver, twist_mux)
        driver.send_link_ok = True
        driver.e_stop = False
        assert spin_until(executor, lambda: driver.received, 3.0)

        driver.e_stop = True
        t_stop = time.monotonic()
        spin_for(executor, 1.5)
        assert driver.received_since(t_stop + SLACK_S) == []

        driver.e_stop = False
        t_release = time.monotonic()
        assert spin_until(executor, lambda: driver.received_since(t_release), 2.0)
    finally:
        executor.shutdown()
        driver.destroy_node()
