import json
import math
import socket
import time
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from std_msgs.msg import Bool, Float32MultiArray, String


MSG_TYPE_MAP = {
    'sensor_msgs/msg/Imu': Imu,
    'std_msgs/msg/Bool': Bool,
    'geometry_msgs/msg/Twist': Twist,
    'nav_msgs/msg/Odometry': Odometry,
    'std_msgs/msg/Float32MultiArray': Float32MultiArray,
}


class DynamicInterfaceNode(Node):
    """Generates ROS 2 pubs/subs per configured ESP32 device and routes bidirectional I/O."""

    def __init__(self):
        super().__init__('dynamic_interface')
        self.devices = {}
        self.bindings = {}

        self.rx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.rx_sock.bind(('0.0.0.0', 0))
        self.rx_sock.setblocking(False)
        self.rx_port = self.rx_sock.getsockname()[1]

        self.sub_active = self.create_subscription(String, '/bridge/active_drivers', self.active_cb, 10)
        self.pub_manifest = self.create_publisher(String, '/bridge/generated_interfaces', 10)
        self.legacy_claimed = set()

        self.create_timer(0.01, self._poll_rx)
        self.create_timer(1.0, self._publish_manifest)
        self.get_logger().info(f'Dynamic Interface Generator ready (rx_udp_port={self.rx_port}).')

    def active_cb(self, msg: String):
        try:
            payload = json.loads(msg.data)
        except json.JSONDecodeError:
            return

        changed = False
        incoming = {d['device_id']: d for d in payload.get('devices', []) if 'device_id' in d}
        for dev_id in list(self.devices.keys()):
            if dev_id not in incoming:
                self._teardown_device(dev_id)
                changed = True

        for dev_id, manifest in incoming.items():
            if dev_id not in self.devices:
                self._provision_device(dev_id, manifest)
                changed = True
            elif self.devices[dev_id].get('endpoint') != manifest.get('endpoint'):
                self._teardown_device(dev_id)
                self._provision_device(dev_id, manifest)
                changed = True

        if changed:
            self._publish_manifest()

    def _provision_device(self, dev_id: str, manifest: dict):
        ns = manifest.get('namespace', f'/{dev_id}')
        pubs = {}
        subs = []
        created_topics = []

        for spec in manifest.get('interfaces', []):
            msg_type_str = spec['msg_type']
            msg_cls = MSG_TYPE_MAP.get(msg_type_str)
            if msg_cls is None:
                continue
            topic = f"{ns}/{spec['suffix']}"
            alias = spec.get('legacy_alias')
            use_alias = bool(alias and alias not in self.legacy_claimed)
            if use_alias:
                self.legacy_claimed.add(alias)

            if spec['direction'] == 'device_to_ros':
                p_ns = self.create_publisher(msg_cls, topic, 10)
                p_alias = self.create_publisher(msg_cls, alias, 10) if use_alias else None
                pubs[spec['suffix']] = [p_ns] + ([p_alias] if p_alias else [])
                created_topics.append({'topic': topic, 'alias': alias if use_alias else None, 'type': msg_type_str, 'direction': 'device_to_ros'})
            else:
                cb = self._make_tx_callback(dev_id, spec['suffix'])
                subs.append(self.create_subscription(msg_cls, topic, cb, 10))
                if use_alias:
                    subs.append(self.create_subscription(msg_cls, alias, cb, 10))
                created_topics.append({'topic': topic, 'alias': alias if use_alias else None, 'type': msg_type_str, 'direction': 'ros_to_device'})

        self.devices[dev_id] = manifest
        self.bindings[dev_id] = {'pubs': pubs, 'subs': subs, 'topics': created_topics}
        self._register_tx_stream(manifest)
        self.get_logger().info(f"Generated {len(created_topics)} dynamic topic(s) for {dev_id} under {ns}")

    def _teardown_device(self, dev_id: str):
        bind = self.bindings.pop(dev_id, None)
        self.devices.pop(dev_id, None)
        if not bind:
            return
        for entry in bind['topics']:
            if entry.get('alias') in self.legacy_claimed:
                self.legacy_claimed.discard(entry['alias'])
        for plist in bind['pubs'].values():
            for p in plist:
                self.destroy_publisher(p)
        for s in bind['subs']:
            self.destroy_subscription(s)

    def _register_tx_stream(self, manifest: dict):
        if manifest.get('transport') == 'udp' and ':' in str(manifest.get('endpoint', '')):
            host, port_s = manifest['endpoint'].rsplit(':', 1)
            pkt = json.dumps({'type': 'SUBSCRIBE_TX', 'rx_port': self.rx_port})
            try:
                self.rx_sock.sendto(pkt.encode(), (host, int(port_s)))
            except OSError:
                pass

    def _make_tx_callback(self, dev_id: str, suffix: str):
        def _cb(msg):
            dev = self.devices.get(dev_id)
            if not dev:
                return
            if suffix == 'gpio/command':
                pkt = {'type': 'CMD_GPIO', 'value': bool(msg.data)}
            elif suffix == 'cmd_vel':
                pkt = {'type': 'CMD_VEL', 'linear_x': float(msg.linear.x), 'angular_z': float(msg.angular.z)}
            elif suffix == 'pwm/command':
                pkt = {'type': 'CMD_PWM', 'values': [float(v) for v in msg.data]}
            else:
                return
            self._send_to_device(dev, pkt)
        return _cb

    def _send_to_device(self, dev: dict, pkt: dict):
        raw = json.dumps(pkt)
        endpoint = str(dev.get('endpoint', ''))
        if dev.get('transport') == 'udp' and ':' in endpoint:
            host, port_s = endpoint.rsplit(':', 1)
            try:
                self.rx_sock.sendto(raw.encode(), (host, int(port_s)))
            except OSError:
                pass
        elif dev.get('transport') == 'serial' and endpoint:
            try:
                import serial
                with serial.Serial(endpoint, 115200, timeout=0.05) as ser:
                    ser.write((raw + '\n').encode())
            except Exception:
                pass

    def _poll_rx(self):
        while True:
            try:
                raw, _ = self.rx_sock.recvfrom(4096)
            except BlockingIOError:
                break
            except OSError:
                break
            try:
                pkt = json.loads(raw.decode(errors='ignore'))
            except json.JSONDecodeError:
                continue

            dev_id = pkt.get('device_id')
            bind = self.bindings.get(dev_id)
            if not bind:
                continue
            ptype = pkt.get('type')
            now = self.get_clock().now().to_msg()

            if ptype == 'DATA_IMU' and 'imu/data' in bind['pubs']:
                m = Imu()
                m.header.stamp = now
                m.header.frame_id = str(pkt.get('frame_id', 'imu_link'))
                m.orientation.w = 1.0
                m.angular_velocity.x = float(pkt.get('gx', 0.0))
                m.angular_velocity.y = float(pkt.get('gy', 0.0))
                m.angular_velocity.z = float(pkt.get('gz', 0.0))
                m.linear_acceleration.x = float(pkt.get('ax', 0.0))
                m.linear_acceleration.y = float(pkt.get('ay', 0.0))
                m.linear_acceleration.z = float(pkt.get('az', 9.81))
                for p in bind['pubs']['imu/data']:
                    p.publish(m)
            elif ptype == 'DATA_GPIO' and 'gpio/state' in bind['pubs']:
                b = Bool(data=bool(pkt.get('state', False)))
                for p in bind['pubs']['gpio/state']:
                    p.publish(b)
            elif ptype == 'DATA_ODOM' and 'odom' in bind['pubs']:
                o = Odometry()
                o.header.stamp = now
                o.header.frame_id = 'odom'
                o.child_frame_id = f'{dev_id}/base_link'
                yaw = float(pkt.get('yaw', 0.0))
                o.pose.pose.position.x = float(pkt.get('x', 0.0))
                o.pose.pose.position.y = float(pkt.get('y', 0.0))
                o.pose.pose.orientation.z = float(math.sin(yaw * 0.5))
                o.pose.pose.orientation.w = float(math.cos(yaw * 0.5))
                o.twist.twist.linear.x = float(pkt.get('vx', 0.0))
                o.twist.twist.angular.z = float(pkt.get('wz', 0.0))
                for p in bind['pubs']['odom']:
                    p.publish(o)
            elif ptype == 'DATA_ADC' and 'adc/values' in bind['pubs']:
                a = Float32MultiArray(data=[float(v) for v in pkt.get('values', [])])
                for p in bind['pubs']['adc/values']:
                    p.publish(a)

    def _publish_manifest(self):
        out = {
            dev_id: {
                'profile': self.devices[dev_id].get('profile'),
                'drivers': self.devices[dev_id].get('selected_drivers', []),
                'topics': bind['topics'],
            }
            for dev_id, bind in self.bindings.items()
        }
        self.pub_manifest.publish(String(data=json.dumps({'timestamp': time.time(), 'interfaces': out})))

    def destroy_node(self):
        try:
            self.rx_sock.close()
        except OSError:
            pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = DynamicInterfaceNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
