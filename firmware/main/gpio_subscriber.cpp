#include "gpio_subscriber.hpp"
#include "config.hpp"
#include "micro_ros_node.hpp"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "esp_log.h"

static const char *TAG = "gpio_subscriber";

void gpio_subscriber_task(void *pvParameters) {
  auto session_sem = static_cast<SemaphoreHandle_t>(pvParameters);
  gpio_reset_pin(static_cast<gpio_num_t>(GPIO_OUTPUT_PIN));
  gpio_set_direction(static_cast<gpio_num_t>(GPIO_OUTPUT_PIN), GPIO_MODE_OUTPUT);

  xSemaphoreTake(session_sem, portMAX_DELAY);
  xSemaphoreGive(session_sem);
  ESP_LOGI(TAG, "GPIO subscriber listening on %s (pin %d)", TOPIC_GPIO_CMD, GPIO_OUTPUT_PIN);

  while (true) {
    vTaskDelay(pdMS_TO_TICKS(50));
  }
}
