import json
import math
import time
from collections import deque
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from std_msgs.msg import String


class ImuMonitorNode(Node):
    """Monitors /imu/data publish rate and acceleration/gyro health."""

    def __init__(self):
        super().__init__('imu_monitor')
        self.declare_parameter('expected_hz', 50.0)
        self.declare_parameter('window_sec', 2.0)

        self.expected_hz = float(self.get_parameter('expected_hz').value)
        self.window_sec = float(self.get_parameter('window_sec').value)
        self.stamps = deque()
        self.last_accel_norm = 0.0
        self.last_gyro_norm = 0.0

        self.sub = self.create_subscription(Imu, '/imu/data', self.imu_callback, 20)
        self.pub = self.create_publisher(String, '/diagnostics/imu_stats', 10)
        self.timer = self.create_timer(0.5, self.publish_stats)
        self.get_logger().info('IMU Monitor Node started.')

    def imu_callback(self, msg: Imu):
        now = time.monotonic()
        self.stamps.append(now)
        while self.stamps and (now - self.stamps[0]) > self.window_sec:
            self.stamps.popleft()
        ax, ay, az = msg.linear_acceleration.x, msg.linear_acceleration.y, msg.linear_acceleration.z
        gx, gy, gz = msg.angular_velocity.x, msg.angular_velocity.y, msg.angular_velocity.z
        self.last_accel_norm = math.sqrt(ax * ax + ay * ay + az * az)
        self.last_gyro_norm = math.sqrt(gx * gx + gy * gy + gz * gz)

    def publish_stats(self):
        now = time.monotonic()
        while self.stamps and (now - self.stamps[0]) > self.window_sec:
            self.stamps.popleft()
        rate_hz = len(self.stamps) / max(0.1, self.window_sec)
        healthy = rate_hz >= (0.6 * self.expected_hz)
        self.pub.publish(String(data=json.dumps({
            'timestamp': time.time(),
            'rate_hz': round(rate_hz, 2),
            'expected_hz': self.expected_hz,
            'accel_norm_mps2': round(self.last_accel_norm, 3),
            'gyro_norm_rads': round(self.last_gyro_norm, 4),
            'healthy': healthy,
        })))


def main(args=None):
    rclpy.init(args=args)
    node = ImuMonitorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
