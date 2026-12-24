import secrets
from datetime import timedelta

from django.db import models
from django.utils import timezone

from items.models import FoundItem

ALERT_DAYS = 30


def new_token():
    return secrets.token_urlsafe(32)


def default_expiry():
    return timezone.now() + timedelta(days=ALERT_DAYS)


class Alert(models.Model):
    embedding = models.BinaryField()  # one vector per uploaded photo; photos are not kept
    lost_date = models.DateField()
    region = models.CharField(max_length=6, blank=True)  # blank: any region
    category = models.CharField(max_length=6)
    email = models.EmailField()
    token = models.CharField(max_length=64, unique=True, default=new_token)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_expiry)


class AlertNotification(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE)
    found_item = models.ForeignKey(FoundItem, on_delete=models.CASCADE)
    sent_at = models.DateTimeField(null=True)  # null until the mail has gone out

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["alert", "found_item"], name="unique_notification")
        ]
