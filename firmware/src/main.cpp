#include <Arduino.h>
#include <WiFi.h>
#include <DHT.h>
#include <MQTT.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif

constexpr uint8_t SENSOR_PIN = 4;
constexpr uint8_t SENSOR_TYPE = DHT11; 
constexpr uint32_t SAMPLE_MS = 10UL * 1000;  // One reading every 10 seconds.
constexpr uint32_t WIFI_RETRY_MS = 15000;
static_assert(SAMPLE_MS >= 2000, "Allow at least two seconds between reads");

DHT sensor(SENSOR_PIN, SENSOR_TYPE);
WiFiClient network;
MQTTClient broker;
constexpr uint32_t MQTT_RETRY_MS = 5000;
uint32_t lastWifiAttempt;
uint32_t lastMqttAttempt;
uint32_t lastSample;

void publishReading() {
  float humidity = sensor.readHumidity();
  float temp = sensor.readTemperature();
  if (!isfinite(temp) || !isfinite(humidity) || humidity < 0 || humidity > 100) {
    Serial.println("Invalid DHT reading. Check wiring, pin and sensor type.");
    return;
  }
  char payload[80];
  int size = snprintf(payload, sizeof(payload), "{\"temp\":%.1f,\"hum\":%.1f}", temp, humidity);
  if (size < 0 || static_cast<size_t>(size) >= sizeof(payload)) return;

  // QoS 1 waits for the broker acknowledgement. Do not retain readings.
  if (broker.publish(MQTT_TOPIC, payload, false, 1)) {
    Serial.printf("Broker acknowledged: %s\n", payload);
  } else {
    Serial.println("Publish failed");
  }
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
  WiFi.persistent(false);
  WiFi.onEvent([](WiFiEvent_t event, WiFiEventInfo_t info) {
    if (event == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) {
      const auto reason = info.wifi_sta_disconnected.reason;
      Serial.printf("Wi-Fi disconnected (reason %u). ", reason);
      switch (reason) {
        case WIFI_REASON_NO_AP_FOUND:
          Serial.println("Network not found. Check SSID, 2.4 GHz and signal.");
          break;
        case WIFI_REASON_AUTH_FAIL:
        case WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT:
        case WIFI_REASON_HANDSHAKE_TIMEOUT:
          Serial.println("Check Wi-Fi password, security mode and signal.");
          break;
        default:
          Serial.println("Will retry.");
      }
    } else if (event == ARDUINO_EVENT_WIFI_STA_CONNECTED) {
      Serial.println("Wi-Fi associated, waiting for IP.");
    } else if (event == ARDUINO_EVENT_WIFI_STA_GOT_IP) {
      Serial.print("Wi-Fi connected, IP: ");
      Serial.println(WiFi.localIP());
    }
  });
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  Serial.println("Connecting to Wi-Fi (2.4 GHz)...");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  broker.begin(MQTT_HOST, MQTT_PORT, network);
  Serial.printf("MQTT target: %s:%u\n", MQTT_HOST, MQTT_PORT);
  lastWifiAttempt = millis();
  lastMqttAttempt = millis() - MQTT_RETRY_MS;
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
  if (!broker.connected()) {
    if (now - lastMqttAttempt < MQTT_RETRY_MS) return;
    lastMqttAttempt = now;
    String clientId = "coldchain-" + WiFi.macAddress();
    if (!broker.connect(clientId.c_str())) {
      Serial.printf("MQTT connection failed (error %d, return code %d), retrying\n",
                    broker.lastError(), broker.returnCode());
      return;
    }
    Serial.println("MQTT connected");
  }

  if (broker.loop() && now - lastSample >= SAMPLE_MS) {
    lastSample = now;
    publishReading();
  }
}
