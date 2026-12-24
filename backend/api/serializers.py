from rest_framework import serializers

from items.codes import CATEGORIES, REGIONS
from items.models import FoundItem


class ItemSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = FoundItem
        fields = [
            "atc_id", "fd_sn", "name", "color", "category",
            "found_date", "place", "image_url",
        ]

    def get_image_url(self, item):
        if not item.image:
            return ""
        return self.context["request"].build_absolute_uri(item.image.url)


class ItemDetailSerializer(ItemSerializer):
    category_name = serializers.SerializerMethodField()
    region_name = serializers.SerializerMethodField()

    class Meta(ItemSerializer.Meta):
        fields = ItemSerializer.Meta.fields + [
            "category_name", "found_place", "org_name", "tel", "status",
            "region", "region_name",
        ]

    def get_category_name(self, item):
        return CATEGORIES.get(item.category, "")

    def get_region_name(self, item):
        return REGIONS.get(item.region, "")
