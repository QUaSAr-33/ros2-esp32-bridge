#include "config.hpp"
#include "device_descriptor.hpp"
#include "gpio_subscriber.hpp"
#include "imu_publisher.hpp"
#include "micro_ros_node.hpp"
#include "reconnect_manager.hpp"
#include "wifi_manager.hpp"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

extern "C" void app_main(void) {
  EventGroupHandle_t wifi_events = xEventGroupCreate();
  SemaphoreHandle_t session_sem = xSemaphoreCreateBinary();

  static ReconnectContext reconnect_ctx;
  reconnect_ctx.wifi_events = wifi_events;
  reconnect_ctx.session_sem = session_sem;

  wifi_manager_init(wifi_events);

  xTaskCreatePinnedToCore(wifi_manager_task, "wifi_manager_task",
                          STACK_WIFI_MANAGER, nullptr, 5, nullptr, 0);
  xTaskCreatePinnedToCore(reconnect_manager_task, "reconnect_manager_task",
                          STACK_RECONNECT, &reconnect_ctx, 3, nullptr, 0);
  xTaskCreatePinnedToCore(micro_ros_spin_task, "micro_ros_spin_task",
                          STACK_MICROROS_SPIN, session_sem, 6, nullptr, 1);
  xTaskCreatePinnedToCore(imu_publisher_task, "imu_publisher_task",
                          STACK_IMU_PUBLISHER, session_sem, 4, nullptr, 1);
  xTaskCreatePinnedToCore(gpio_subscriber_task, "gpio_subscriber_task",
                          STACK_GPIO_SUBSCRIBER, session_sem, 4, nullptr, 1);
  xTaskCreatePinnedToCore(device_descriptor_task, "device_descriptor_task",
                          STACK_DEVICE_DESC, wifi_events, 3, nullptr, 0);
}
