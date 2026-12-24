import logging

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from items.codes import CATEGORIES, REGIONS
from items.ingest import apply_detail
from items.models import FoundItem
from items.police import PoliceApiError, PoliceClient
from matching.embedder import embed
from matching.similarity import best_similarities, to_blob

from .models import Alert
from .serializers import (
    AlertSerializer,
    ItemDetailSerializer,
    ItemSerializer,
    SearchSerializer,
)

logger = logging.getLogger(__name__)

MAX_RESULTS = 20


def as_list(codes):
    return [{"code": code, "name": name} for code, name in codes.items()]


class CodesView(APIView):
    def get(self, request):
        return Response({"categories": as_list(CATEGORIES), "regions": as_list(REGIONS)})


def read_form(request, serializer_class):
    """Validate a multipart upload and return the cleaned data."""
    # Larger requests would be dropped by the in-memory upload handler.
    if int(request.META.get("CONTENT_LENGTH") or 0) > settings.FILE_UPLOAD_MAX_MEMORY_SIZE:
        raise ValidationError({"photos": "사진 용량이 너무 큽니다."})
    data = {key: value for key, value in request.data.items() if key != "photos"}
    if "photos" in request.FILES:
        data["photos"] = request.FILES.getlist("photos")
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def search(vectors, lost_date, category, region):
    """Return up to MAX_RESULTS (item, similarity) pairs, most similar first."""
    candidates = FoundItem.objects.filter(
        category=category, found_date__gte=lost_date, embedding__isnull=False
    )
    if region:
        candidates = candidates.filter(region=region)
    rows = list(candidates.values_list("id", "embedding"))
    if not rows:
        return []
    ids, blobs = zip(*rows)
    scores = best_similarities(vectors, blobs)
    order = scores.argsort()[::-1][:MAX_RESULTS]
    items = FoundItem.objects.in_bulk([ids[i] for i in order])
    return [(items[ids[i]], min(float(scores[i]), 1.0)) for i in order]


class SearchView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        form = read_form(request, SearchSerializer)
        vectors = [embed(photo) for photo in form["photos"]]
        found = search(vectors, form["lost_date"], form["category"], form["region"])
        context = {"request": request}
        results = [
            {**ItemSerializer(item, context=context).data, "similarity": round(score, 4)}
            for item, score in found
        ]
        return Response({"count": len(results), "results": results})


class AlertView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        form = read_form(request, AlertSerializer)
        alert = Alert.objects.create(
            embedding=to_blob([embed(photo) for photo in form["photos"]]),
            lost_date=form["lost_date"],
            category=form["category"],
            region=form["region"],
            email=form["email"],
        )
        expires_at = timezone.localtime(alert.expires_at).isoformat(timespec="seconds")
        return Response(
            {"email": alert.email, "expires_at": expires_at}, status=status.HTTP_201_CREATED
        )


class AlertCancelView(APIView):
    def delete(self, request, token):
        deleted, _ = Alert.objects.filter(token=token, expires_at__gt=timezone.now()).delete()
        if not deleted:
            raise NotFound("이미 해지되었거나 없는 알림입니다.")
        return Response(status=status.HTTP_204_NO_CONTENT)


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
