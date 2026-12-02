"""Сериализаторы для API маркетингового агентства."""

from rest_framework import serializers

from .models import Campaign, Service


class ServiceSerializer(serializers.ModelSerializer):
    """Сериализатор услуги каталога."""

    channel_name = serializers.ReadOnlyField(source="channel.name")

    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "channel",
            "channel_name",
            "fee",
            "international",
            "archived",
            "min_days",
        ]


class CampaignSerializer(serializers.ModelSerializer):
    """Сериализатор рекламной кампании пользователя."""

    service_name = serializers.ReadOnlyField(source="service.name")
    owner = serializers.ReadOnlyField(source="owner.username")

    class Meta:
        model = Campaign
        fields = [
            "id",
            "service",
            "service_name",
            "owner",
            "starts_on",
            "ends_on",
        ]
        read_only_fields = ["owner"]

    def validate(self, attrs):
        if attrs["ends_on"] < attrs["starts_on"]:
            raise serializers.ValidationError(
                {"ends_on": "Дата окончания не может быть раньше даты начала."}
            )
        return attrs
