# Troubleshooting

## Topics do not appear in ros2 topic list

1. Verify the micro-ROS agent container is running: `docker compose ps`
2. Verify the ESP32 serial monitor shows "micro-ROS session established"
3. Verify AGENT_IP in config.hpp matches your host machine's IP on the
   same network as the ESP32: `ip addr show`
4. Check that port 8888 UDP is not blocked by a firewall:
   `sudo ufw status`

## ESP32 connects to WiFi but micro-ROS session fails

1. Ping the host from another device on the same network to confirm
   the host is reachable.
2. Confirm the agent container is listening on 0.0.0.0, not 127.0.0.1.
   Check docker/docker-compose.yml port binding.
3. Restart the agent container: `docker compose restart`

## Build fails with micro-ROS component errors

1. Confirm ESP-IDF version: `idf.py --version` should show 5.2.x
2. Delete the build directory and rebuild: `rm -rf build && idf.py build`
3. Confirm the micro-ROS component is present in firmware/components/

## Serial port not found

1. Run `ls /dev/ttyUSB*` before and after plugging in the ESP32.
2. Add yourself to the dialout group: `sudo usermod -a -G dialout $USER`
   Then log out and back in.

## Stack overflow in micro_ros_spin_task

Increase the stack size in micro_ros_node.cpp from 8192 to 12288
and rebuild.