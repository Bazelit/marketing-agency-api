"""Настройка админ-панели под задачи сотрудника агентства."""

from django.contrib import admin
from django.db.models import Count
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from import_export.forms import ExportForm
from simple_history.admin import SimpleHistoryAdmin

from .models import Campaign, Channel, Service
from .resources import ServiceResource


class CampaignInline(admin.TabularInline):
    """Просмотр и добавление кампаний прямо на странице услуги."""

    model = Campaign
    extra = 0
    fields = ("owner", "starts_on", "ends_on")


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    """Администрирование рекламных каналов."""

    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Service)
class ServiceAdmin(ExportMixin, SimpleHistoryAdmin):
    """Администрирование услуг: 5 сценариев сотрудника + история и экспорт XLSX."""

    resource_classes = [ServiceResource]
    formats = [XLSX]
    export_form_class = ExportForm

    list_display = (
        "id",
        "name",
        "channel",
        "fee",
        "min_days",
        "international",
        "archived",
        "campaigns_count",
    )
    search_fields = ("name", "channel__name")
    list_filter = ("channel", "international", "archived")
    fieldsets = (
        ("Основное", {"fields": ("name", "channel")}),
        ("Условия и стоимость", {"fields": ("fee", "min_days", "international")}),
        ("Статус", {"fields": ("archived",)}),
    )
    inlines = (CampaignInline,)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("channel")
            .annotate(campaigns_total=Count("campaigns"))
        )

    @admin.display(description="Кампаний", ordering="campaigns_total")
    def campaigns_count(self, obj):
        """Количество рекламных кампаний по услуге."""
        return obj.campaigns_total

    def get_export_queryset(self, request):
        """Выбираем для выгрузки только неархивные услуги."""
        return super().get_export_queryset(request).filter(archived=False)


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    """Администрирование рекламных кампаний клиентов."""

    list_display = ("id", "service", "owner", "starts_on", "ends_on")
    search_fields = ("service__name", "owner__username")
    list_filter = ("service__channel", "starts_on")
