from django.core.management.base import BaseCommand

from api.alerts import notify, purge_expired, send_pending
from items.ingest import collect
from items.police import SampleClient


class Command(BaseCommand):
    help = "Load the sample found items. Safe to run repeatedly."

    def handle(self, *args, **options):
        purge_expired()
        send_pending()
        created = collect(SampleClient(), on_new=notify)
        self.stdout.write(f"샘플 습득물 {len(created)}건을 새로 저장했습니다.")
