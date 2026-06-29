# ROS2 ESP32 Bridge

A production-quality development kit for connecting ESP32 microcontrollers
to ROS2 using micro-ROS over WiFi (UDP transport).

---

## What This Is

This repository provides everything needed to integrate an ESP32 into a ROS2
system correctly: firmware, ROS2 workspace, Docker agent setup, and complete
documentation including architecture decision records.

It is designed so that any engineer with an ESP32-WROOM-32 and a Linux machine
can go from zero to a working ROS2 topic in under 30 minutes.

---

## What Problem This Solves

micro-ROS documentation is fragmented, version-sensitive, and rarely covers
the full path from ESP-IDF setup to verified topic publishing. Most existing
examples omit the agent setup, break on current toolchains, or demonstrate
only trivial functionality.

This project provides a complete, tested reference implementation with
architectural decisions explicitly documented.

---

## Tested On

| Component        | Version                        |
|------------------|-------------------------------|
| Hardware         | ESP32-WROOM-32 Dev Module      |
| ESP-IDF          | v5.2.x                         |
| micro-ROS        | Jazzy (main branch)            |
| ROS2             | Jazzy Jalisco                  |
| Host OS          | Ubuntu 24.04 / Pop!_OS 22.04   |
| Docker           | 25.x                           |

---

## Quick Start

Full setup instructions: [docs/Setup.md](docs/Setup.md)

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/ros2-esp32-bridge
cd ros2-esp32-bridge

# 2. Start the micro-ROS agent (host side)
cd docker && docker compose up -d

# 3. Flash the firmware (see docs/Setup.md for ESP-IDF setup)
cd firmware && idf.py build flash monitor
```

---

## Architecture

System overview: [docs/Architecture.md](docs/Architecture.md)

Key design decisions:
- [Transport layer: UDP over WiFi](docs/Transport.md)
- [FreeRTOS task structure](docs/FreeRTOS.md)
- [Reconnection strategy](docs/Reconnection.md)
- [Memory management](docs/Memory.md)

---

## Repository Structure

ros2-esp32-bridge/

├── firmware/               # ESP32 firmware (ESP-IDF)

│   └── main/

│       ├── config.hpp           # Central configuration

│       ├── wifi_manager         # WiFi connection and events

│       ├── micro_ros_node       # micro-ROS agent session

│       ├── imu_publisher        # IMU topic publisher

│       ├── gpio_subscriber      # GPIO command subscriber

│       └── reconnect_manager    # Reconnection logic

├── ros2_ws/                # ROS2 workspace

│   └── src/

│       ├── bridge_bringup       # Launch files and config

│       └── bridge_diagnostics   # Verification nodes

├── docker/                 # micro-ROS agent container

├── docs/                   # Architecture and setup documentation

└── applications/           # Complete application examples

├── imu_demo/

├── gpio_demo/

└── combined_demo/


---

## Roadmap

| Version | Features                                          | Status      |
|---------|---------------------------------------------------|-------------|
| V1      | WiFi, micro-ROS UDP, simulated IMU, GPIO, Docker  | In progress |
| V1.1    | MPU6050 hardware IMU support                      | Planned     |
| V1.2    | Parameters, diagnostics, watchdog                 | Planned     |
| V2      | OTA updates, web configuration                    | Planned     |
| V3      | Motor control, encoders, differential drive       | Planned     |
| V4      | Camera, computer vision, autonomous robot base    | Planned     |

Full roadmap: [docs/Roadmap.md](docs/Roadmap.md)

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## License

Apache 2.0. See [LICENSE](LICENSE).