# System Architecture

## Overview

`ROS2_ESP32_Bridge` implements a plug-and-play architecture connecting `ESP32` devices over **WiFi/UDP** and **USB Serial** into ROS 2 Jazzy without hardcoded node/topic boilerplate.

## End-to-End Pipeline

```text
  ESP32 Hardware / Virtual Endpoints (UDP 18889 + Serial WHOAMI)
        │
        ▼  [1. Hardware Discovery]
  hardware_discovery_node
    • Serial scanner (/dev/ttyUSB*, /dev/ttyACM*, USB VID:PID sysfs)
    • UDP beacon listener + virtual ESP32 fleet (sim_mode:=true)
    • Publishes: /bridge/discovered_devices, /bridge/device_events
        │
        ▼  [2. Device ID, Driver Selection & 3. Pin Configuration]
  driver_manager_node + config/device_profiles.yaml
    • Scores board signature + peripherals -> selects driver set
    • Validates GPIO map (SPI flash 6..11, strapping 0/12/15, input-only)
    • Pushes CFG_PINS -> awaits CFG_ACK from ESP32
    • Publishes: /bridge/active_drivers
        │
        ▼  [4. Dynamic ROS 2 Interface Generation & 5. Bidirectional I/O]
  dynamic_interface_node
    • Runtime creation/teardown of per-device pubs & subs:
      /<device_id>/{imu/data, odom, adc/values, gpio/state, cmd_vel, pwm/command, gpio/command}
    • Routes DATA_* frames (device -> ROS 2) & CMD_* packets (ROS 2 -> device)
    • Publishes: /bridge/generated_interfaces
        │
        ▼  [Diagnostics]
  bridge_diagnostics (imu_monitor, gpio_commander, bridge_health)
    • /diagnostics (DiagnosticArray), /diagnostics/imu_stats, /diagnostics/gpio_loopback, /bridge/status
```

## Module Responsibilities

### Host ROS 2 (`ros2_ws/src/`)
| Component | Responsibility |
|---|---|
| `device_registry.py` | Profile matching (`identify_and_select_profile`) & GPIO safety check (`validate_and_resolve_pins`) |
| `hardware_discovery_node.py` | Serial/UDP hardware scanner, hot-plug timeout tracking, `/bridge/rediscover` service |
| `driver_manager_node.py` | Driver selection, pin push/ACK handshake, runtime `/bridge/pin_config_cmd` handler |
| `dynamic_interface_node.py` | Runtime ROS 2 topic/sub/pub generation and bidirectional packet router |
| `bridge_diagnostics` | Stream frequency verification, GPIO loopback test, and aggregated `DiagnosticArray` reporting |

### ESP-IDF Firmware (`firmware/main/`)
| Module | Responsibility |
|---|---|
| `wifi_manager.*` | WiFi STA connection lifecycle & FreeRTOS event bits |
| `device_descriptor.*` | Broadcasts `HELLO` identity JSON, replies to `WHOAMI`, applies dynamic `CFG_PINS` GPIO configs |
| `micro_ros_node.*` | micro-ROS agent session management and `rclc` executor spin task |
| `imu_publisher.*` / `gpio_subscriber.*` | Periodic IMU publisher and GPIO command executor |
| `reconnect_manager.*` | Connection health monitor & exponential-backoff recovery |
