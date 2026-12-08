#pragma once
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/semphr.h"

struct ReconnectContext {
  EventGroupHandle_t wifi_events;
  SemaphoreHandle_t session_sem;
};

void reconnect_manager_task(void *pvParameters);
