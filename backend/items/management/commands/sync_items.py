import time
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.alerts import notify, purge_expired, send_pending
from items.ingest import collect
from items.police import PoliceApiError, PoliceClient


class Command(BaseCommand):
    help = "Collect new found items from the police API."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=7, help="how many days back to query")
        parser.add_argument("--interval", type=int, help="repeat every N minutes")

    def handle(self, *args, days, interval, **options):
        if interval is not None and interval < 1:
            raise CommandError("--interval은 1 이상이어야 합니다.")
        purge_expired()  # also without a key: retention is a privacy promise
        if not settings.POLICE_API_KEY:
            self.stdout.write(
                "POLICE_API_KEY가 없어 수집하지 않습니다. backend/.env에 키를 넣거나 "
                "'python manage.py load_sample'로 샘플을 사용하세요."
            )
            return
        client = PoliceClient(settings.POLICE_API_KEY)
        while True:
            self.sync(client, days, interval)
            if interval is None:
                return
            time.sleep(interval * 60)

    def sync(self, client, days, interval):
        purge_expired()
        send_pending()
        today = timezone.localdate()
        try:
            created = collect(client, today - timedelta(days=days), today, on_new=notify)
        except PoliceApiError as error:
            if interval is None:
                raise CommandError(str(error)) from None
            self.stderr.write(str(error))
        else:
            self.stdout.write(f"새 습득물 {len(created)}건을 저장했습니다.")
