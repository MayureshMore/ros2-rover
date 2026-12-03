"""Link monitor: locks twist_mux while the ESP32's /wheel_states is stale.

If the micro-ROS agent dies, the ESP32 is unplugged or its firmware hangs,
/wheel_states stops arriving. The monitor then sets the link lock on
link_lock, which twist_mux uses to drop every velocity command, and reports
the link on /diagnostics. It publishes link_lock at lock_rate_hz even when
nothing changes, and twist_mux has a timeout on it, so if the monitor itself
dies, twist_mux locks too.

    ros2 run rover_network link_monitor

Parameters: stale_timeout_s (0.5), recover_hold_s (1.0), lock_rate_hz (10.0),
diagnostics_rate_hz (1.0). See docs/decisions.md, "Link-drop handling".
"""

import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from std_msgs.msg import Bool

from rover_network.link_watch import OK, RECOVERING, LinkStatus, LinkWatch

DIAGNOSTIC_NAME = 'link_monitor: ESP32 link'
LEVELS = {OK: DiagnosticStatus.OK, RECOVERING: DiagnosticStatus.WARN}


class LinkMonitor(Node):
    def __init__(self, **kwargs):
        super().__init__('link_monitor', **kwargs)
        stale_timeout_s = self.declare_parameter('stale_timeout_s', 0.5).value
        recover_hold_s = self.declare_parameter('recover_hold_s', 1.0).value
        lock_rate_hz = self.declare_parameter('lock_rate_hz', 10.0).value
        diagnostics_rate_hz = self.declare_parameter('diagnostics_rate_hz', 1.0).value
        if lock_rate_hz <= 0.0 or diagnostics_rate_hz <= 0.0:
            raise ValueError('lock_rate_hz and diagnostics_rate_hz must be > 0')

        self._watch = LinkWatch(stale_timeout_s, recover_hold_s)
        self._status = self._watch.check(self._now_s())
        self.lock_events = 0

        self._lock_pub = self.create_publisher(Bool, 'link_lock', 10)
        self._diag_pub = self.create_publisher(DiagnosticArray, '/diagnostics', 10)
        # Best effort receives from both reliable and best-effort publishers,
        # and a liveness check does not need retransmissions.
        self.create_subscription(
            JointState, 'wheel_states', self._on_wheel_states, qos_profile_sensor_data
        )
        self.create_timer(1.0 / lock_rate_hz, self._publish_lock)
        self.create_timer(1.0 / diagnostics_rate_hz, self._publish_diagnostics)
        self.get_logger().info(
            f'watching wheel_states: stale after {stale_timeout_s:.2f} s, '
            f'unlock after {recover_hold_s:.2f} s of messages'
        )

    @property
    def status(self) -> LinkStatus:
        return self._status

    def _now_s(self) -> float:
        return self.get_clock().now().nanoseconds / 1e9

    def _on_wheel_states(self, _msg: JointState) -> None:
        self._watch.message(self._now_s())

    def _publish_lock(self) -> None:
        status = self._watch.check(self._now_s())
        if status.locked != self._status.locked:
            if status.locked:
                self.lock_events += 1
                self.get_logger().warning(f'link lock on: {status.reason}')
            else:
                self.get_logger().info('link lock off: /wheel_states arriving')
        self._status = status
        self._lock_pub.publish(Bool(data=status.locked))

    def _publish_diagnostics(self) -> None:
        status = self._status
        age = 'none' if status.age_s is None else f'{status.age_s:.3f}'
        array = DiagnosticArray()
        array.header.stamp = self.get_clock().now().to_msg()
        array.status = [
            DiagnosticStatus(
                level=LEVELS.get(status.state, DiagnosticStatus.ERROR),
                name=DIAGNOSTIC_NAME,
                message=status.reason,
                hardware_id='esp32',
                values=[
                    KeyValue(key='state', value=status.state),
                    KeyValue(key='locked', value=str(status.locked).lower()),
                    KeyValue(key='wheel_states_age_s', value=age),
                    KeyValue(key='lock_events', value=str(self.lock_events)),
                ],
            )
        ]
        self._diag_pub.publish(array)


def main(args=None):
    rclpy.init(args=args)
    node = LinkMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
