from datetime import timedelta
from io import BytesIO, StringIO, TextIOWrapper
from unittest import mock

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail import send_mail
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from api.alerts import send_pending
from api.models import Alert, AlertNotification
from items.models import FoundItem
from items.police import SAMPLE_DIR, PoliceApiError
from items.tests import TempMediaMixin


class CodesTests(APITestCase):
    def test_codes(self):
        data = self.client.get("/api/codes/").json()
        self.assertIn({"code": "PRA000", "name": "가방"}, data["categories"])
        self.assertIn({"code": "LCA000", "name": "서울특별시"}, data["regions"])
        self.assertNotIn("PRP000", [c["code"] for c in data["categories"]])


class ItemDetailTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        call_command("load_sample", stdout=StringIO())
        self.item = FoundItem.objects.get(name="검정색 반지갑")
        self.url = f"/api/items/{self.item.atc_id}/1/"

    def test_detail(self):
        data = self.client.get(self.url).json()
        self.assertEqual(
            set(data),
            {
                "atc_id", "fd_sn", "name", "color", "category", "category_name",
                "found_date", "place", "found_place", "org_name", "tel", "status",
                "region", "region_name", "image_url",
            },
        )
        self.assertEqual(data["category_name"], "지갑")
        self.assertEqual(data["region_name"], "서울특별시")
        self.assertEqual(data["found_date"], "2026-12-01")
        self.assertTrue(data["image_url"].startswith("http://testserver/media/items/"))

    def test_not_found(self):
        response = self.client.get("/api/items/NOPE/1/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "습득물을 찾을 수 없습니다."})

    @override_settings(POLICE_API_KEY="k")
    def test_refresh_updates_and_survives_failure(self):
        with mock.patch("api.views.PoliceClient") as client:
            client.return_value.get_detail.return_value = {"csteSteNm": "반환", "tel": ""}
            data = self.client.get(self.url).json()
            self.assertEqual((data["status"], data["tel"]), ("반환", "02-000-0000"))

            client.return_value.get_detail.side_effect = PoliceApiError("down")
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "반환")

    def test_cors(self):
        response = self.client.get(self.url, HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response["Access-Control-Allow-Origin"], "http://localhost:5173")


def sample_photo(number, name="photo.jpg"):
    return SimpleUploadedFile(name, (SAMPLE_DIR / "photos" / f"{number:02d}.jpg").read_bytes())


class SearchTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        call_command("load_sample", stdout=StringIO())

    def post(self, **fields):
        data = {"photos": [sample_photo(2)], "lost_date": "2026-11-01", "category": "PRH000"}
        data.update(fields)
        data = {key: value for key, value in data.items() if value is not None}
        return self.client.post("/api/search/", data, format="multipart")

    def names(self, **fields):
        response = self.post(**fields)
        self.assertEqual(response.status_code, 200, response.content)
        return [item["name"] for item in response.json()["results"]]

    def test_ranks_by_similarity(self):
        data = self.post().json()
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["results"][0]["name"], "갈색 지갑")
        self.assertAlmostEqual(data["results"][0]["similarity"], 1.0, places=3)
        scores = [item["similarity"] for item in data["results"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(data["results"][0]["image_url"].startswith("http://testserver/media/"))

    def test_best_of_several_photos(self):
        results = self.post(photos=[sample_photo(1), sample_photo(3)]).json()["results"]
        self.assertEqual({item["name"] for item in results[:2]}, {"검정색 반지갑", "빨간 지갑"})

    def test_filters(self):
        self.assertEqual(self.names(region="LCI000"), ["빨간 지갑"])
        self.assertEqual(self.names(lost_date="2026-12-10"), ["빨간 지갑"])
        self.assertEqual(self.names(lost_date="2026-12-11"), [])
        self.assertEqual(len(self.names(region="")), 3)

    def test_top_20(self):
        template = FoundItem.objects.get(name="갈색 지갑")
        for number in range(25):
            template.pk, template.atc_id = None, f"X{number}"
            template.save()
        self.assertEqual(self.post().json()["count"], 20)

    def test_invalid_input(self):
        gif = BytesIO()
        Image.new("RGB", (8, 8)).save(gif, "GIF")
        tomorrow = timezone.localdate() + timedelta(days=1)
        cases = [
            {"photos": None},
            {"photos": [sample_photo(1) for _ in range(4)]},
            {"photos": [SimpleUploadedFile("a.jpg", b"not an image")]},
            {"photos": [SimpleUploadedFile("a.gif", gif.getvalue())]},
            {"photos": "text"},
            {"lost_date": None},
            {"lost_date": "yesterday"},
            {"lost_date": tomorrow.isoformat()},
            {"category": None},
            {"category": "PRP000"},
            {"region": "nowhere"},
        ]
        for fields in cases:
            with self.subTest(fields=fields):
                response = self.post(**fields)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()), ["detail"])
                self.assertRegex(response.json()["detail"], "[가-힣]")

    def test_large_photos_are_accepted_in_memory(self):
        # A valid JPEG padded past Django's default 2.5MB in-memory limit.
        big = SimpleUploadedFile("big.jpg", sample_photo(2).read() + bytes(9 * 1024 * 1024))
        self.assertEqual(self.post(photos=[big]).status_code, 200)
        huge = SimpleUploadedFile("huge.jpg", bytes(10 * 1024 * 1024 + 1))
        self.assertIn("10MB", self.post(photos=[huge]).json()["detail"])

    def test_not_multipart(self):
        response = self.client.post("/api/search/", {}, format="json")
        self.assertEqual(response.status_code, 415)
        self.assertEqual(list(response.json()), ["detail"])


