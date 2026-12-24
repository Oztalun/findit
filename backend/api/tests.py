from datetime import timedelta
from io import BytesIO, StringIO
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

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
