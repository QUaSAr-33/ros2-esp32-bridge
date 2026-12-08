import glob
import json
import math
import os
import socket
import threading
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger


class VirtualEsp32Device:
    """In-process virtual ESP32 firmware simulator communicating over real localhost UDP sockets."""

    def __init__(self, spec: dict, discovery_port: int):
        self.spec = dict(spec)
        self.discovery_port = discovery_port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('127.0.0.1', 0))
        self.sock.settimeout(0.05)
        self.port = self.sock.getsockname()[1]

        self.host_rx_addr = None
        self.pins = {}
        self.peripheral_cfg = {}
        self.gpio_state = False
        self.v_lin = 0.0
        self.w_ang = 0.0
        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0
        self.pwm_duties = [0.0, 0.0]
        self.t0 = time.monotonic()
        self.running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _send_hello(self):
        beacon = {
            'type': 'HELLO',
            'transport': 'udp',
            'endpoint': f'127.0.0.1:{self.port}',
            'usb_vid_pid': self.spec.get('usb_vid_pid', '10c4:ea60'),
            'device_id': self.spec['device_id'],
            'board': self.spec['board'],
            'mac': self.spec['mac'],
            'firmware_version': self.spec.get('firmware', '1.2.0'),
            'peripherals': self.spec.get('peripherals', []),
        }
        try:
            self.sock.sendto(json.dumps(beacon).encode(), ('127.0.0.1', self.discovery_port))
        except OSError:
            pass

    def _run(self):
        last_hello = 0.0
        last_imu = 0.0
        last_slow = 0.0
        last_step = time.monotonic()

        while self.running:
            now = time.monotonic()
            if (now - last_hello) >= 1.0:
                self._send_hello()
                last_hello = now

            try:
                raw, sender = self.sock.recvfrom(4096)
                self._handle_packet(raw.decode(errors='ignore').strip(), sender)
            except socket.timeout:
                pass
            except OSError:
                break

            dt = max(1e-3, now - last_step)
            last_step = now
            periphs = set(self.spec.get('peripherals', []))

            if self.host_rx_addr is not None:
                if 'imu_i2c' in periphs and (now - last_imu) >= 0.02:
                    t = now - self.t0
                    self._send_to_host({
                        'type': 'DATA_IMU',
                        'device_id': self.spec['device_id'],
                        'frame_id': self.peripheral_cfg.get('frame_id', 'imu_link'),
                        'gx': round(0.02 * math.sin(2.0 * t), 5),
                        'gy': round(0.015 * math.cos(1.5 * t), 5),
                        'gz': round(0.01 * math.sin(0.8 * t), 5),
                        'ax': round(0.15 * math.sin(1.2 * t), 5),
                        'ay': round(0.10 * math.cos(1.2 * t), 5),
                        'az': round(9.81 + 0.05 * math.sin(3.0 * t), 5),
                    })
                    last_imu = now

                if (now - last_slow) >= 0.1:
                    if 'pwm_motors' in periphs or 'encoders' in periphs:
                        self.yaw += self.w_ang * 0.1
                        self.x += self.v_lin * math.cos(self.yaw) * 0.1
                        self.y += self.v_lin * math.sin(self.yaw) * 0.1
                        self._send_to_host({
                            'type': 'DATA_ODOM',
                            'device_id': self.spec['device_id'],
                            'x': round(self.x, 4),
                            'y': round(self.y, 4),
                            'yaw': round(self.yaw, 4),
                            'vx': round(self.v_lin, 4),
                            'wz': round(self.w_ang, 4),
                        })
                    if 'adc' in periphs:
                        t = now - self.t0
                        self._send_to_host({
                            'type': 'DATA_ADC',
                            'device_id': self.spec['device_id'],
                            'values': [round(11.8 + 0.15 * math.sin(t), 3), round(2.4 + 0.08 * math.cos(t), 3)],
                        })
                    if 'gpio' in periphs:
                        self._send_to_host({
                            'type': 'DATA_GPIO',
                            'device_id': self.spec['device_id'],
                            'state': self.gpio_state,
                        })
                    last_slow = now

    def _send_to_host(self, payload: dict):
        if self.host_rx_addr is None:
            return
        try:
            self.sock.sendto(json.dumps(payload).encode(), self.host_rx_addr)
        except OSError:
            pass

    def _handle_packet(self, text: str, sender):
        if text == 'DISCOVER':
            self._send_hello()
            return
        if not text:
            return
        try:
            pkt = json.loads(text)
        except json.JSONDecodeError:
            return

        ptype = pkt.get('type', '')
        if ptype == 'CFG_PINS':
            self.pins = pkt.get('pins', {})
            self.peripheral_cfg = pkt.get('peripheral_config', {})
            ack = {
                'type': 'CFG_ACK',
                'device_id': self.spec['device_id'],
                'pins_applied': len(self.pins),
                'ok': True,
            }
            self.sock.sendto(json.dumps(ack).encode(), sender)
        elif ptype == 'SUBSCRIBE_TX':
            self.host_rx_addr = ('127.0.0.1', int(pkt['rx_port']))
        elif ptype == 'CMD_GPIO':
            self.gpio_state = bool(pkt.get('value', False))
            self._send_to_host({
                'type': 'DATA_GPIO',
                'device_id': self.spec['device_id'],
                'state': self.gpio_state,
            })
        elif ptype == 'CMD_VEL':
            self.v_lin = float(pkt.get('linear_x', 0.0))
            self.w_ang = float(pkt.get('angular_z', 0.0))
        elif ptype == 'CMD_PWM':
            self.pwm_duties = list(pkt.get('values', [0.0, 0.0]))

    def stop(self):
        self.running = False
        try:
            self.sock.close()
        except OSError:
            pass


