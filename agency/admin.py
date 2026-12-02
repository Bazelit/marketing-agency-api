"""Административная панель приложения agency."""

from django.contrib import admin
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from import_export.forms import ExportForm
from simple_history.admin import SimpleHistoryAdmin

from .models import Campaign, Channel, Service
from .resources import ServiceResource


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    """Администрирование рекламных каналов."""


@admin.register(Service)
class ServiceAdmin(ExportMixin, SimpleHistoryAdmin):
    """Администрирование услуг с историей изменений и выгрузкой в Excel."""

    resource_classes = [ServiceResource]
    formats = [XLSX]
    export_form_class = ExportForm

    def get_export_queryset(self, request):
        """Выбираем для выгрузки только неархивные услуги."""
        return super().get_export_queryset(request).select_related("channel").filter(
            archived=False
        )


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    """Администрирование рекламных кампаний."""
