"""Представления (ViewSets) для API маркетингового агентства."""

from rest_framework import viewsets

from .models import Service
from .serializers import ServiceSerializer


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Каталог услуг агентства (доступен всем на чтение без входа)."""

    queryset = Service.objects.select_related("channel").order_by("id")
    serializer_class = ServiceSerializer
