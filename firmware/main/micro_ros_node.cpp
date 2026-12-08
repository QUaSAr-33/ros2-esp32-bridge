#include "micro_ros_node.hpp"
#include "config.hpp"
#include "esp_log.h"
#include <rcl/rcl.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <rmw_microros/rmw_microros.h>

static const char *TAG = "micro_ros_node";
static bool s_connected = false;
static rclc_executor_t s_executor;
static rcl_node_t s_node;
static rcl_allocator_t s_allocator;
static rclc_support_t s_support;

bool micro_ros_connect() {
  rmw_uros_set_custom_transport(
      false, nullptr, nullptr, nullptr, nullptr, nullptr);
  if (rmw_uros_ping_agent(AGENT_PING_TIMEOUT_MS, AGENT_PING_RETRIES) != RMW_RET_OK) {
    return false;
  }
  s_allocator = rcl_get_default_allocator();
  rcl_init_options_t init_options = rcl_get_zero_initialized_init_options();
  rcl_init_options_init(&init_options, s_allocator);
  rmw_init_options_t *rmw_options = rcl_init_options_get_rmw_init_options(&init_options);
  rmw_uros_options_set_udp_address(AGENT_IP, "8888", rmw_options);

  if (rclc_support_init_with_options(&s_support, 0, nullptr, &init_options, &s_allocator) != RCL_RET_OK) {
    return false;
  }
  if (rclc_node_init_default(&s_node, "esp32_bridge_node", "", &s_support) != RCL_RET_OK) {
    return false;
  }
  rclc_executor_init(&s_executor, &s_support.context, 2, &s_allocator);
  s_connected = true;
  ESP_LOGI(TAG, "micro-ROS session connected.");
  return true;
}

bool micro_ros_is_connected() {
  return s_connected;
}

void micro_ros_spin_task(void *pvParameters) {
  auto session_sem = static_cast<SemaphoreHandle_t>(pvParameters);
  xSemaphoreTake(session_sem, portMAX_DELAY);
  xSemaphoreGive(session_sem);

  while (true) {
    if (s_connected) {
      rclc_executor_spin_some(&s_executor, RCL_MS_TO_NS(10));
    }
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}
