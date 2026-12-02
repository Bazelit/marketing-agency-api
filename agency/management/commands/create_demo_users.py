"""Команда создания тестовых пользователей и демо-кампаний."""

from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import BaseCommand

from agency.models import Campaign, Service

User = get_user_model()


class Command(BaseCommand):
    """Создаёт админа, сотрудника, двух клиентов и демо-кампании."""

    help = "Создать тестовых пользователей (admin, manager, anna, boris) и заполнить историю."

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@agency.local", "is_staff": True, "is_superuser": True},
        )
        if created:
            admin_user.set_password("admin123")
            admin_user.save()

        manager, created = User.objects.get_or_create(
            username="manager",
            defaults={"email": "manager@agency.local", "is_staff": True},
        )
        if created:
            manager.set_password("manager123")
            manager.save()
        agency_cts = ContentType.objects.filter(app_label="agency")
        manager.user_permissions.set(Permission.objects.filter(content_type__in=agency_cts))

        anna, created = User.objects.get_or_create(username="anna")
        if created:
            anna.set_password("anna12345")
            anna.save()

        boris, created = User.objects.get_or_create(username="boris")
        if created:
            boris.set_password("boris12345")
            boris.save()

        if Service.objects.exists():
            call_command("populate_history", auto=True)

        if Service.objects.exists() and not Campaign.objects.exists():
            service_7 = Service.objects.filter(pk=7).first() or Service.objects.first()
            service_5 = Service.objects.filter(pk=5).first() or service_7
            Campaign.objects.create(
                service=service_7,
                owner=anna,
                starts_on=date(2030, 5, 1),
                ends_on=date(2030, 5, 10),
            )
            Campaign.objects.create(
                service=service_5,
                owner=boris,
                starts_on=date(2030, 6, 1),
                ends_on=date(2030, 6, 14),
            )

        self.stdout.write(self.style.SUCCESS("Тестовые пользователи и демо-данные готовы."))
