import logging

from django.conf import settings
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from items.codes import CATEGORIES, REGIONS
from items.ingest import apply_detail
from items.models import FoundItem
from items.police import PoliceApiError, PoliceClient

from .serializers import ItemDetailSerializer

logger = logging.getLogger(__name__)


def as_list(codes):
    return [{"code": code, "name": name} for code, name in codes.items()]


class CodesView(APIView):
    def get(self, request):
        return Response({"categories": as_list(CATEGORIES), "regions": as_list(REGIONS)})


class ItemDetailView(APIView):
    def get(self, request, atc_id, fd_sn):
        item = FoundItem.objects.filter(atc_id=atc_id, fd_sn=fd_sn).first()
        if item is None:
            raise NotFound("습득물을 찾을 수 없습니다.")
        self.refresh(item)
        return Response(ItemDetailSerializer(item, context={"request": request}).data)

    def refresh(self, item):
        """Update from the live API when a key is set; keep stored values on failure."""
        if not settings.POLICE_API_KEY:
            return
        try:
            detail = PoliceClient(settings.POLICE_API_KEY).get_detail(item.atc_id, item.fd_sn)
        except PoliceApiError as error:
            logger.warning("Detail refresh failed: %s", error)
            return
        apply_detail(item, detail)
        item.save()
