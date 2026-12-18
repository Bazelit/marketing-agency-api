"""Модели маркетингового агентства."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from simple_history.models import HistoricalRecords


class Channel(models.Model):
    """Рекламный канал."""

    name = models.CharField("Название канала", max_length=120, unique=True)

    class Meta:
        verbose_name = "Рекламный канал"
        verbose_name_plural = "Рекламные каналы"
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class Service(models.Model):
    """Услуга агентства."""

    name = models.CharField("Название услуги", max_length=200)
    channel = models.ForeignKey(
        Channel,
        on_delete=models.PROTECT,
        related_name="services",
        verbose_name="Рекламный канал",
    )
    fee = models.DecimalField("Стоимость услуги", max_digits=10, decimal_places=2)
    international = models.BooleanField("Международная услуга", default=False)
    archived = models.BooleanField("В архиве", default=False)
    min_days = models.PositiveIntegerField("Минимальная длительность (дн.)", default=1)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"
        ordering = ["name", "id"]

    def __str__(self):
        return f"{self.name} ({self.channel.name})"


class Campaign(models.Model):
    """Рекламная кампания клиента."""

    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name="campaigns",
        verbose_name="Услуга",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="campaigns",
        verbose_name="Клиент",
    )
    starts_on = models.DateField("Дата начала")
    ends_on = models.DateField("Дата окончания")

    class Meta:
        verbose_name = "Рекламная кампания"
        verbose_name_plural = "Рекламные кампании"
        ordering = ["-starts_on", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_on__gte=models.F("starts_on")),
                name="campaign_ends_on_gte_starts_on",
            ),
        ]

    def clean(self):
        super().clean()
        if self.starts_on and self.ends_on and self.ends_on < self.starts_on:
            raise ValidationError(
                {"ends_on": "Дата окончания не может быть раньше даты начала."}
            )

    def __str__(self):
        return f"Кампания #{self.pk}: {self.service.name} ({self.starts_on} — {self.ends_on})"
