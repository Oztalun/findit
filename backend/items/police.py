"""Client and XML parser for the police found-item API (data.go.kr 15058696).

Parameter and field names follow the public API description page. The operation
paths and the response envelope have NOT been verified with a real service key.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests

BASE_URL = "https://apis.data.go.kr/1320000/LosfundInfoInqireService"
LIST_OPERATION = "getLosfundInfoAccToClAreaPd"
DETAIL_OPERATION = "getLosfundDetailInfo"
PAGE_SIZE = 100
MAX_IMAGE_BYTES = 10 * 1024 * 1024
TIMEOUT = 15

SAMPLE_DIR = Path(__file__).resolve().parent / "sample"


class PoliceApiError(Exception):
    """API failure. Messages must never contain the service key."""


def parse_items(xml):
    """Return the response's <item> elements as dicts of stripped strings."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as error:
        raise PoliceApiError(f"XML을 해석할 수 없습니다: {error}") from None
    if root.findtext(".//resultCode") != "00":
        message = (
            root.findtext(".//returnAuthMsg")
            or root.findtext(".//resultMsg")
            or root.findtext(".//resultMag")
            or "알 수 없는 오류"
        )
        raise PoliceApiError(f"API 오류 응답: {message}")
    return [
        {field.tag: (field.text or "").strip() for field in item}
        for item in root.iter("item")
    ]


class PoliceClient:
    def __init__(self, service_key):
        # data.go.kr issues URL-encoded and decoded keys; requests encodes once.
        self.service_key = unquote(service_key)

    def _call(self, operation, **params):
        params["serviceKey"] = self.service_key
        try:
            response = requests.get(f"{BASE_URL}/{operation}", params=params, timeout=TIMEOUT)
            response.raise_for_status()
        except requests.RequestException as error:
            # str(error) includes the request URL and therefore the key.
            raise PoliceApiError(f"{operation} 호출 실패: {type(error).__name__}") from None
        return parse_items(response.content)

    def list_items(self, category, region, start, end):
        page = 1
        while True:
            items = self._call(
                LIST_OPERATION,
                PRDT_CL_CD_01=category,
                N_FD_LCT_CD=region,
                START_YMD=start.strftime("%Y%m%d"),
                END_YMD=end.strftime("%Y%m%d"),
                pageNo=page,
                numOfRows=PAGE_SIZE,
            )
            yield from items
            if len(items) < PAGE_SIZE:
                return
            page += 1

    def get_detail(self, atc_id, fd_sn):
        items = self._call(DETAIL_OPERATION, ATC_ID=atc_id, FD_SN=fd_sn)
        return items[0] if items else {}

    def get_image(self, url):
        if urlsplit(url).scheme not in ("http", "https"):
            raise PoliceApiError("지원하지 않는 사진 주소입니다.")
        try:
            with requests.get(url, timeout=TIMEOUT, stream=True) as response:
                response.raise_for_status()
                data = response.raw.read(MAX_IMAGE_BYTES + 1, decode_content=True)
        except (requests.RequestException, OSError) as error:
            raise PoliceApiError(f"사진 내려받기 실패: {type(error).__name__}") from None
        if len(data) > MAX_IMAGE_BYTES:
            raise PoliceApiError("사진이 너무 큽니다.")
        return data


class SampleClient:
    """Same interface as PoliceClient, backed by the files in items/sample."""

    def list_items(self, category, region, start=None, end=None):
        path = SAMPLE_DIR / f"list_{category}_{region}.xml"
        return parse_items(path.read_bytes()) if path.exists() else []

    def get_detail(self, atc_id, fd_sn):
        for item in parse_items((SAMPLE_DIR / "details.xml").read_bytes()):
            if item["atcId"] == atc_id and item["fdSn"] == str(fd_sn):
                return item
        return {}

    def get_image(self, name):
        return (SAMPLE_DIR / "photos" / Path(name).name).read_bytes()
