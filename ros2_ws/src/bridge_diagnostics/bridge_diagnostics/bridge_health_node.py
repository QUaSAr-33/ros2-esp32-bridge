import json
import time
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class BridgeHealthNode(Node):
    """Aggregates discovery, driver, dynamic interface, IMU, and GPIO diagnostics."""

    def __init__(self):
        super().__init__('bridge_health')
        self.imu_stats = {}
        self.gpio_stats = {}
        self.hb_stats = {}
        self.discovered = {}
        self.active_drivers = {}
        self.generated_ifaces = {}

        self.sub_imu = self.create_subscription(String, '/diagnostics/imu_stats', self.imu_cb, 10)
        self.sub_gpio = self.create_subscription(String, '/diagnostics/gpio_loopback', self.gpio_cb, 10)
        self.sub_hb = self.create_subscription(String, '/esp32/heartbeat', self.hb_cb, 10)
        self.sub_disc = self.create_subscription(String, '/bridge/discovered_devices', self.disc_cb, 10)
        self.sub_drv = self.create_subscription(String, '/bridge/active_drivers', self.drv_cb, 10)
        self.sub_ifc = self.create_subscription(String, '/bridge/generated_interfaces', self.ifc_cb, 10)

        self.diag_pub = self.create_publisher(DiagnosticArray, '/diagnostics', 10)
        self.status_pub = self.create_publisher(String, '/bridge/status', 10)

        self.timer = self.create_timer(1.0, self.publish_health)
        self.get_logger().info('Bridge Health Node started.')

    def _safe_json(self, msg: String, attr: str):
        try:
            setattr(self, attr, json.loads(msg.data))
        except json.JSONDecodeError:
            pass

    def imu_cb(self, msg: String):
        self._safe_json(msg, 'imu_stats')

    def gpio_cb(self, msg: String):
        self._safe_json(msg, 'gpio_stats')

    def hb_cb(self, msg: String):
        self._safe_json(msg, 'hb_stats')

    def disc_cb(self, msg: String):
        self._safe_json(msg, 'discovered')

    def drv_cb(self, msg: String):
        self._safe_json(msg, 'active_drivers')

    def ifc_cb(self, msg: String):
        self._safe_json(msg, 'generated_ifaces')

    def publish_health(self):
        arr = DiagnosticArray()
        arr.header.stamp = self.get_clock().now().to_msg()

        st = DiagnosticStatus()
        st.name = 'ESP32 Plug-and-Play ROS 2 Bridge'
        disc_devs = self.discovered.get('devices', [])
        drv_devs = self.active_drivers.get('devices', [])
        iface_map = self.generated_ifaces.get('interfaces', {})
        total_topics = sum(len(v.get('topics', [])) for v in iface_map.values())
        acked_count = sum(1 for d in drv_devs if d.get('config_acked'))
        st.hardware_id = ','.join(d.get('device_id', 'esp32') for d in disc_devs) or self.hb_stats.get('device', 'esp32')

        imu_ok = bool(self.imu_stats.get('healthy', False))
        gpio_ok = bool(self.gpio_stats.get('synced', False))
        if len(drv_devs) > 0 and imu_ok and gpio_ok and acked_count == len(drv_devs):
            st.level = DiagnosticStatus.OK
            st.message = 'Bridge nominal'
        elif disc_devs or imu_ok or self.imu_stats:
            st.level = DiagnosticStatus.WARN
            st.message = 'Bridge warming up or awaiting hardware ACK'
        else:
            st.level = DiagnosticStatus.ERROR
            st.message = 'Waiting for ESP32 discovery'

        st.values = [
            KeyValue(key='discovered_devices', value=str(len(disc_devs))),
            KeyValue(key='active_drivers', value=str(len(drv_devs))),
            KeyValue(key='pins_acked', value=f'{acked_count}/{len(drv_devs)}'),
            KeyValue(key='generated_topics', value=str(total_topics)),
            KeyValue(key='imu_rate_hz', value=str(self.imu_stats.get('rate_hz', 0.0))),
            KeyValue(key='gpio_synced', value=str(gpio_ok)),
        ]
        arr.status.append(st)
        self.diag_pub.publish(arr)

        self.status_pub.publish(String(data=json.dumps({
            'timestamp': time.time(),
            'status': st.message,
            'discovered_devices': len(disc_devs),
            'active_drivers': len(drv_devs),
            'pins_acked': f'{acked_count}/{len(drv_devs)}',
            'generated_topics': total_topics,
            'imu_rate_hz': self.imu_stats.get('rate_hz', 0.0),
            'gpio_synced': gpio_ok,
        })))


def main(args=None):
    rclpy.init(args=args)
    node = BridgeHealthNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
