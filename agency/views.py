"""Представления (ViewSets) для API маркетингового агентства."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, viewsets

from .filters import ServiceFilter
from .models import Campaign, Service
from .serializers import CampaignSerializer, ServiceSerializer


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Каталог услуг агентства (доступен всем на чтение без входа)."""

    queryset = Service.objects.select_related("channel").order_by("name", "id")
    serializer_class = ServiceSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_class = ServiceFilter
    search_fields = ["name"]


class CampaignViewSet(viewsets.ModelViewSet):
    """Личные рекламные кампании текущего пользователя."""

    serializer_class = CampaignSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        return (
            Campaign.objects.filter(owner=self.request.user)
            .select_related("service")
            .order_by("-starts_on", "id")
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
