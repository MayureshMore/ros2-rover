"""Nav2 with this package's params really comes up and drives the rover to a goal.

No Gazebo: Nav2's loopback simulator moves the robot from /cmd_vel and fakes the
scan from a small room map written by the test. This catches lifecycle
failures (a bad parameter stops a server from activating), frame mismatches
and an output topic nothing listens to.
"""

import math
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

rclpy = pytest.importorskip('rclpy')
pytest.importorskip('nav2_simple_commander')

from geometry_msgs.msg import PoseStamped  # noqa: E402
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult  # noqa: E402
from rclpy.time import Time  # noqa: E402
from tf2_ros import Buffer, TransformListener  # noqa: E402

LAUNCH = Path(__file__).resolve().parent / 'nav2_loopback.launch.py'
RES = 0.05
ROOM_W, ROOM_H = 5.0, 4.0  # metres; the map is centred on the start pose
GOAL = (1.0, 0.5)


def write_room_map(folder):
    """A walled 5 x 4 m room as a map_server .pgm and .yaml; returns the .yaml path."""
    w, h = round(ROOM_W / RES), round(ROOM_H / RES)
    wall = 2  # cells
    pixels = bytearray()
    for row in range(h):
        for col in range(w):
            edge = row < wall or row >= h - wall or col < wall or col >= w - wall
            pixels.append(0 if edge else 254)  # black = occupied, white = free
    (folder / 'room.pgm').write_bytes(f'P5\n{w} {h}\n255\n'.encode() + bytes(pixels))
    yaml_path = folder / 'room.yaml'
    yaml_path.write_text(
        'image: room.pgm\nmode: trinary\n'
        f'resolution: {RES}\norigin: [{-ROOM_W / 2}, {-ROOM_H / 2}, 0.0]\n'
        'negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.25\n'
    )
    return yaml_path


def pose(navigator, x, y):
    msg = PoseStamped()
    msg.header.frame_id = 'map'
    msg.header.stamp = navigator.get_clock().now().to_msg()
    msg.pose.position.x = x
    msg.pose.position.y = y
    msg.pose.orientation.w = 1.0
    return msg


@pytest.fixture
def isolated_domain(monkeypatch):
    # A domain of its own, so other tests and CI jobs can't cross-talk.
    domain = str(150 + os.getpid() % 80)
    monkeypatch.setenv('ROS_DOMAIN_ID', domain)
    return domain


def test_nav2_reaches_a_goal(isolated_domain, tmp_path):
    map_yaml = write_room_map(tmp_path)
    launch = subprocess.Popen(
        ['ros2', 'launch', str(LAUNCH), f'map:={map_yaml}'],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    rclpy.init()
    navigator = BasicNavigator(f'nav2_test_{isolated_domain}')
    tf_buffer = Buffer()
    TransformListener(tf_buffer, navigator)
    result, final_xy = None, None
    try:
        # The loopback simulator only starts moving the robot (and publishing
        # map->odom) after an initial pose, and the costmaps wait for that
        # transform before they activate. So: initial pose first, then Nav2.
        deadline = time.monotonic() + 90.0
        while not tf_buffer.can_transform('map', 'base_link', Time()):
            assert time.monotonic() < deadline, 'no map->base_link after the initial pose'
            assert launch.poll() is None, 'the launch exited early'
            navigator.setInitialPose(pose(navigator, 0.0, 0.0))
            for _ in range(10):
                rclpy.spin_once(navigator, timeout_sec=0.1)
        navigator.waitUntilNav2Active(localizer='map_server')

        assert navigator.goToPose(pose(navigator, *GOAL)), 'goal rejected'
        start = time.monotonic()
        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)
            if time.monotonic() - start > 120.0:  # plan section 6's time limit
                navigator.cancelTask()
                break
        result = navigator.getResult()
        t = tf_buffer.lookup_transform('map', 'base_link', Time())
        final_xy = (t.transform.translation.x, t.transform.translation.y)
    finally:
        navigator.destroy_node()
        rclpy.try_shutdown()
        os.killpg(launch.pid, signal.SIGINT)
        try:
            output, _ = launch.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(launch.pid, signal.SIGKILL)
            output, _ = launch.communicate()

    errors = '\n'.join(line for line in output.splitlines() if 'ERROR' in line or 'WARN' in line)
    assert result == TaskResult.SUCCEEDED, f'Nav2 result {result}.\n{errors[-4000:]}'
    error = math.hypot(final_xy[0] - GOAL[0], final_xy[1] - GOAL[1])
    assert error <= 0.15 + 0.05, f'ended {error:.3f} m from the goal'  # xy_goal_tolerance + slack
