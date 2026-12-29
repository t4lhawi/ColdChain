from django.core.management.base import BaseCommand

from DHT.services.mqtt import listen


class Command(BaseCommand):
    def handle(self, **options):
        listen()
