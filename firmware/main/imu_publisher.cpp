#include "imu_publisher.hpp"
#include "config.hpp"
#include "micro_ros_node.hpp"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "esp_log.h"
#include <cmath>

static const char *TAG = "imu_publisher";

void imu_publisher_task(void *pvParameters) {
  auto session_sem = static_cast<SemaphoreHandle_t>(pvParameters);
  xSemaphoreTake(session_sem, portMAX_DELAY);
  xSemaphoreGive(session_sem);

  uint32_t tick = 0;
  const TickType_t delay_ticks = pdMS_TO_TICKS(1000 / IMU_PUBLISH_HZ);
  while (true) {
    if (micro_ros_is_connected()) {
      float t = static_cast<float>(tick) / static_cast<float>(IMU_PUBLISH_HZ);
      float ax = 0.1f * std::sin(t);
      ESP_LOGD(TAG, "IMU sample ax=%.3f on %s", ax, TOPIC_IMU);
      tick++;
    }
    vTaskDelay(delay_ticks);
  }
}
