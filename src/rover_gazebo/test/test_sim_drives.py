"""The sim really runs: gazebo.launch.py headless, a drive command, wheels and lidar answer.

ZP-2's done-when is "teleop moves the sim rover", shown as a GIF or as
/wheel_states velocities following the commands. This test is the second
form, run in CI with no display: it starts gazebo.launch.py headless:=true,
publishes /cmd_vel as teleop would, and checks that

- /wheel_states shows both wheels turning forward at the commanded speed,
  and the wheel positions advance;
- /wheel_states arrives at about 50 Hz of sim time (update_rate);
- /scan arrives in lidar_link and sees the room's walls (headless rendering);
- with /cmd_vel at zero the wheels stop.
"""

import math
import os
import signal
import subprocess
import time
import uuid
from pathlib import Path

import pytest
import yaml

rclpy = pytest.importorskip('rclpy')

from geometry_msgs.msg import Twist  # noqa: E402
from rclpy.executors import SingleThreadedExecutor  # noqa: E402
from rclpy.node import Node  # noqa: E402
from rclpy.qos import qos_profile_sensor_data  # noqa: E402
from rosgraph_msgs.msg import Clock  # noqa: E402
from sensor_msgs.msg import JointState, LaserScan  # noqa: E402

GEOMETRY = (
    Path(__file__).resolve().parents[2] / 'rover_description' / 'config' / 'rover_geometry.yaml'
)
SPEED = 0.2  # m/s forward, a gentle teleop speed
NAMES = ('left_wheel_joint', 'right_wheel_joint')


class Teleop(Node):
    """Publishes /cmd_vel like teleop and records what the sim sends back."""

    def __init__(self):
        super().__init__(f'sim_drive_test_{uuid.uuid4().hex[:6]}')
        self.cmd = Twist()
        self._pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_timer(0.1, lambda: self._pub.publish(self.cmd))
        self.wheels = []  # (sim time s, positions, velocities), wheels in NAMES order
        self.scans = []
        self.sim_time = None
        self.create_subscription(
            JointState, 'wheel_states', self._on_wheels, qos_profile_sensor_data
        )
        self.create_subscription(LaserScan, 'scan', self.scans.append, qos_profile_sensor_data)
        self.create_subscription(Clock, 'clock', self._on_clock, qos_profile_sensor_data)

    def _on_clock(self, msg):
        self.sim_time = msg.clock.sec + msg.clock.nanosec * 1e-9

    def _on_wheels(self, msg):
        if self.sim_time is None:
            return
        index = [msg.name.index(n) for n in NAMES]
        positions = [msg.position[i] for i in index]
        velocities = [msg.velocity[i] for i in index] if msg.velocity else [0.0, 0.0]
        self.wheels.append((self.sim_time, positions, velocities))


@pytest.fixture
def sim(monkeypatch, tmp_path):
    # Separate ROS and Gazebo transport domains, so parallel runs can't cross-talk.
    monkeypatch.setenv('ROS_DOMAIN_ID', str(150 + os.getpid() % 80))
    monkeypatch.setenv('GZ_PARTITION', f'sim_drive_test_{os.getpid()}')
    # Gazebo logs a lot: a file, not a pipe nobody reads while the test runs.
    log_path = tmp_path / 'gazebo_launch.log'
    log_file = log_path.open('w')
    launch = subprocess.Popen(
        ['ros2', 'launch', 'rover_gazebo', 'gazebo.launch.py', 'headless:=true'],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    rclpy.init()
    node = Teleop()
    executor = SingleThreadedExecutor()
    executor.add_node(node)

    def spin_until(done, timeout_s):
        end = time.monotonic() + timeout_s
        while time.monotonic() < end and not done():
            executor.spin_once(timeout_sec=0.05)
            if launch.poll() is not None:
                break
        return done()

    def log():
        log_file.flush()
        return log_path.read_text(errors='replace')[-4000:]

    yield node, spin_until, log
    executor.shutdown()
    node.destroy_node()
    rclpy.try_shutdown()
    os.killpg(launch.pid, signal.SIGINT)
    try:
        launch.wait(timeout=20)
    except subprocess.TimeoutExpired:
        os.killpg(launch.pid, signal.SIGKILL)
        launch.wait()
    log_file.close()


def test_teleop_moves_the_sim_rover(sim):
    node, spin_until, log = sim
    radius = yaml.safe_load(GEOMETRY.read_text())['wheel_radius_m']

    # Gazebo, the spawn and the bridge are up once wheel states and scans arrive.
    assert spin_until(lambda: node.wheels and node.scans, 120.0), (
        f'no /wheel_states or /scan within 120 s (wheels: {len(node.wheels)}, '
        f'scans: {len(node.scans)})\n{log()}'
    )

    # The scan is in lidar_link and sees the room's walls (6 x 4 m, so within 12 m).
    scan = node.scans[-1]
    assert scan.header.frame_id == 'lidar_link'
    hits = [r for r in scan.ranges if math.isfinite(r) and scan.range_min < r < scan.range_max]
    assert len(hits) > len(scan.ranges) // 2, f'only {len(hits)} of {len(scan.ranges)} rays hit'

    # About 50 Hz of sim time (update_rate in rover.gazebo.xacro), not every 2 ms step.
    t0 = node.wheels[-1][0]
    assert spin_until(lambda: node.wheels[-1][0] - t0 >= 2.0, 60.0), 'sim time did not advance'
    rate = sum(1 for w in node.wheels if w[0] > t0) / (node.wheels[-1][0] - t0)
    assert 40.0 <= rate <= 60.0, f'/wheel_states at {rate:.1f} Hz of sim time'

    # Drive forward: both wheels turn forward at about SPEED / radius.
    node.cmd.linear.x = SPEED
    start = node.wheels[-1]
    target = SPEED / radius
    assert spin_until(
        lambda: (
            all(v > 0.8 * target for v in node.wheels[-1][2])
            and node.wheels[-1][0] - start[0] > 2.0
        ),
        60.0,
    ), f'wheels did not reach {target:.1f} rad/s; last {node.wheels[-1][2]}'
    left, right = node.wheels[-1][2]
    assert left == pytest.approx(target, rel=0.2) and right == pytest.approx(target, rel=0.2)
    assert all(p > p0 for p, p0 in zip(node.wheels[-1][1], start[1], strict=True))

    # Stop: the wheels come to rest.
    node.cmd.linear.x = 0.0
    assert spin_until(lambda: all(abs(v) < 0.2 for v in node.wheels[-1][2]), 30.0), (
        f'wheels still turning after a zero command: {node.wheels[-1][2]}'
    )
