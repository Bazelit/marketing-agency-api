"""Ресурс экспорта каталога услуг в Excel (XLSX)."""

from import_export import fields, resources

from .models import Service


class ServiceResource(resources.ModelResource):
    """Выгрузка активных услуг каталога в формат XLSX."""

    id = fields.Field(attribute="id", column_name="ID")
    name = fields.Field(attribute="name", column_name="Название услуги")
    channel = fields.Field(attribute="channel", column_name="Рекламный канал")
    fee = fields.Field(attribute="fee", column_name="Стоимость услуги")
    international = fields.Field(attribute="international", column_name="Международная")
    min_days = fields.Field(attribute="min_days", column_name="Мин. дней")

    class Meta:
        model = Service
        fields = ("id", "name", "channel", "fee", "international", "min_days")
        export_order = ("id", "name", "channel", "fee", "international", "min_days")

    def dehydrate_channel(self, service):
        """Выводит название рекламного канала вместо числового ID."""
        return service.channel.name

    def dehydrate_international(self, service):
        """Переводит логическое поле в понятный текст."""
        return "Да" if service.international else "Нет"
