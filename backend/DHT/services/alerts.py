import json
from datetime import timedelta
from urllib.request import urlopen

from django.conf import settings as cfg
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from DHT.models import Delivery, Dht11, Monitor

REMINDER_INTERVAL = timedelta(seconds=10)
MAX_REMINDER_AGE = timedelta(seconds=30)


def process():
    monitor, _ = Monitor.objects.get_or_create(pk=1)
    readings = list(Dht11.objects.filter(pk__gt=monitor.last_id).order_by("pk")[:100])
    if not readings:
        return
    now = timezone.now()
    with transaction.atomic():
        for row in readings:
            if row.temp is None:
                monitor.last_id = row.pk
                continue
            state = "LOW" if row.temp < cfg.TEMP_MIN else (
                "HIGH" if row.temp > cfg.TEMP_MAX else "NORMAL")
            reminder = state == monitor.state
            if reminder:
                if (state == "NORMAL" or row != readings[-1] or not row.dt
                        or now - row.dt >= MAX_REMINDER_AGE):
                    monitor.last_id = row.pk
                    continue
                if monitor.last_alert_at and now - monitor.last_alert_at < REMINDER_INTERVAL:
                    # Recheck an early sample next poll instead of losing a full interval.
                    break
            monitor.last_id = row.pk
            monitor.state = state
            monitor.last_alert_at = now
            label = f"{state} reminder" if reminder else state
            body = (f"ColdChain {label} | {row.temp} °C (range {cfg.TEMP_MIN}–"
                    f"{cfg.TEMP_MAX} °C) | humidity {row.hum}% | {row.dt}")
            print(body)
            for channel, enabled in (("email", cfg.EMAIL_TO), ("telegram", cfg.TELEGRAM_CHAT_ID)):
                if enabled:
                    Delivery.objects.create(channel=channel, body=body, due=now)
        monitor.save()


def send(item):
    if item.channel == "email":
        if not send_mail(item.body.split(" |")[0], item.body, None, [cfg.EMAIL_TO]):
            raise RuntimeError("SMTP rejected email")
    else:
        payload = json.dumps({"chat_id": cfg.TELEGRAM_CHAT_ID, "text": item.body}).encode()
        from urllib.request import Request
        request = Request(f"https://api.telegram.org/bot{cfg.TELEGRAM_TOKEN}/sendMessage",
                          data=payload, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=10) as response:
            if not json.load(response)["ok"]:
                raise RuntimeError("Telegram rejected message")


def dispatch():
    for channel in ("email", "telegram"):
        item = Delivery.objects.filter(channel=channel).order_by("pk").first()
        if not item or item.due > timezone.now():
            continue
        try:
            send(item)
            print(channel, "delivery accepted", item.pk)
        except Exception as exc:
            item.attempts += 1
            print(channel, "delivery failed", type(exc).__name__, item.attempts)
            if item.attempts < 6:
                item.due = timezone.now() + timedelta(seconds=5 * 2**item.attempts)
                item.save()
                continue
            print(channel, "giving up on delivery", item.pk)
        item.delete()
