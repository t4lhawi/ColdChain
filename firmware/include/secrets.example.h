#pragma once
// Copy to secrets.h in this folder. Keep secrets.h private.
constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
constexpr char MQTT_HOST[] = "";  // Broker's private IPv4 address, without a port
constexpr uint16_t MQTT_PORT = 1884;
constexpr char MQTT_TOPIC[] = "coldchain/readings";
