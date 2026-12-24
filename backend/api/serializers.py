from django.utils import timezone
from PIL import Image, ImageOps
from rest_framework import serializers

from items.codes import CATEGORIES, REGIONS
from items.models import FoundItem


MAX_PHOTOS = 3
MAX_PHOTO_BYTES = 10 * 1024 * 1024
PHOTO_FORMATS = {"JPEG", "MPO", "PNG", "WEBP"}  # MPO: multi-picture JPEG from phones


def decode_photo(upload):
    """Return the upload as an upright PIL image."""
    if upload.size > MAX_PHOTO_BYTES:
        raise serializers.ValidationError("사진은 한 장당 10MB 이하여야 합니다.")
    try:
        with Image.open(upload) as image:
            if image.format not in PHOTO_FORMATS:
                raise serializers.ValidationError("JPEG, PNG, WEBP 사진만 올릴 수 있습니다.")
            return ImageOps.exif_transpose(image).convert("RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise serializers.ValidationError("사진 파일을 읽을 수 없습니다.") from None


def messages(text):
    """Use one message for a missing, empty or malformed field."""
    return dict.fromkeys(["required", "null", "invalid", "invalid_choice", "blank", "empty"], text)


class SearchSerializer(serializers.Serializer):
    photos = serializers.ListField(
        child=serializers.FileField(error_messages=messages("사진 파일을 올려 주세요.")),
        max_length=MAX_PHOTOS,
        allow_empty=False,
        error_messages={
            **messages("사진을 1장 이상 올려 주세요."),
            "max_length": "사진은 최대 3장까지 올릴 수 있습니다.",
        },
    )
    lost_date = serializers.DateField(error_messages=messages("분실일을 YYYY-MM-DD 형식으로 입력해 주세요."))
    category = serializers.ChoiceField(list(CATEGORIES), error_messages=messages("분류를 선택해 주세요."))
    region = serializers.ChoiceField(
        list(REGIONS), required=False, allow_blank=True, default="",
        error_messages=messages("지역 코드가 올바르지 않습니다."),
    )

    def validate_photos(self, uploads):
        return [decode_photo(upload) for upload in uploads]

    def validate_lost_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("분실일은 오늘 이후일 수 없습니다.")
        return value


class AlertSerializer(SearchSerializer):
    email = serializers.EmailField(error_messages=messages("이메일 주소를 올바르게 입력해 주세요."))
    consent = serializers.BooleanField(error_messages=messages("이메일 수집·이용에 동의해 주세요."))

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError("이메일 수집·이용에 동의해 주세요.")
        return value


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
