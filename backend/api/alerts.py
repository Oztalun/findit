"""Matching new found items against alerts and mailing the results."""

import logging

import numpy as np
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone

from matching.similarity import best_similarities

from .models import Alert, AlertNotification

logger = logging.getLogger(__name__)


def purge_expired():
    """Delete expired alerts together with their vectors and e-mail addresses."""
    Alert.objects.filter(expires_at__lte=timezone.now()).delete()


def notify(item):
    """Queue a notification for every alert the new item matches, then send."""
    if item.embedding is None:
        return
    blob = bytes(item.embedding)
    dimensions = len(blob) // np.float32().itemsize
    alerts = Alert.objects.filter(
        Q(region="") | Q(region=item.region),
        category=item.category,
        lost_date__lte=item.found_date,
        expires_at__gt=timezone.now(),
    )
    for alert in alerts:
        queries = np.frombuffer(bytes(alert.embedding), dtype=np.float32).reshape(-1, dimensions)
        if best_similarities(queries, [blob])[0] >= settings.ALERT_SIMILARITY_THRESHOLD:
            AlertNotification.objects.get_or_create(alert=alert, found_item=item)
    send_pending()


def send_pending():
    """Send unsent notifications. A failed mail stays queued for the next call."""
    pending = AlertNotification.objects.filter(
        sent_at=None, alert__expires_at__gt=timezone.now()
    ).select_related("alert", "found_item")
    for notification in pending:
        item, alert = notification.found_item, notification.alert
        body = (
            "등록하신 사진과 비슷한 습득물이 새로 등록되었습니다. 본인 물건인지 직접 확인해 주세요.\n\n"
            f"물품명: {item.name}\n습득일: {item.found_date}\n보관장소: {item.place}\n\n"
            f"상세 보기: {settings.FRONTEND_URL}/items/{item.atc_id}/{item.fd_sn}\n"
            f"알림 해지: {settings.FRONTEND_URL}/alerts/cancel/{alert.token}\n"
        )
        try:
            send_mail("[findit] 비슷한 습득물이 등록되었습니다", body, None, [alert.email])
        except OSError as error:  # includes smtplib.SMTPException
            logger.warning("Alert mail %s failed: %s", notification.pk, type(error).__name__)
            continue
        notification.sent_at = timezone.now()
        notification.save(update_fields=["sent_at"])
