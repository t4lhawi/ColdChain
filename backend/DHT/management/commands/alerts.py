import time

from django.core.management.base import BaseCommand

from DHT.services.alerts import dispatch, process


class Command(BaseCommand):
    def handle(self, **options):
        while True:
            process()
            dispatch()
            time.sleep(1)
