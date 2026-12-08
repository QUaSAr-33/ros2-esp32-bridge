#include "reconnect_manager.hpp"
#include "config.hpp"
#include "micro_ros_node.hpp"
#include "wifi_manager.hpp"
#include "esp_log.h"
#include <algorithm>

static const char *TAG = "reconnect_manager";

void reconnect_manager_task(void *pvParameters) {
  auto *ctx = static_cast<ReconnectContext *>(pvParameters);
  uint32_t backoff_ms = RECONNECT_BASE_DELAY_MS;

  while (true) {
    xEventGroupWaitBits(ctx->wifi_events, WIFI_CONNECTED_BIT, pdFALSE, pdTRUE, portMAX_DELAY);

    if (!micro_ros_is_connected()) {
      ESP_LOGI(TAG, "Pinging micro-ROS agent at %s:%d...", AGENT_IP, AGENT_PORT);
      if (micro_ros_connect()) {
        backoff_ms = RECONNECT_BASE_DELAY_MS;
        xSemaphoreGive(ctx->session_sem);
      } else {
        vTaskDelay(pdMS_TO_TICKS(backoff_ms));
        backoff_ms = std::min<uint32_t>(backoff_ms * 2, RECONNECT_MAX_DELAY_MS);
        continue;
      }
    }
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}
