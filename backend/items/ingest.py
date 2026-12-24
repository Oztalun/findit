"""Turns API records into FoundItem rows."""

import io
import logging
import re
from datetime import date

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

from matching.embedder import embed
from matching.similarity import to_blob

from .models import FoundItem
from .police import PoliceApiError

logger = logging.getLogger(__name__)

ATC_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,32}")

# Model field -> detail response field.
DETAIL_FIELDS = {
    "found_place": "fdPlace",
    "org_name": "orgNm",
    "tel": "tel",
    "status": "csteSteNm",
    "place": "depPlace",
}


def apply_detail(item, detail):
    """Copy non-empty detail values onto the item."""
    for field, key in DETAIL_FIELDS.items():
        if detail.get(key):
            max_length = FoundItem._meta.get_field(field).max_length
            setattr(item, field, detail[key][:max_length])


def to_jpeg(data):
    with Image.open(io.BytesIO(data)) as image:
        buffer = io.BytesIO()
        ImageOps.exif_transpose(image).convert("RGB").save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def ingest_record(client, record, category, region):
    """Store one list record. Returns the new FoundItem, or None if skipped."""
    atc_id = record.get("atcId", "")
    try:
        if not ATC_ID_PATTERN.fullmatch(atc_id):
            raise ValueError("atcId")
        fd_sn = int(record.get("fdSn", ""))
        found_date = date.fromisoformat(record.get("fdYmd", ""))
    except ValueError:
        logger.warning("Skipping record with invalid id or date: %r", atc_id)
        return None
    if FoundItem.objects.filter(atc_id=atc_id, fd_sn=fd_sn).exists():
        return None

    item = FoundItem(
        atc_id=atc_id,
        fd_sn=fd_sn,
        name=record.get("fdPrdtNm", "")[:200],
        color=record.get("clrNm", "")[:50],
        category=category,
        region=region,
        found_date=found_date,
        place=record.get("depPlace", "")[:200],
    )
    try:
        apply_detail(item, client.get_detail(atc_id, fd_sn))
    except PoliceApiError as error:
        logger.warning("Detail lookup failed for %s-%s: %s", atc_id, fd_sn, error)

    source = record.get("fdFilePathImg", "")
    if source and "no_img" not in source:  # the API's "no photo" placeholder
        item.image_url = source if source.startswith("http") else ""
        try:
            photo = to_jpeg(client.get_image(source))
        except (PoliceApiError, OSError, Image.DecompressionBombError) as error:
            logger.warning("No photo for %s-%s: %s", atc_id, fd_sn, error)
        else:
            with Image.open(io.BytesIO(photo)) as image:
                item.embedding = to_blob(embed(image))
            item.image.save(f"{atc_id}_{fd_sn}.jpg", ContentFile(photo), save=False)
    item.save()
    return item


def collect(client, start=None, end=None):
    """Fetch every category/region pair and return the newly stored items."""
    from .codes import CATEGORIES, REGIONS

    created = []
    for category in CATEGORIES:
        for region in REGIONS:
            for record in client.list_items(category, region, start, end):
                item = ingest_record(client, record, category, region)
                if item:
                    created.append(item)
    return created
