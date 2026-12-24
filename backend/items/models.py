from django.db import models


class FoundItem(models.Model):
    atc_id = models.CharField(max_length=32)
    fd_sn = models.PositiveIntegerField()
    name = models.CharField(max_length=200, blank=True)
    color = models.CharField(max_length=50, blank=True)
    category = models.CharField(max_length=6)
    region = models.CharField(max_length=6)
    found_date = models.DateField()
    place = models.CharField(max_length=200, blank=True)
    found_place = models.CharField(max_length=200, blank=True)
    org_name = models.CharField(max_length=200, blank=True)
    tel = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=50, blank=True)
    image_url = models.URLField(max_length=500, blank=True)  # source URL
    image = models.FileField(upload_to="items", blank=True)  # local copy
    embedding = models.BinaryField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["atc_id", "fd_sn"], name="unique_found_item")
        ]
        indexes = [models.Index(fields=["category", "region", "found_date"])]

    def __str__(self):
        return f"{self.atc_id}-{self.fd_sn} {self.name}"