@override_settings(ALERT_SIMILARITY_THRESHOLD=0.99, FRONTEND_URL="http://front")
class AlertTests(TempMediaMixin, APITestCase):
    def post(self, **fields):
        data = {
            "photos": [sample_photo(2)],
            "lost_date": "2026-12-01",
            "category": "PRH000",
            "email": "a@example.com",
            "consent": "true",
        }
        data.update(fields)
        data = {key: value for key, value in data.items() if value is not None}
        return self.client.post("/api/alerts/", data, format="multipart")

    def load(self):
        call_command("load_sample", stdout=StringIO())

    def test_create(self):
        response = self.post(photos=[sample_photo(1), sample_photo(2)])
        self.assertEqual(response.status_code, 201, response.content)
        alert = Alert.objects.get()
        self.assertEqual(
            response.json(),
            {
                "email": "a@example.com",
                "expires_at": timezone.localtime(alert.expires_at).isoformat(timespec="seconds"),
            },
        )
        self.assertTrue(response.json()["expires_at"].endswith("+09:00"))
        days = (alert.expires_at - alert.created_at).total_seconds() / 86400
        self.assertAlmostEqual(days, 30, places=3)
        self.assertEqual(len(alert.embedding), 2 * 48 * 4)  # two fake vectors

    def test_invalid(self):
        for fields in [{"consent": "false"}, {"consent": None}, {"email": "nope"},
                       {"email": None}, {"photos": None}]:
            with self.subTest(fields=fields):
                response = self.post(**fields)
                self.assertEqual(response.status_code, 400)
                self.assertRegex(response.json()["detail"], "[가-힣]")
        self.assertFalse(Alert.objects.exists())

    def test_mail_once_for_a_matching_new_item(self):
        self.post(photos=[sample_photo(1), sample_photo(2)], region="LCA000")
        self.load()
        self.load()

        # Photos 1 and 2 are the two Seoul wallets.
        self.assertEqual(len(mail.outbox), 2)
        item = FoundItem.objects.get(name="갈색 지갑")
        token = Alert.objects.get().token
        body = next(m.body for m in mail.outbox if "갈색 지갑" in m.body)
        self.assertEqual(mail.outbox[0].to, ["a@example.com"])
        self.assertIn(f"http://front/items/{item.atc_id}/1", body)
        self.assertIn(f"http://front/alerts/cancel/{token}", body)

    def test_no_mail_when_filtered_out(self):
        for fields in [{"category": "PRA000", "region": "LCI000"},
                       {"region": "LCI000"},
                       {"lost_date": "2026-12-20"}]:
            self.post(**fields)
        self.load()
        self.assertEqual(mail.outbox, [])

    def test_threshold(self):
        self.post()
        with override_settings(ALERT_SIMILARITY_THRESHOLD=1.01):
            self.load()
        self.assertEqual(mail.outbox, [])

    def test_failed_mail_is_sent_later(self):
        self.post()
        with mock.patch("api.alerts.send_mail", side_effect=ConnectionRefusedError):
            with self.assertLogs("api.alerts", "WARNING"):
                self.load()
        self.assertIsNone(AlertNotification.objects.get().sent_at)

        send_pending()
        send_pending()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIsNotNone(AlertNotification.objects.get().sent_at)

    def test_expired_alerts_are_deleted_without_a_key(self):
        self.post()
        Alert.objects.update(expires_at=timezone.now())
        self.load()
        self.assertEqual(mail.outbox, [])
        self.post()
        Alert.objects.update(expires_at=timezone.now())
        call_command("sync_items", stdout=StringIO())
        self.assertFalse(Alert.objects.exists())

    def test_cancel(self):
        self.post()
        url = f"/api/alerts/{Alert.objects.get().token}/"
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(Alert.objects.exists())
        response = self.client.delete(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(list(response.json()), ["detail"])

    def test_cancel_preflight(self):
        response = self.client.options(
            "/api/alerts/x/",
            HTTP_ORIGIN="http://localhost:5173",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="DELETE",
        )
        self.assertIn("DELETE", response["Access-Control-Allow-Methods"])


@override_settings(MAILERS={"default": {"BACKEND": "api.mail.EmailBackend"}})
class ConsoleMailTests(APITestCase):
    def test_prints_readable_text_even_on_a_cp949_console(self):
        link = "http://localhost:5173/alerts/cancel/" + "t" * 80
        raw = BytesIO()
        console = TextIOWrapper(raw, encoding="cp949", newline="")
        with mock.patch("sys.stdout", console):
            send_mail("[findit] 알림", f"물품명: 지갑 \U0001f45b\n{link}\n", None, ["a@example.com"])
        console.flush()
        output = raw.getvalue().decode("cp949")
        for expected in ["제목: [findit] 알림", "받는 사람: a@example.com", "물품명: 지갑 ?", link]:
            self.assertIn(expected, output)
