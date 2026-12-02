"""Фильтры каталога услуг агентства."""

import django_filters

from .models import Service


class ServiceFilter(django_filters.FilterSet):
    """Пять фильтров каталога услуг по варианту 11."""

    channel = django_filters.NumberFilter(field_name="channel_id")
    fee_max = django_filters.NumberFilter(field_name="fee", lookup_expr="lte")
    international = django_filters.BooleanFilter(field_name="international")
    archived = django_filters.BooleanFilter(field_name="archived")
    min_days = django_filters.NumberFilter(field_name="min_days", lookup_expr="exact")

    class Meta:
        model = Service
        fields = ["channel", "fee_max", "international", "archived", "min_days"]
