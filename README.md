# ColdChain on Oracle Cloud

Use an Ubuntu VM (ARM64 or x86-64) with [Docker Engine and Compose v2](https://docs.docker.com/engine/install/ubuntu/), OpenSSL and unzip. Run commands as a user with Docker access. In Oracle's security list or NSG, allow SSH only from your IP. Leave 8000 and 1883 closed. Allow outbound HTTPS and your SMTP port.

## Project layout

- `backend/` contains Django, its Dockerfile, templates and built static assets.
- `backend/DHT/services/` handles MQTT ingestion and alert delivery. Django commands start the workers.
- `frontend/src/` contains the React dashboard, chart, polling hook and formatters.
- `infra/mosquitto/` configures the passwordless broker.
- [ESP32 firmware and wiring](firmware/README.md) covers DHT11/DHT22 readings over MQTT.

## Deployment

Run these commands from the project root on the VM. Skip setup.sh if you already have a .env file.

```sh
sh setup.sh
nano .env
docker compose build migrate
docker compose up -d
docker compose ps
docker compose logs --tail 30 alerts mqtt broker
```

Setup generates secrets once. Keep .env private. To apply edits run `docker compose up -d` again. Rebuild migrate after code changes since all Python services use that image.

If another broker uses port 1883 on the Docker host, set `MQTT_HOST_PORT=1884` in `.env` and rerun `docker compose up -d`. Local publishers then connect to `127.0.0.1:1884`. For SSH forwarding, change the broker tunnel to `-L 1883:127.0.0.1:1884`. The Docker services still use port 1883 internally.

## Notifications

- For email set SMTP_HOST, SMTP_USER, SMTP_PASSWORD (provider app password), EMAIL_FROM (verified sender) and EMAIL_TO (one recipient). Port 587 uses STARTTLS, 465 uses implicit TLS. Single-quote values containing dollar signs or spaces.
- For Telegram create a bot with @BotFather, start a chat with it and send /start. Set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID (the numeric message.chat.id from the bot's getUpdates response). Keep the token secret.
- Leave EMAIL_TO or TELEGRAM_CHAT_ID blank to disable that channel. Check logs for failures. Each channel retries independently up to six total attempts before dropping a failed message.

The worker treats readings as one sensor stream. Below TEMP_MIN (2 °C) triggers LOW, above TEMP_MAX (8 °C) triggers HIGH. Returning inside the inclusive range triggers NORMAL. Repeated states stay quiet. Humidity is included for context. No offline sensor detection. Keep one alerts worker and one MQTT listener. SQLite readings, queued deliveries and state survive restarts in the data volume. Avoid docker compose down -v. A fresh monitor processes all existing rows, so importing history can send historical alerts.

## Connect

From your laptop, substitute your key and VM address and leave this tunnel running.

```sh
ssh -i /path/to/key -N -L 8000:127.0.0.1:8000 -L 1883:127.0.0.1:1883 ubuntu@VM_IP
```

Open http://localhost:8000/ or point an MQTT publisher on that laptop at localhost port 1883. Leave the username and password blank. Anyone who can reach the broker can publish and subscribe. Use topic coldchain/readings, QoS 1 and retain off. Send JSON like `{"temp":5.3,"hum":72}`. Retained replays are ignored. Messages sent while disconnected can be lost. For remote hardware use a trusted gateway with this tunnel or bind the broker to a private VPN address accessible to the sensor. MQTT here is plaintext within the tunnel. Dashboard and read APIs have no login, so keep them private.

## Test on the VM

After the listener connects, run these in the project directory. This writes real readings and can notify configured recipients.

```sh
docker compose exec -T broker sh -c 'mosquitto_pub -q 1 -t coldchain/readings -m "{\"temp\":10,\"hum\":55}"'
sleep 3
curl http://127.0.0.1:8000/latest/
curl -H "X-Sensor-Key: $(grep '^SENSOR_KEY=' .env | cut -d= -f2)" \
  -H 'Content-Type: application/json' -d '{"temp":4,"hum":60}' http://127.0.0.1:8000/api/post
docker compose logs -f alerts
```

Expect HIGH then NORMAL on a fresh install. Existing HTTP devices must now send X-Sensor-Key and both numeric fields. For isolated automated tests run `docker compose exec web python manage.py test`.

## React dashboard

Use `frontend/src` for the live dashboard. The root-level `main.jsx`, `style.css` and `index.html` are a separate demo. See the [frontend editing guide](frontend/README.md) for a map of components and styles.

With Django running on port 8000, run `cd frontend`, `npm ci` and `npm run dev`. Open http://127.0.0.1:5173 to see changes on save.

The production React bundle is checked into backend/static/. Docker serves it through WhiteNoise, so the VM needs no Node installation. After editing frontend/src/, run the following with Node 22+ on your development machine and include the rebuilt static files when deploying.

```sh
cd frontend
npm ci
npm run build
cd ..
docker compose build migrate
docker compose up -d
```

The dashboard polls /api/readings every five seconds. The connection indicator refers to the API. Check the last measurement timestamp for sensor freshness. Both charts and CSV export use the selected number of latest samples (up to 500). The chart spaces readings by sample order. The table shows the latest ten.
