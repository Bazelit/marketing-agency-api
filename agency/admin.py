"""Административная панель приложения agency."""

from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Campaign, Channel, Service


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    """Администрирование рекламных каналов."""


@admin.register(Service)
class ServiceAdmin(SimpleHistoryAdmin):
    """Администрирование услуг с историей изменений."""


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    """Администрирование рекламных кампаний."""
