#pragma once
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

bool micro_ros_connect();
bool micro_ros_is_connected();
void micro_ros_spin_task(void *pvParameters);
