"""Представления (ViewSets) для API маркетингового агентства."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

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

    @action(methods=["GET"], detail=False)
    def international(self, request):
        """Услуги для международных кампаний."""
        queryset = self.filter_queryset(self.get_queryset().filter(international=True))
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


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
