# Setup Guide

## Prerequisites

- ESP32-WROOM-32 Dev Module
- USB cable (data capable, not charge-only)
- Linux host (Ubuntu 24.04 or Pop!_OS 22.04 recommended)
- Docker and Docker Compose installed
- ROS2 Jazzy installed

## 1. ESP-IDF Setup

Install ESP-IDF v5.2:

```bash
mkdir -p ~/esp
cd ~/esp
git clone --recursive https://github.com/espressif/esp-idf.git
cd esp-idf
git checkout v5.2.3
./install.sh esp32
. ./export.sh
```

Add the export line to your shell profile so it persists:

```bash
echo '. ~/esp/esp-idf/export.sh' >> ~/.bashrc
```

## 2. Configure WiFi Credentials

Edit firmware/main/config.hpp:

```cpp
#define WIFI_SSID     "your_network_name"
#define WIFI_PASSWORD "your_password"
#define AGENT_IP      "192.168.x.x"   // IP of your host machine
#define AGENT_PORT    8888
```

## 3. Start the micro-ROS Agent

```bash
cd docker
docker compose up -d
```

Verify the agent is running:

```bash
docker compose logs -f
```

You should see: "micro-ROS Agent ready"

## 4. Build and Flash

```bash
cd firmware
idf.py set-target esp32
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```

Replace /dev/ttyUSB0 with your actual port. Run `ls /dev/ttyUSB*` to find it.

## 5. Verify

On the host, in a new terminal:

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic list
```

You should see /imu/data and /gpio/command in the list.

```bash
ros2 topic echo /imu/data
```

IMU messages should appear at approximately 50Hz.

## Troubleshooting

See [Troubleshooting.md](Troubleshooting.md).