#pragma once

// =============================================================================
// ROS2 ESP32 Bridge — Central Configuration
// All compile-time configuration lives here.
// Do not scatter magic numbers or credentials in application code.
// =============================================================================

// -----------------------------------------------------------------------------
// WiFi
// -----------------------------------------------------------------------------
#define WIFI_SSID           "your_network_name"
#define WIFI_PASSWORD       "your_password"
#define WIFI_MAX_RETRIES    10

// -----------------------------------------------------------------------------
// Plug-and-Play Hardware Discovery & Device Identity
// -----------------------------------------------------------------------------
#define DEVICE_ID             "esp32_imu_01"
#define DISCOVERY_UDP_PORT    18889
#define DISCOVERY_LOCAL_PORT  18890

// -----------------------------------------------------------------------------
// micro-ROS Agent
// -----------------------------------------------------------------------------
#define AGENT_IP            "192.168.1.100"   // Replace with host IP
#define AGENT_PORT          8888
#define AGENT_PING_TIMEOUT_MS  2000
#define AGENT_PING_RETRIES     5

// -----------------------------------------------------------------------------
// Topics
// -----------------------------------------------------------------------------
#define TOPIC_IMU           "/imu/data"
#define TOPIC_GPIO_CMD      "/gpio/command"

// -----------------------------------------------------------------------------
// IMU Publisher
// -----------------------------------------------------------------------------
#define IMU_PUBLISH_HZ      50
#define IMU_FRAME_ID        "imu_link"

// -----------------------------------------------------------------------------
// GPIO
// -----------------------------------------------------------------------------
#define GPIO_OUTPUT_PIN     2    // Built-in LED on most ESP32 dev boards

// -----------------------------------------------------------------------------
// FreeRTOS Task Stacks (bytes)
// -----------------------------------------------------------------------------
#define STACK_WIFI_MANAGER      4096
#define STACK_MICROROS_SPIN     8192
#define STACK_IMU_PUBLISHER     4096
#define STACK_GPIO_SUBSCRIBER   2048
#define STACK_RECONNECT         4096
#define STACK_DEVICE_DESC       4096

// -----------------------------------------------------------------------------
// Reconnection Backoff
// -----------------------------------------------------------------------------
#define RECONNECT_BASE_DELAY_MS   1000
#define RECONNECT_MAX_DELAY_MS    30000