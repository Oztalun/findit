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

    source = record.get("fdFilePathImg", "")
    if "no_img" in source:  # the API's "no photo" placeholder
        source = ""
    photo = None
    if source:
        try:
            photo = to_jpeg(client.get_image(source))
        except (PoliceApiError, OSError, Image.DecompressionBombError) as error:
            # Not stored, so the next run tries this item again.
            logger.warning("Skipping %s-%s, photo failed: %s", atc_id, fd_sn, error)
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
        image_url=source if source.startswith("http") else "",
    )
    try:
        apply_detail(item, client.get_detail(atc_id, fd_sn))
    except PoliceApiError as error:
        logger.warning("Detail lookup failed for %s-%s: %s", atc_id, fd_sn, error)
    if photo:
        with Image.open(io.BytesIO(photo)) as image:
            item.embedding = to_blob(embed(image))
        item.image.save(f"{atc_id}_{fd_sn}.jpg", ContentFile(photo), save=False)
    item.save()
    return item


def collect(client, start=None, end=None, on_new=None):
    """Fetch every category/region pair and return the newly stored items.

    on_new is called for each item right after it is stored, so a later failure
    cannot lose it. A failing pair is logged and skipped. Raises only if every
    pair failed.
    """
    from .codes import CATEGORIES, REGIONS

    created = []
    failures = []
    for category in CATEGORIES:
        for region in REGIONS:
            try:
                for record in client.list_items(category, region, start, end):
                    item = ingest_record(client, record, category, region)
                    if item:
                        created.append(item)
                        if on_new:
                            on_new(item)
            except PoliceApiError as error:
                logger.warning("List failed for %s/%s: %s", category, region, error)
                failures.append(error)
    if len(failures) == len(CATEGORIES) * len(REGIONS):
        raise failures[-1]
    return created
