"""Сериализаторы для API маркетингового агентства."""

from rest_framework import serializers

from .models import Service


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
