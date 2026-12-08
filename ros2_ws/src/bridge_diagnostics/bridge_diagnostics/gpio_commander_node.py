import json
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String


class GpioCommanderNode(Node):
    """Drives /gpio/command toggles and verifies echo on /gpio/state."""

    def __init__(self):
        super().__init__('gpio_commander')
        self.declare_parameter('auto_test', True)
        self.declare_parameter('toggle_period_s', 1.0)

        auto_test = bool(self.get_parameter('auto_test').value)
        period = max(0.1, float(self.get_parameter('toggle_period_s').value))

        self.cmd_state = False
        self.ack_state = None
        self.cmd_count = 0
        self.ack_count = 0

        self.pub_cmd = self.create_publisher(Bool, '/gpio/command', 10)
        self.pub_diag = self.create_publisher(String, '/diagnostics/gpio_loopback', 10)
        self.sub_state = self.create_subscription(Bool, '/gpio/state', self.state_callback, 10)

        if auto_test:
            self.timer = self.create_timer(period, self.toggle_tick)
        self.get_logger().info(f'GPIO Commander started (auto_test={auto_test}).')

    def state_callback(self, msg: Bool):
        self.ack_state = bool(msg.data)
        self.ack_count += 1
        self._publish_diag()

    def toggle_tick(self):
        self.cmd_state = not self.cmd_state
        self.cmd_count += 1
        self.pub_cmd.publish(Bool(data=self.cmd_state))
        self._publish_diag()

    def _publish_diag(self):
        self.pub_diag.publish(String(data=json.dumps({
            'timestamp': time.time(),
            'commanded': self.cmd_state,
            'observed': self.ack_state,
            'commands_sent': self.cmd_count,
            'acks_received': self.ack_count,
            'synced': (self.ack_state == self.cmd_state),
        })))


def main(args=None):
    rclpy.init(args=args)
    node = GpioCommanderNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
