#include <Arduino.h>
#include <WiFi.h>
#include <DHT.h>
#include <esp_idf_version.h>
#include <mqtt_client.h>
#include <atomic>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif

constexpr uint8_t SENSOR_PIN = 4;
constexpr uint8_t SENSOR_TYPE = DHT11;  // Change to DHT22 for an AM2302.
constexpr uint32_t SAMPLE_MS = 20UL * 60 * 1000;  // Une mesure toutes les 20 minutes.
constexpr uint32_t WIFI_RETRY_MS = 15000;
static_assert(SAMPLE_MS >= 2000, "Allow at least two seconds between reads");

DHT sensor(SENSOR_PIN, SENSOR_TYPE);
esp_mqtt_client_handle_t broker = nullptr;
std::atomic<bool> connected{false};
uint32_t lastWifiAttempt;
uint32_t lastSample;

void onMqtt(void *, esp_event_base_t, int32_t id, void *data) {
  auto event = static_cast<esp_mqtt_event_handle_t>(data);
  switch (id) {
    case MQTT_EVENT_CONNECTED:
      connected = true;
      Serial.println("MQTT connected");
      break;
    case MQTT_EVENT_DISCONNECTED:
      connected = false;
      Serial.println("MQTT disconnected, retrying");
      break;
    case MQTT_EVENT_PUBLISHED:
      Serial.printf("Broker acknowledged message %d\n", event->msg_id);
      break;
  }
}

void startBroker() {
  esp_mqtt_client_config_t config = {};
#if ESP_IDF_VERSION_MAJOR >= 5
  config.broker.address.hostname = MQTT_HOST;
  config.broker.address.port = MQTT_PORT;
  config.broker.address.transport = MQTT_TRANSPORT_OVER_TCP;
#else
  config.host = MQTT_HOST;
  config.port = MQTT_PORT;
  config.transport = MQTT_TRANSPORT_OVER_TCP;
#endif
  broker = esp_mqtt_client_init(&config);
  if (!broker ||
      esp_mqtt_client_register_event(broker, MQTT_EVENT_ANY, onMqtt, nullptr) != ESP_OK ||
      esp_mqtt_client_start(broker) != ESP_OK) {
    Serial.println("MQTT initialization failed, restarting in 10 seconds");
    delay(10000);
    ESP.restart();
  }
}

void publishReading() {
  float humidity = sensor.readHumidity();
  float temp = sensor.readTemperature();
  if (!isfinite(temp) || !isfinite(humidity) || humidity < 0 || humidity > 100) {
    Serial.println("Invalid DHT reading. Check wiring, pin and sensor type.");
    return;
  }
  char payload[80];
  int size = snprintf(payload, sizeof(payload), "{\"temp\":%.1f,\"hum\":%.1f}", temp, humidity);
  if (size < 0 || size >= sizeof(payload)) return;
  int message = esp_mqtt_client_publish(broker, MQTT_TOPIC, payload, size, 1, 0);
  if (message < 0) Serial.println("Publish failed");
  else Serial.printf("Sent %d: %s\n", message, payload);
}

void setup() {
  Serial.begin(115200);
  sensor.begin();
  if (!WIFI_SSID[0] || !MQTT_HOST[0]) {
    for (;;) {
      Serial.println("Configure Wi-Fi and MQTT_HOST in secrets.h, then upload again.");
      delay(5000);
    }
  }
  WiFi.mode(WIFI_STA);
  WiFi.persistent(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastWifiAttempt = millis();
  lastSample = millis() - SAMPLE_MS + 2500;
}

void loop() {
  delay(50);
  const uint32_t now = millis();
  if (WiFi.status() != WL_CONNECTED) {
    if (now - lastWifiAttempt >= WIFI_RETRY_MS) {
      Serial.println("Wi-Fi unavailable, reconnecting");
      lastWifiAttempt = now;
      WiFi.reconnect();
    }
    return;
  }
  if (!broker) {
    Serial.println("Wi-Fi connected, starting MQTT");
    startBroker();
  }
  if (connected && now - lastSample >= SAMPLE_MS) {
    lastSample = now;
    publishReading();
  }
}
