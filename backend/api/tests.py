from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APITestCase

from items.models import FoundItem
from items.police import PoliceApiError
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
