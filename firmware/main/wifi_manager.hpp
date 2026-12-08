#pragma once
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"

#define WIFI_CONNECTED_BIT BIT0

void wifi_manager_init(EventGroupHandle_t wifi_events);
void wifi_manager_task(void *pvParameters);
