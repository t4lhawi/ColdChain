#!/bin/sh
set -eu
umask 077
set -C
sed -e "s/^DJANGO_SECRET_KEY=.*/DJANGO_SECRET_KEY=$(openssl rand -hex 48)/" \
    -e "s/^SENSOR_KEY=.*/SENSOR_KEY=$(openssl rand -hex 32)/" \
    -e "s/^MQTT_PASSWORD=.*/MQTT_PASSWORD=$(openssl rand -hex 32)/" .env.example > .env
