from django.contrib.gis.geos import Point
from django.utils import timezone
from rest_framework import serializers

from .models import Vehicle, VehiclePhoto

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

CAR_ONLY_TEXT_FIELDS = ("transmission", "fuel_type")
CAR_ONLY_NUMBER_FIELDS = ("seats", "insurance_expiry", "min_fuel_percent")

# Changing any of these on an approved vehicle sends it back to staff review.
MODERATED_FIELDS = (
    "title",
    "brand",
    "model_name",
    "year",
    "description",
    "address",
)


class VehiclePhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehiclePhoto
        fields = ("id", "image", "position")
        read_only_fields = fields


class PhotoUploadSerializer(serializers.Serializer):
    image = serializers.ImageField()

    def validate_image(self, value):
        if value.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("File is too large (max 5 MB).")
        image_format = getattr(getattr(value, "image", None), "format", None)
        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise serializers.ValidationError(
                "Only JPEG, PNG or WebP images are allowed."
            )
        return value


class DistanceMixin(serializers.Serializer):
    distance_m = serializers.SerializerMethodField()

    def get_distance_m(self, obj):
        # "distance" is annotated only when the request includes lat and lng.
        distance = getattr(obj, "distance", None)
        return round(distance.m) if distance is not None else None


class VehicleSerializer(DistanceMixin, serializers.ModelSerializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)
    photos = VehiclePhotoSerializer(many=True, read_only=True)
    owner_first_name = serializers.CharField(
        source="owner.first_name", read_only=True
    )
    location_locked = serializers.SerializerMethodField()

    class Meta:
        model = Vehicle
        fields = (
            "id",
            "kind",
            "title",
            "brand",
            "model_name",
            "year",
            "description",
            "transmission",
            "fuel_type",
            "seats",
            "insurance_expiry",
            "price_per_hour",
            "price_per_day",
            "deposit",
            "daily_km_limit",
            "min_fuel_percent",
            "latitude",
            "longitude",
            "address",
            "pickup_radius_m",
            "location_locked",
            "is_active",
            "approval_status",
            "rejection_reason",
            "photos",
            "owner_first_name",
            "distance_m",
        )
        read_only_fields = ("id", "approval_status", "rejection_reason", "pickup_radius_m")

    def get_location_locked(self, obj):
        # Only the owner needs to know; the public API always reports False.
        request = self.context.get("request")
        if request is None or request.user != obj.owner:
            return False
        return self._has_open_bookings(obj)

    @staticmethod
    def _has_open_bookings(instance):
        from apps.bookings.models import Booking

        return Booking.objects.filter(
            vehicle=instance, status__in=["confirmed", "active"]
        ).exists()

    def validate(self, attrs):
        instance = self.instance

        def value(name):
            if name in attrs:
                return attrs[name]
            return getattr(instance, name, None) if instance else None

        kind = value("kind")
        if instance and kind != instance.kind:
            raise serializers.ValidationError(
                {"kind": "Vehicle type cannot be changed."}
            )

        errors = {}
        if kind == Vehicle.Kind.CAR:
            for name in ("transmission", "fuel_type", "seats"):
                if not value(name):
                    errors[name] = "This field is required for cars."
            expiry = value("insurance_expiry")
            if not expiry:
                errors["insurance_expiry"] = (
                    "Insurance expiry date is required for cars."
                )
            elif (
                instance is None or "insurance_expiry" in attrs
            ) and expiry < timezone.localdate():
                # A stored (old) date only matters when the owner sets a new one.
                errors["insurance_expiry"] = "The insurance has expired."
        else:
            # Bicycles have no car-only details.
            for name in CAR_ONLY_TEXT_FIELDS:
                attrs[name] = ""
            for name in CAR_ONLY_NUMBER_FIELDS:
                attrs[name] = None

        hourly = value("price_per_hour")
        daily = value("price_per_day")
        if hourly and daily and daily > hourly * 24:
            errors["price_per_day"] = (
                "The daily price cannot exceed 24 times the hourly price."
            )

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        latitude = validated_data.pop("latitude")
        longitude = validated_data.pop("longitude")
        validated_data["location"] = Point(longitude, latitude, srid=4326)
        return Vehicle.objects.create(**validated_data)

    def update(self, instance, validated_data):
        latitude = validated_data.pop("latitude", None)
        longitude = validated_data.pop("longitude", None)
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                {"latitude": "Send latitude and longitude together."}
            )

        moved = False
        if latitude is not None:
            moved = (
                abs(latitude - instance.latitude) > 1e-6
                or abs(longitude - instance.longitude) > 1e-6
            )
            if moved and self._has_open_bookings(instance):
                raise serializers.ValidationError(
                    {
                        "latitude": "The location cannot change while the vehicle "
                        "has upcoming or active bookings."
                    }
                )
            if moved:
                instance.location = Point(longitude, latitude, srid=4326)

        changed = [
            name
            for name, new_value in validated_data.items()
            if name != "is_active" and getattr(instance, name) != new_value
        ]
        status = instance.approval_status
        Status = Vehicle.ApprovalStatus
        resubmit = status == Status.REJECTED and (moved or bool(changed))
        re_review = status == Status.APPROVED and (
            moved or any(name in MODERATED_FIELDS for name in changed)
        )
        if resubmit or re_review:
            validated_data["approval_status"] = Status.PENDING
            validated_data["rejection_reason"] = ""

        return super().update(instance, validated_data)


class VehicleListSerializer(DistanceMixin, serializers.ModelSerializer):
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    cover = serializers.SerializerMethodField()
    rating_avg = serializers.SerializerMethodField()
    rating_count = serializers.SerializerMethodField()
    availability = serializers.SerializerMethodField()

    class Meta:
        model = Vehicle
        fields = (
            "id",
            "kind",
            "title",
            "brand",
            "model_name",
            "price_per_hour",
            "price_per_day",
            "latitude",
            "longitude",
            "address",
            "cover",
            "rating_avg",
            "rating_count",
            "availability",
            "distance_m",
        )
        read_only_fields = fields

    def get_cover(self, obj):
        photos = list(obj.photos.all())
        if not photos:
            return None
        url = photos[0].image.url
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url

    def get_rating_avg(self, obj):
        value = getattr(obj, "rating_avg", None)
        return round(value, 1) if value is not None else None

    def get_rating_count(self, obj):
        return getattr(obj, "rating_count", 0) or 0

    def get_availability(self, obj):
        # The view computes this for the whole page with one query.
        default = {
            "state": "available",
            "busy_until": None,
            "free_by": None,
            "overdue": False,
        }
        return self.context.get("availability", {}).get(obj.pk, default)
