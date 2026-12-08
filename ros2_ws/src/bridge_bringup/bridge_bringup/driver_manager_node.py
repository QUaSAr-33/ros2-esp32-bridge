import json
import os
import socket
import time
from ament_index_python.packages import get_package_share_directory
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from bridge_bringup.device_registry import (
    identify_and_select_profile,
    load_profiles,
    validate_and_resolve_pins,
)


class DriverManagerNode(Node):
    """Identifies discovered ESP32 hardware, selects drivers, validates/pushes GPIO configs."""

    def __init__(self):
        super().__init__('driver_manager')
        self.declare_parameter('override_pins_json', '{}')
        try:
            self.global_overrides = json.loads(str(self.get_parameter('override_pins_json').value))
        except json.JSONDecodeError:
            self.global_overrides = {}

        profiles_path = os.path.join(
            get_package_share_directory('bridge_bringup'),
            'config',
            'device_profiles.yaml',
        )
        self.profiles = load_profiles(profiles_path)
        self.configured = {}
        self.device_pin_overrides = {}

        self.sub_disc = self.create_subscription(String, '/bridge/discovered_devices', self.disc_cb, 10)
        self.sub_pin_cmd = self.create_subscription(String, '/bridge/pin_config_cmd', self.pin_cmd_cb, 10)
        self.pub_active = self.create_publisher(String, '/bridge/active_drivers', 10)
        self.create_timer(1.0, self._publish_active)
        self.get_logger().info(f'Driver Manager started with {len(self.profiles)} hardware profile(s).')

    def pin_cmd_cb(self, msg: String):
        """Accepts runtime pin/peripheral override JSON: {"device_id": "...", "pins": {"led_gpio": 4}}."""
        try:
            cmd = json.loads(msg.data)
            dev_id = str(cmd['device_id'])
            pins = cmd.get('pins', {})
            self.device_pin_overrides[dev_id] = {k: int(v) for k, v in pins.items()}
            if dev_id in self.configured:
                dev = self.configured[dev_id]['device_raw']
                self._configure_device(dev, force=True)
                self._publish_active()
        except Exception as exc:
            self.get_logger().warn(f'Invalid /bridge/pin_config_cmd payload: {exc}')

    def disc_cb(self, msg: String):
        try:
            payload = json.loads(msg.data)
        except json.JSONDecodeError:
            return

        changed = False
        seen_ids = set()
        for dev in payload.get('devices', []):
            dev_id = str(dev.get('device_id', ''))
            if not dev_id:
                continue
            seen_ids.add(dev_id)
            prev = self.configured.get(dev_id)
            if prev is None or prev['device_raw'].get('endpoint') != dev.get('endpoint'):
                self._configure_device(dev, force=True)
                changed = True

        for old_id in list(self.configured.keys()):
            if old_id not in seen_ids:
                del self.configured[old_id]
                changed = True

        if changed:
            self._publish_active()

    def _configure_device(self, dev: dict, force: bool = False):
        dev_id = dev['device_id']
        profile_name, prof = identify_and_select_profile(dev, self.profiles)

        merged_overrides = dict(self.global_overrides.get(dev_id, {}))
        merged_overrides.update(self.device_pin_overrides.get(dev_id, {}))

        resolved_pins, warnings = validate_and_resolve_pins(
            prof.get('default_pins', {}),
            merged_overrides,
            dev.get('peripherals', []),
        )
        for w in warnings:
            self.get_logger().warn(f'[{dev_id}] {w}')

        periph_cfg = dict(prof.get('peripheral_config', {}))
        acked = self._push_pin_config(dev, resolved_pins, periph_cfg)

        self.configured[dev_id] = {
            'device_id': dev_id,
            'namespace': f'/{dev_id}',
            'board': dev.get('board', 'ESP32'),
            'transport': dev.get('transport', 'udp'),
            'endpoint': dev.get('endpoint', ''),
            'profile': profile_name,
            'selected_drivers': prof.get('drivers', []),
            'pin_map': resolved_pins,
            'pin_warnings': warnings,
            'peripheral_config': periph_cfg,
            'interfaces': prof.get('interfaces', []),
            'config_acked': acked,
            'device_raw': dev,
        }
        self.get_logger().info(
            f"Configured {dev_id}: profile={profile_name}, drivers={prof.get('drivers', [])}, acked={acked}"
        )

    def _push_pin_config(self, dev: dict, pins: dict, periph_cfg: dict) -> bool:
        pkt = json.dumps({
            'type': 'CFG_PINS',
            'device_id': dev['device_id'],
            'pins': pins,
            'peripheral_config': periph_cfg,
        })
        transport = dev.get('transport', 'udp')
        endpoint = str(dev.get('endpoint', ''))

        if transport == 'udp' and ':' in endpoint:
            host, port_s = endpoint.rsplit(':', 1)
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.3)
            try:
                sock.sendto(pkt.encode(), (host, int(port_s)))
                raw, _ = sock.recvfrom(1024)
                ack = json.loads(raw.decode(errors='ignore'))
                return bool(ack.get('ok', False))
            except Exception:
                return False
            finally:
                sock.close()

        if transport == 'serial' and endpoint:
            try:
                import serial
                with serial.Serial(endpoint, 115200, timeout=0.4) as ser:
                    ser.write((pkt + '\n').encode())
                    resp = ser.readline().decode(errors='ignore').strip()
                    return 'CFG_ACK' in resp
            except Exception:
                return False
        return False

    def _publish_active(self):
        out_list = []
        for entry in self.configured.values():
            clean = dict(entry)
            clean.pop('device_raw', None)
            out_list.append(clean)
        self.pub_active.publish(String(data=json.dumps({
            'timestamp': time.time(),
            'active_count': len(out_list),
            'devices': out_list,
        })))


def main(args=None):
    rclpy.init(args=args)
    node = DriverManagerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
