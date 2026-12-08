# ROS2 ESP32 Bridge

Plug-and-play ROS 2 Jazzy bridge and ESP-IDF firmware framework for discovering ESP32 microcontrollers, identifying hardware peripherals, selecting drivers automatically, validating & applying GPIO pinouts, dynamically generating ROS 2 topics, and exchanging bidirectional telemetry and actuator commands over WiFi/UDP or USB Serial.

---

## Core Capabilities

1. **Hardware Discovery (`hardware_discovery`)**
   - Scans `/dev/ttyUSB*`, `/dev/ttyACM*`, and Linux `sysfs` USB `VID:PID` descriptors using `WHOAMI\n` serial probing alongside a non-blocking UDP beacon listener (`18889`) receiving `HELLO` packets.
   - Emits `/bridge/discovered_devices`, `/bridge/device_events` (`CONNECTED`/`DISCONNECTED`), and exposes `/bridge/rediscover` (`std_srvs/Trigger`).
   - When `sim_mode:=true`, spawns virtual ESP32 endpoints (`esp32_imu_01`, `esp32_rover_02`) over real localhost UDP sockets executing the identical handshake and data protocol.
2. **Device Identification & Automatic Driver Selection (`driver_manager`, `device_profiles.yaml`)**
   - Matches reported board keywords, USB VID:PID signatures, and peripherals against `config/device_profiles.yaml` (`esp32_imu_pod`, `esp32_mobile_base`, `esp32_generic_io`) to select `ImuSensorDriver`, `DiffDriveDriver`, `PwmServoDriver`, `AdcBankDriver`, and `GpioBankDriver`.
3. **Pin & Peripheral Configuration (`device_registry.py`, `driver_manager`)**
   - Validates GPIO assignments against ESP32 SPI flash (`6..11`), boot-strapping (`0, 12, 15`), input-only output misuse (`34..36, 39`), and pin collisions.
   - Sends `CFG_PINS` payloads down to each board and awaits `CFG_ACK`; supports live pin updates via `/bridge/pin_config_cmd` and publishes `/bridge/active_drivers`.
4. **Dynamic ROS 2 Topic Generation & Bidirectional I/O (`dynamic_interface`)**
   - Dynamically creates and cleans up per-device namespaced topics at runtime (`/<device_id>/imu/data`, `/<device_id>/odom`, `/<device_id>/adc/values`, `/<device_id>/gpio/{command,state}`, `/<device_id>/cmd_vel`, `/<device_id>/pwm/command`, plus legacy aliases) and lists them on `/bridge/generated_interfaces`.
   - Routes real-time sensor streams (`DATA_IMU`, `DATA_ODOM`, `DATA_ADC`, `DATA_GPIO`) to ROS 2 and actuator commands (`CMD_GPIO`, `CMD_VEL`, `CMD_PWM`) back to ESP32 endpoints.
5. **Bridge Diagnostics (`bridge_diagnostics`)**
   - Monitors IMU stream frequency (`/diagnostics/imu_stats`), GPIO command/echo round-trip (`/diagnostics/gpio_loopback`), and overall bridge health (`/diagnostics`, `/bridge/status`).

---

## Repository Structure

```text
ROS2_ESP32_Bridge/
├── firmware/                    # ESP32 ESP-IDF v5.2.x firmware
│   └── main/
│       ├── app_main.cpp         # FreeRTOS task orchestrator
│       ├── config.hpp           # WiFi, agent IP/port, device ID, GPIO defaults
│       ├── device_descriptor.*  # UDP HELLO beacons, WHOAMI & runtime CFG_PINS handler
│       ├── wifi_manager.*       # WiFi STA lifecycle & events
│       ├── micro_ros_node.*     # micro-ROS session & executor
│       ├── imu_publisher.*      # IMU topic publisher task
│       ├── gpio_subscriber.*    # GPIO output command task
│       └── reconnect_manager.*  # Exponential-backoff reconnect supervisor
├── ros2_ws/
│   └── src/
│       ├── bridge_bringup/      # hardware_discovery, driver_manager, dynamic_interface & configs
│       └── bridge_diagnostics/  # imu_monitor, gpio_commander, bridge_health
├── docker/                      # micro-ROS agent Docker Compose setup
├── docs/                        # Architecture, Transport, FreeRTOS, Networking & Setup docs
└── applications/                # Application usage notes (imu_demo, gpio_demo, combined_demo)
```

---

## Build & Run

```bash
cd ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash

# Simulation mode (spawns virtual ESP32 UDP devices & tests all 6 bridge stages)
ros2 launch bridge_bringup bridge.launch.py sim_mode:=true

# Real hardware discovery mode (scans /dev/ttyUSB*, /dev/ttyACM*, and UDP port 18889)
ros2 launch bridge_bringup bridge.launch.py sim_mode:=false

# Dynamic runtime pin override example
ros2 topic pub --once /bridge/pin_config_cmd std_msgs/msg/String \
  '{data: "{\"device_id\":\"esp32_imu_01\",\"pins\":{\"led_gpio\":4}}"}'
```

For flashing real `ESP32-WROOM-32` hardware via ESP-IDF and launching the optional micro-ROS Docker agent, see [docs/Setup.md](docs/Setup.md).

## License

Apache 2.0. See [LICENSE](LICENSE).
