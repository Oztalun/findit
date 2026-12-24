from django.core.management.base import BaseCommand

from items.ingest import collect
from items.police import SampleClient


class Command(BaseCommand):
    help = "Load the sample found items. Safe to run repeatedly."

    def handle(self, *args, **options):
        created = collect(SampleClient())
        self.stdout.write(f"샘플 습득물 {len(created)}건을 새로 저장했습니다.")