class HardwareDiscoveryNode(Node):
    """Discovers ESP32 boards over USB/Serial and WiFi/UDP beacons (plus virtual sim devices)."""

    def __init__(self):
        super().__init__('hardware_discovery')
        self.declare_parameter('sim_mode', True)
        self.declare_parameter('discovery_udp_port', 18889)
        self.declare_parameter('scan_interval_s', 1.5)
        self.declare_parameter('device_timeout_s', 6.0)
        self.declare_parameter(
            'virtual_devices_json',
            '[{"device_id":"esp32_imu_01","board":"ESP32-WROOM-32","mac":"24:6F:28:A1:01:01","firmware":"1.2.0","peripherals":["imu_i2c","gpio"]},{"device_id":"esp32_rover_02","board":"ESP32-S3-DevKit","mac":"34:85:18:B2:02:02","firmware":"1.2.0","peripherals":["pwm_motors","encoders","adc","gpio"]}]',
        )

        self.sim_mode = bool(self.get_parameter('sim_mode').value)
        self.udp_port = int(self.get_parameter('discovery_udp_port').value)
        self.scan_interval = float(self.get_parameter('scan_interval_s').value)
        self.timeout_s = float(self.get_parameter('device_timeout_s').value)

        self.devices = {}
        self.virtual_devs = []

        self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.udp_sock.bind(('0.0.0.0', self.udp_port))
        self.udp_sock.setblocking(False)
        self.actual_udp_port = self.udp_sock.getsockname()[1]

        self.pub_devices = self.create_publisher(String, '/bridge/discovered_devices', 10)
        self.pub_events = self.create_publisher(String, '/bridge/device_events', 10)
        self.srv_rediscover = self.create_service(Trigger, '/bridge/rediscover', self.rediscover_cb)

        if self.sim_mode:
            try:
                specs = json.loads(str(self.get_parameter('virtual_devices_json').value))
            except json.JSONDecodeError:
                specs = []
            for spec in specs:
                self.virtual_devs.append(VirtualEsp32Device(spec, self.actual_udp_port))

        self.create_timer(0.05, self._poll_udp)
        self.create_timer(self.scan_interval, self._scan_serial_and_publish)
        self.get_logger().info(
            f'Hardware Discovery active (udp_port={self.actual_udp_port}, sim_mode={self.sim_mode}, virtual={len(self.virtual_devs)}).'
        )

    def _poll_udp(self):
        while True:
            try:
                raw, sender = self.udp_sock.recvfrom(4096)
            except BlockingIOError:
                break
            except OSError:
                break
            try:
                pkt = json.loads(raw.decode(errors='ignore'))
            except json.JSONDecodeError:
                continue
            if pkt.get('type') != 'HELLO':
                continue
            dev_id = str(pkt.get('device_id', f'esp32_{sender[0]}'))
            endpoint = pkt.get('endpoint') or f'{sender[0]}:{pkt.get("cmd_port", sender[1])}'
            self._register_device({
                'device_id': dev_id,
                'transport': pkt.get('transport', 'udp'),
                'endpoint': endpoint,
                'usb_vid_pid': pkt.get('usb_vid_pid', ''),
                'board': pkt.get('board', 'ESP32'),
                'mac': pkt.get('mac', ''),
                'firmware_version': pkt.get('firmware_version', '1.0.0'),
                'peripherals': pkt.get('peripherals', ['gpio']),
                'last_seen': time.time(),
            })

    def _read_sysfs_vid_pid(self, tty_dev: str) -> str:
        base = os.path.basename(tty_dev)
        sys_dev = os.path.realpath(f'/sys/class/tty/{base}/device/../..')
        vid_p = os.path.join(sys_dev, 'idVendor')
        pid_p = os.path.join(sys_dev, 'idProduct')
        if os.path.exists(vid_p) and os.path.exists(pid_p):
            vid = open(vid_p).read().strip().lower()
            pid = open(pid_p).read().strip().lower()
            return f'{vid}:{pid}'
        return ''

    def _probe_serial_port(self, port_path: str):
        try:
            import serial
            with serial.Serial(port_path, 115200, timeout=0.35) as ser:
                ser.reset_input_buffer()
                ser.write(b'WHOAMI\n')
                line = ser.readline().decode(errors='ignore').strip()
                if line.startswith('{'):
                    info = json.loads(line)
                    info['transport'] = 'serial'
                    info['endpoint'] = port_path
                    info.setdefault('usb_vid_pid', self._read_sysfs_vid_pid(port_path))
                    info['last_seen'] = time.time()
                    self._register_device(info)
        except Exception:
            pass

    def _register_device(self, record: dict):
        dev_id = record['device_id']
        is_new = dev_id not in self.devices
        self.devices[dev_id] = record
        if is_new:
            self.pub_events.publish(String(data=json.dumps({
                'event': 'CONNECTED',
                'device_id': dev_id,
                'board': record.get('board'),
                'transport': record.get('transport'),
                'endpoint': record.get('endpoint'),
            })))
            self.get_logger().info(
                f"Discovered {dev_id} ({record.get('board')}) via {record.get('transport')} @ {record.get('endpoint')}"
            )

    def _scan_serial_and_publish(self):
        for pat in ('/dev/ttyUSB*', '/dev/ttyACM*'):
            for port_path in sorted(glob.glob(pat)):
                self._probe_serial_port(port_path)

        now = time.time()
        expired = [k for k, v in self.devices.items() if (now - v['last_seen']) > self.timeout_s]
        for k in expired:
            del self.devices[k]
            self.pub_events.publish(String(data=json.dumps({'event': 'DISCONNECTED', 'device_id': k})))

        self.pub_devices.publish(String(data=json.dumps({
            'timestamp': now,
            'count': len(self.devices),
            'devices': list(self.devices.values()),
        })))

    def rediscover_cb(self, req, resp):
        for dev in self.virtual_devs:
            dev._send_hello()
        self._scan_serial_and_publish()
        resp.success = True
        resp.message = f'Scanned hardware; {len(self.devices)} device(s) active.'
        return resp

    def destroy_node(self):
        for dev in self.virtual_devs:
            dev.stop()
        try:
            self.udp_sock.close()
        except OSError:
            pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = HardwareDiscoveryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
