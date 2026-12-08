#include "device_descriptor.hpp"
#include "config.hpp"
#include "wifi_manager.hpp"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "lwip/sockets.h"
#include <cstring>
#include <cstdio>

static const char *TAG = "device_descriptor";

static void apply_pin_config(int led_pin) {
  if (led_pin >= 0 && led_pin <= 48) {
    gpio_reset_pin(static_cast<gpio_num_t>(led_pin));
    gpio_set_direction(static_cast<gpio_num_t>(led_pin), GPIO_MODE_OUTPUT);
    ESP_LOGI(TAG, "Configured runtime LED GPIO=%d", led_pin);
  }
}

void device_descriptor_task(void *pvParameters) {
  auto wifi_events = static_cast<EventGroupHandle_t>(pvParameters);
  uint8_t mac[6] = {0};
  esp_read_mac(mac, ESP_MAC_WIFI_STA);

  char mac_str[24];
  snprintf(mac_str, sizeof(mac_str), "%02X:%02X:%02X:%02X:%02X:%02X",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);

  int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
  int broadcast = 1;
  setsockopt(sock, SOL_SOCKET, SO_BROADCAST, &broadcast, sizeof(broadcast));

  sockaddr_in local_addr{};
  local_addr.sin_family = AF_INET;
  local_addr.sin_port = htons(DISCOVERY_LOCAL_PORT);
  local_addr.sin_addr.s_addr = htonl(INADDR_ANY);
  bind(sock, reinterpret_cast<sockaddr *>(&local_addr), sizeof(local_addr));

  timeval tv{0, 200000};
  setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));

  sockaddr_in host_disc{};
  host_disc.sin_family = AF_INET;
  host_disc.sin_port = htons(DISCOVERY_UDP_PORT);
  inet_aton(AGENT_IP, &host_disc.sin_addr);

  char hello_pkt[320];
  snprintf(hello_pkt, sizeof(hello_pkt),
           "{\"type\":\"HELLO\",\"transport\":\"udp\",\"device_id\":\"%s\","
           "\"board\":\"ESP32-WROOM-32\",\"mac\":\"%s\",\"firmware_version\":\"1.2.0\","
           "\"cmd_port\":%d,\"peripherals\":[\"imu_i2c\",\"gpio\"]}",
           DEVICE_ID, mac_str, DISCOVERY_LOCAL_PORT);

  char rx_buf[512];
  while (true) {
    if (wifi_manager_is_connected(wifi_events) && sock >= 0) {
      sendto(sock, hello_pkt, strlen(hello_pkt), 0,
             reinterpret_cast<sockaddr *>(&host_disc), sizeof(host_disc));

      sockaddr_in sender{};
      socklen_t slen = sizeof(sender);
      int n = recvfrom(sock, rx_buf, sizeof(rx_buf) - 1, 0,
                       reinterpret_cast<sockaddr *>(&sender), &slen);
      if (n > 0) {
        rx_buf[n] = '\0';
        if (strstr(rx_buf, "WHOAMI") != nullptr) {
          sendto(sock, hello_pkt, strlen(hello_pkt), 0,
                 reinterpret_cast<sockaddr *>(&sender), slen);
        } else if (strstr(rx_buf, "CFG_PINS") != nullptr) {
          int led_pin = GPIO_OUTPUT_PIN;
          const char *led_pos = strstr(rx_buf, "\"led_gpio\"");
          if (led_pos != nullptr) {
            sscanf(led_pos, "\"led_gpio\"%*[: ]%d", &led_pin);
          }
          apply_pin_config(led_pin);
          const char *ack = "{\"type\":\"CFG_ACK\",\"ok\":true}";
          sendto(sock, ack, strlen(ack), 0,
                 reinterpret_cast<sockaddr *>(&sender), slen);
        }
      }
    }
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}
