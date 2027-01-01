# ColdChain ESP32 sensor

The Arduino sketch sends Celsius and relative humidity to the existing MQTT worker every 10 seconds. Django records the receipt time and handles email and Telegram. Use one device per deployment because the dashboard treats every reading as part of one stream.

## Wire the sensor

Disconnect power first. The defaults assume a classic ESP32 Dev Module and a DHT11 module rated for 3.3 V. Check the labels on your module because pin order varies.

| DHT module | ESP32 |
| --- | --- |
| VCC or + | 3V3 |
| GND or − | GND |
| DATA or OUT | GPIO 4 |

For a bare four-pin sensor, leave NC disconnected and add a 10 kΩ pull-up between DATA and 3V3 if the board has none. Keep the data line at 3.3 V. See the [Adafruit DHT wiring guide](https://learn.adafruit.com/dht/connecting-to-a-dhtxx-sensor). For a DHT22, set `SENSOR_TYPE` to `DHT22` in the sketch. Change `SENSOR_PIN` if you wired another GPIO.

## Connect to the local broker

Use a trusted, isolated network. This broker accepts anonymous, unencrypted MQTT. Anyone who can reach it can submit measurements and trigger alerts. Keep it off the public internet and restrict access to the ESP32 in your host firewall. For a remote VM, use a private gateway as described in the [project README](../README.md).

1. Run `ipconfig` on the Docker PC and find its IPv4 address on the network shared with the board. Use a stable address. The following example uses `192.168.1.50`.
2. Set these entries in the project root `.env`, substituting the actual PC address.

   ```dotenv
   MQTT_BIND_IP=192.168.1.50
   MQTT_HOST_PORT=1884
   MQTT_TOPIC=coldchain/readings
   ```

3. From the project root, run `docker compose up -d broker mqtt`. This replaces the loopback binding for the broker only. Local MQTT tools must now use that LAN address. Restore `MQTT_BIND_IP=127.0.0.1` and rerun the command to return to local-only access.
4. If `include/secrets.h` is missing, move your existing `ColdChainESP32/secrets.h` there or copy [include/secrets.example.h](include/secrets.example.h) to `include/secrets.h`. Fill in your 2.4 GHz Wi-Fi name, password and the same PC address in `MQTT_HOST`. Match the port and topic above. Use the address alone without a URL scheme. The ESP32 cannot use localhost to reach your PC.

## Build and upload

Open the **firmware** folder in PlatformIO IDE for VS Code. [platformio.ini](platformio.ini) selects the ESP32 Dev Module and Arduino framework. PlatformIO installs the libraries on the first build. Edit the sensor settings in [src/main.cpp](src/main.cpp).

Use **Build**, **Upload** and **Serial Monitor** in PlatformIO, or run these commands from the firmware folder in a PlatformIO terminal.

```sh
pio run
pio run -t upload
pio device monitor
```

Connect the board over USB before uploading. Rebuild and upload after changing credentials. Keep the configured firmware binary private.

At **115200 baud**, expect `MQTT connected` followed by a broker acknowledgement such as `Broker acknowledged: {"temp":5.3,"hum":72.0}`. A build without credentials only prints a configuration reminder.

Check [the latest reading](http://localhost:8000/latest/) and [the dashboard](http://localhost:8000/). The first real reading can trigger notifications. If the broker acknowledges a message but the dashboard stays unchanged, check `docker compose logs --tail 30 mqtt broker` and compare topics.

The device skips failed reads and does not collect samples while disconnected. MQTT QoS 1 may redeliver an unacknowledged packet. Retain is disabled. A broker acknowledgement confirms MQTT receipt only. The backend alerts on range changes, including recovery, and sends a reminder about every 10 seconds while fresh readings remain HIGH or LOW. Humidity is included for context.
