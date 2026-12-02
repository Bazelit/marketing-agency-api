"""Маршруты API приложения agency."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CampaignViewSet, ServiceViewSet

router = DefaultRouter()
router.register("services", ServiceViewSet, basename="service")
router.register("campaigns", CampaignViewSet, basename="campaign")

urlpatterns = [
    path("", include(router.urls)),
]
