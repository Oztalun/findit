import shutil
import tempfile
from io import StringIO
from unittest import mock

import requests
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from items.models import FoundItem
from items.ingest import collect
from items.police import PoliceApiError, PoliceClient, SampleClient, parse_items

OK = (
    "<response><header><resultCode>00</resultCode></header><body><items>"
    "<item><atcId>F1</atcId><fdSn>1</fdSn><fdPrdtNm> 지갑 </fdPrdtNm><clrNm/></item>"
    "</items></body></response>"
)


class TempMediaMixin:
    """Keep files written by tests out of backend/media."""

    def setUp(self):
        super().setUp()
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        override = override_settings(
            MEDIA_ROOT=media, POLICE_API_KEY="", EMBEDDER="matching.fake.FakeEmbedder"
        )
        override.enable()
        self.addCleanup(override.disable)


class ParserTests(TestCase):
    def test_parses_items(self):
        self.assertEqual(
            parse_items(OK), [{"atcId": "F1", "fdSn": "1", "fdPrdtNm": "지갑", "clrNm": ""}]
        )

    def test_error_response(self):
        xml = (
            "<OpenAPI_ServiceResponse><cmmMsgHeader>"
            "<returnAuthMsg>SERVICE_KEY_IS_NOT_REGISTERED_ERROR</returnAuthMsg>"
            "</cmmMsgHeader></OpenAPI_ServiceResponse>"
        )
        with self.assertRaisesMessage(PoliceApiError, "SERVICE_KEY_IS_NOT_REGISTERED_ERROR"):
            parse_items(xml)

    def test_broken_xml(self):
        with self.assertRaises(PoliceApiError):
            parse_items("<html>")

    def test_request_errors_do_not_leak_key(self):
        error = requests.ConnectionError("https://x?serviceKey=SECRET")
        with mock.patch("items.police.requests.get", side_effect=error):
            with self.assertRaises(PoliceApiError) as caught:
                PoliceClient("SECRET").get_detail("F1", 1)
        self.assertNotIn("SECRET", str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)


class LoadSampleTests(TempMediaMixin, TestCase):
    def test_loads_once(self):
        call_command("load_sample", stdout=StringIO())
        count = FoundItem.objects.count()
        call_command("load_sample", stdout=StringIO())

        self.assertEqual(count, 9)
        self.assertEqual(FoundItem.objects.count(), count)
        item = FoundItem.objects.get(name="검정색 반지갑")
        self.assertEqual((item.category, item.region), ("PRH000", "LCA000"))
        self.assertEqual(item.found_place, "홍대입구역 인근")
        self.assertEqual(item.status, "보관중")
        self.assertTrue(item.image.storage.exists(item.image.name))


class SyncItemsTests(TempMediaMixin, TestCase):
    def test_without_key_does_not_call_api(self):
        out = StringIO()
        with mock.patch("items.police.requests.get") as get:
            call_command("sync_items", stdout=out)
        get.assert_not_called()
        self.assertIn("POLICE_API_KEY", out.getvalue())

    @override_settings(POLICE_API_KEY="abc%2Bdef")
    def test_with_key_stores_new_items(self):
        listing = OK.replace("<clrNm/>", "<fdYmd>2026-12-01</fdYmd>")

        def fake_get(url, params, timeout):
            self.assertEqual(params["serviceKey"], "abc+def")
            wanted = params.get("PRDT_CL_CD_01") == "PRH000" and params["N_FD_LCT_CD"] == "LCA000"
            is_detail = "ATC_ID" in params
            empty = "<response><header><resultCode>00</resultCode></header></response>"
            body = listing if wanted and not is_detail else empty
            return mock.Mock(content=body.encode())

        with mock.patch("items.police.requests.get", side_effect=fake_get):
            call_command("sync_items", stdout=StringIO())

        item = FoundItem.objects.get()
        self.assertEqual((item.atc_id, item.category, item.region), ("F1", "PRH000", "LCA000"))
        self.assertFalse(item.image)


class FailureTests(TempMediaMixin, TestCase):
    def test_one_failing_list_call_does_not_stop_collection(self):
        class Flaky(SampleClient):
            def list_items(self, category, region, start=None, end=None):
                if (category, region) == ("PRH000", "LCA000"):
                    raise PoliceApiError("timeout")
                return super().list_items(category, region)

        with self.assertLogs("items.ingest", "WARNING"):
            created = collect(Flaky())
        # 9 samples, 2 of them in the failing pair.
        self.assertEqual(len(created), 7)

    @override_settings(POLICE_API_KEY="k")
    def test_every_list_call_failing_is_an_error(self):
        with mock.patch("items.police.requests.get", side_effect=requests.ConnectionError()):
            with self.assertLogs("items.ingest", "WARNING"):
                with self.assertRaises(CommandError):
                    call_command("sync_items", stdout=StringIO())

    def test_failed_photo_is_retried_on_the_next_run(self):
        class NoPhotos(SampleClient):
            def get_image(self, name):
                raise PoliceApiError("timeout")

        with self.assertLogs("items.ingest", "WARNING"):
            self.assertEqual(collect(NoPhotos()), [])
        self.assertEqual(FoundItem.objects.count(), 0)

        self.assertEqual(len(collect(SampleClient())), 9)
        self.assertFalse(FoundItem.objects.filter(embedding=None).exists())
