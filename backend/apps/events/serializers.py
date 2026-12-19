from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Category, Event

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name")


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug")


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("id", "email", "password", "first_name", "last_name")
        read_only_fields = ("id",)

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class EventSerializer(serializers.ModelSerializer):
    category_details = CategorySerializer(source="category", read_only=True)
    organizer_details = UserSummarySerializer(source="organizer", read_only=True)
    attendees = UserSummarySerializer(many=True, read_only=True)
    registered_attendees = serializers.IntegerField(read_only=True)
    organizer = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Event
        fields = (
            "id",
            "title",
            "description",
            "category",
            "category_details",
            "organizer",
            "organizer_details",
            "starts_at",
            "location",
            "price",
            "max_capacity",
            "attendees",
            "registered_attendees",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at", "attendees")

    def validate(self, attrs):
        capacity = attrs.get("max_capacity", getattr(self.instance, "max_capacity", None))
        if self.instance and capacity is not None:
            current_attendees = self.instance.attendees.count()
            if capacity < current_attendees:
                raise serializers.ValidationError(
                    {"max_capacity": "Capacity cannot be lower than registered attendees."}
                )
        return attrs
