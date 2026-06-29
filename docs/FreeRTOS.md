# FreeRTOS Task Structure

## Task Assignments

| Task                    | Core | Priority | Stack    | Purpose                         |
|-------------------------|------|----------|----------|---------------------------------|
| wifi_manager_task       | 0    | 5        | 4096     | WiFi event handling             |
| micro_ros_spin_task     | 1    | 6        | 8192     | micro-ROS executor spin         |
| imu_publisher_task      | 1    | 4        | 4096     | IMU message publish at 50Hz     |
| gpio_subscriber_task    | 1    | 4        | 2048     | GPIO command handling           |
| reconnect_manager_task  | 0    | 3        | 4096     | Connection state machine        |

## Core Assignment Rationale

Core 0 handles WiFi and reconnection. The ESP32 WiFi stack is internally
pinned to Core 0. Keeping WiFi management and the reconnection state machine
on the same core avoids cross-core synchronization overhead.

Core 1 handles all micro-ROS activity. The executor, publisher, and subscriber
tasks share Core 1, which ensures that micro-ROS operations are not preempted
by WiFi events on Core 0.

## Synchronization

WiFi state is communicated to the reconnection manager via FreeRTOS event
groups. The micro-ROS tasks gate on a semaphore that the reconnection manager
releases when a valid session is established.

This means imu_publisher_task and gpio_subscriber_task never attempt to
publish or subscribe without a valid micro-ROS session. They block on the
semaphore rather than polling or checking a global flag.

## Stack Sizing

Stack sizes are conservative for V1. The micro_ros_spin_task receives the
largest allocation because the micro-ROS executor and DDS serialization
use stack space that is difficult to predict precisely. If stack overflow
is detected during development, increase this value first.