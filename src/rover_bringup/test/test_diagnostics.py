"""diagnostic_aggregator with this package's config groups the link monitor.

The aggregator runs as its own process with /diagnostics and
/diagnostics_agg remapped into a test namespace, so other tests' diagnostics
don't mix in.
"""

import subprocess
import time
import uuid
from pathlib import Path

import pytest
import rclpy
import yaml
from ament_index_python.packages import get_package_prefix, get_package_share_directory
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus
from rclpy.executors import SingleThreadedExecutor
from rover_network.link_monitor import DIAGNOSTIC_NAME


@pytest.fixture
def ros():
    rclpy.init()
    yield
    rclpy.try_shutdown()


@pytest.fixture
def ns():
    return f'/diag_test_{uuid.uuid4().hex[:8]}'


@pytest.fixture
def aggregator(ns, tmp_path):
    config = Path(get_package_share_directory('rover_bringup')) / 'config' / 'diagnostics.yaml'
    params = yaml.safe_load(config.read_text())['analyzers']
    params_file = tmp_path / 'diagnostics.yaml'
    params_file.write_text(yaml.safe_dump({'/**': params}))
    exe = Path(get_package_prefix('diagnostic_aggregator')) / 'lib'
    exe = exe / 'diagnostic_aggregator' / 'aggregator_node'
    log_path = tmp_path / 'aggregator.log'
    with log_path.open('w') as log:
        proc = subprocess.Popen(
            [
                str(exe),
                '--ros-args',
                '--params-file',
                str(params_file),
                '-r',
                f'__node:=analyzers_{uuid.uuid4().hex[:8]}',
                '-r',
                f'/diagnostics:={ns}/diagnostics',
                '-r',
                f'/diagnostics_agg:={ns}/diagnostics_agg',
                '-r',
                f'/diagnostics_toplevel_state:={ns}/diagnostics_toplevel_state',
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


def test_link_monitor_status_lands_under_esp32_link(ros, ns, aggregator):
    node = rclpy.create_node('diag_test_driver')
    received = []
    pub = node.create_publisher(DiagnosticArray, f'{ns}/diagnostics', 10)
    node.create_subscription(DiagnosticArray, f'{ns}/diagnostics_agg', received.append, 10)
    executor = SingleThreadedExecutor()
    executor.add_node(node)

    def publish():
        array = DiagnosticArray()
        array.header.stamp = node.get_clock().now().to_msg()
        array.status = [
            DiagnosticStatus(
                level=DiagnosticStatus.ERROR,
                name=DIAGNOSTIC_NAME,
                message='/wheel_states is 1.20 s old (limit 0.50 s)',
                hardware_id='esp32',
            )
        ]
        pub.publish(array)

    node.create_timer(0.2, publish)

    def link_entry():
        for msg in received:
            for status in msg.status:
                if status.name == '/Rover/ESP32 link':
                    return status
        return None

    try:
        deadline = time.monotonic() + 20.0
        while link_entry() is None and time.monotonic() < deadline:
            executor.spin_once(timeout_sec=0.05)
        entry = link_entry()
        assert entry is not None, 'no /Rover/ESP32 link entry:\n' + aggregator.read_text()
        assert entry.level == DiagnosticStatus.ERROR
        names = {s.name for msg in received for s in msg.status}
        assert f'/Rover/ESP32 link/{DIAGNOSTIC_NAME}' in names
    finally:
        executor.shutdown()
        node.destroy_node()
