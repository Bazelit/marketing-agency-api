"""Конфигурация приложения agency."""

from django.apps import AppConfig


class AgencyConfig(AppConfig):
    """Настройка приложения маркетингового агентства."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "agency"
    verbose_name = "Маркетинговое агентство"
