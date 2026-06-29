# System Architecture

## Overview

The ROS2 ESP32 Bridge connects an ESP32 microcontroller to a ROS2 graph
as a first-class node. The ESP32 publishes sensor data and subscribes to
command topics using the micro-ROS client library, communicating with a
micro-ROS agent running on the host over UDP.

## System Diagram

┌─────────────────────────────────┐     WiFi (UDP)    ┌──────────────────────────────┐

│           ESP32                 │ ◄────────────────► │        Host(Linux)│

│                                 │                    │                              │

│  ┌─────────────┐                │                    │  ┌────────────────────────┐  │

│  │wifi_manager │                │                    │  │  micro-ROS Agent       │  │

│  └──────┬──────┘                │                    │  │  (Docker container)    │  │

│         │                       │                    │  └────────────┬───────────┘  │

│  ┌──────▼──────────┐            │                    │               │              │

│  │micro_ros_node   │            │                    │  ┌────────────▼───────────┐  │

│  └──────┬──────────┘            │                    │  │    ROS2 Graph          │  │

│         │                       │                    │  │                        │  │

│  ┌──────▼────────────────────┐  │                    │  │  /imu/data             │  │

│  │     FreeRTOS Tasks        │  │                    │  │  /gpio/command         │  │

│  │                           │  │                    │  └────────────────────────┘  │

│  │  imu_publisher_task       │  │                    └──────────────────────────────┘

│  │  gpio_subscriber_task     │  │

│  │  reconnect_manager_task   │  │

│  └───────────────────────────┘  │

└─────────────────────────────────┘


## Module Responsibilities

| Module              | Responsibility                                              |
|---------------------|-------------------------------------------------------------|
| wifi_manager        | WiFi connection lifecycle, event handling                   |
| micro_ros_node      | micro-ROS session management, executor                      |
| imu_publisher       | IMU message construction and publication                    |
| gpio_subscriber     | GPIO command subscription and execution                     |
| reconnect_manager   | Reconnection policy, backoff, state machine                 |
| config.hpp          | All compile-time configuration in one location              |

## Design Principles

**Single responsibility per module.** Each .cpp file owns one concern.
This makes the codebase navigable for newcomers and keeps debugging isolated.

**Configuration centralized.** All WiFi credentials, topic names, ports,
and timing parameters live in config.hpp. No magic numbers in application code.

**Interfaces defined before implementations.** Each module exposes a clean
.hpp interface. The implementation can change without affecting callers.

For individual design decisions, see:
- [Transport layer choice](Transport.md)
- [FreeRTOS task structure](FreeRTOS.md)
- [Reconnection strategy](Reconnection.md)
- [Memory management](Memory.md)