"""Автоматические API-тесты для маркетингового агентства."""

from datetime import date
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError
from openpyxl import load_workbook
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Campaign, Channel, Service

User = get_user_model()


class CampaignAPITests(APITestCase):
    """Тесты каталога услуг, личных кампаний и валидации дат."""

    def setUp(self):
        self.anna = User.objects.create_user(username="anna", password="password123")
        self.boris = User.objects.create_user(username="boris", password="password123")
        self.channel = Channel.objects.create(name="Поисковая реклама")
        self.service = Service.objects.create(
            name="Баннерная реклама РСЯ",
            channel=self.channel,
            fee=Decimal("28000.00"),
            min_days=1,
        )

    def test_guest_reads_catalog_and_gets_404_on_missing(self):
        """Гость видит список и карточку услуги (200), неизвестный id даёт 404."""
        self.assertEqual(self.client.get("/api/services/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get(f"/api/services/{self.service.pk}/").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.get("/api/services/999999/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_create_campaign_for_authenticated_user(self):
        """1. Корректный POST вошедшего пользователя возвращает 201 и ставит owner."""
        self.client.force_authenticate(user=self.anna)
        payload = {
            "service": self.service.pk,
            "starts_on": "2030-04-02",
            "ends_on": "2030-04-02",
        }
        resp = self.client.post("/api/campaigns/", payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Campaign.objects.count(), 1)
        self.assertEqual(Campaign.objects.get().owner, self.anna)

    def test_invalid_dates_month_boundary_returns_400(self):
        """2. Переход месяца проходит (201), обратные даты дают 400 без записи в БД."""
        self.client.force_authenticate(user=self.anna)
        ok_resp = self.client.post(
            "/api/campaigns/",
            {
                "service": self.service.pk,
                "starts_on": "2030-01-31",
                "ends_on": "2030-02-01",
            },
            format="json",
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_201_CREATED)

        bad_resp = self.client.post(
            "/api/campaigns/",
            {
                "service": self.service.pk,
                "starts_on": "2030-02-01",
                "ends_on": "2030-01-31",
            },
            format="json",
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ends_on", bad_resp.data)
        self.assertEqual(Campaign.objects.count(), 1)
        self.assertEqual(Campaign.objects.get().starts_on, date(2030, 1, 31))

    def test_unauthenticated_post_rejected_with_403(self):
        """3. POST без входа отклоняется (403), база не меняется."""
        resp = self.client.post(
            "/api/campaigns/",
            {
                "service": self.service.pk,
                "starts_on": "2030-04-02",
                "ends_on": "2030-04-02",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Campaign.objects.count(), 0)

    def test_user_sees_and_deletes_only_own_campaigns(self):
        """4. В списке только свои кампании, в БД обе; удалить можно только свою."""
        c_anna = Campaign.objects.create(
            service=self.service,
            owner=self.anna,
            starts_on=date(2030, 5, 1),
            ends_on=date(2030, 5, 5),
        )
        c_boris = Campaign.objects.create(
            service=self.service,
            owner=self.boris,
            starts_on=date(2030, 6, 1),
            ends_on=date(2030, 6, 5),
        )

        self.client.force_authenticate(user=self.anna)
        list_resp = self.client.get("/api/campaigns/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_resp.data["results"]], [c_anna.pk])
        self.assertEqual(Campaign.objects.count(), 2)

        self.assertEqual(
            self.client.delete(f"/api/campaigns/{c_boris.pk}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/campaigns/{c_anna.pk}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertEqual(Campaign.objects.count(), 1)

    def test_pagination_splits_eleven_services(self):
        """При 11 услугах (включая одинаковые названия) на 1-й стр. 10, на 2-й — 1."""
        for i in range(8):
            Service.objects.create(
                name=f"Услуга {i:02d}",
                channel=self.channel,
                fee=Decimal("15000.00"),
                min_days=1,
            )
        Service.objects.create(name="Повтор", channel=self.channel, fee=Decimal("10000.00"))
        Service.objects.create(name="Повтор", channel=self.channel, fee=Decimal("12000.00"))

        p1 = self.client.get("/api/services/?page=1")
        p2 = self.client.get("/api/services/?page=2")
        self.assertEqual(p1.status_code, status.HTTP_200_OK)
        self.assertEqual(p2.status_code, status.HTTP_200_OK)
        self.assertEqual(p1.data["count"], 11)
        self.assertEqual(len(p1.data["results"]), 10)
        self.assertEqual(len(p2.data["results"]), 1)
        ids = {item["id"] for item in p1.data["results"] + p2.data["results"]}
        self.assertEqual(len(ids), 11)


class CatalogFiltersAndSearchTests(APITestCase):
    """Тесты 5 фильтров каталога, их комбинации и поиска по названию."""

    def setUp(self):
        self.ch1 = Channel.objects.create(name="Соцсети")
        self.ch2 = Channel.objects.create(name="Поиск")
        self.s1 = Service.objects.create(
            name="Международный таргет",
            channel=self.ch2,
            fee=Decimal("45000.00"),
            international=True,
            archived=False,
            min_days=7,
        )
        self.s2 = Service.objects.create(
            name="Локальная реклама",
            channel=self.ch1,
            fee=Decimal("25000.00"),
            international=False,
            archived=False,
            min_days=3,
        )
        self.s3 = Service.objects.create(
            name="Архивный баннер",
            channel=self.ch2,
            fee=Decimal("80000.00"),
            international=True,
            archived=True,
            min_days=14,
        )

    def test_five_filters_and_combo_and_empty_results(self):
        """Проверяются все 5 фильтров, комбинация двух и пустая выдача."""
        checks = [
            (f"/api/services/?channel={self.ch2.pk}", {self.s1.pk, self.s3.pk}),
            ("/api/services/?fee_max=50000", {self.s1.pk, self.s2.pk}),
            ("/api/services/?international=true", {self.s1.pk, self.s3.pk}),
            ("/api/services/?archived=false", {self.s1.pk, self.s2.pk}),
            ("/api/services/?min_days=7", {self.s1.pk}),
            (f"/api/services/?channel={self.ch2.pk}&archived=false", {self.s1.pk}),
            ("/api/services/?fee_max=1000", set()),
        ]
        for url, expected in checks:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual({x["id"] for x in resp.data["results"]}, expected)

    def test_search_by_name(self):
        """Поиск ?search=реклама находит только подходящую услугу."""
        resp = self.client.get("/api/services/?search=реклама")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual([x["id"] for x in resp.data["results"]], [self.s2.pk])

    def test_international_action(self):
        """GET /api/services/international/ возвращает только международные услуги."""
        resp = self.client.get("/api/services/international/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual({x["id"] for x in resp.data["results"]}, {self.s1.pk, self.s3.pk})

    def test_service_history_saves_old_and_new_fee(self):
        """История изменений сохраняет старое и новое значения тарифа."""
        self.s1.fee = Decimal("52000.00")
        self.s1.save()
        records = list(self.s1.history.order_by("history_date", "history_id"))
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].fee, Decimal("45000.00"))
        self.assertEqual(records[1].fee, Decimal("52000.00"))

    def test_excel_export_and_empty_export_headers(self):
        """Из админки скачивается XLSX со строками, а при пустом наборе — с заголовками."""
        admin_user = User.objects.create_superuser(
            username="admin_x", email="a@a.ru", password="password123"
        )
        self.client.force_login(admin_user)

        resp = self.client.post("/admin/agency/service/export/", {"format": "0", "resource": "0"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        rows = list(load_workbook(BytesIO(resp.content)).active.iter_rows(values_only=True))
        self.assertEqual(
            rows[0],
            ("ID", "Название услуги", "Рекламный канал", "Стоимость услуги", "Международная", "Мин. дней"),
        )
        # s1 и s2 неархивные, s3 в архиве и в выгрузку не попадает
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1][2], "Соцсети")
        self.assertEqual(rows[1][4], "Нет")

        Service.objects.update(archived=True)
        empty_resp = self.client.post(
            "/admin/agency/service/export/", {"format": "0", "resource": "0"}
        )
        empty_rows = list(
            load_workbook(BytesIO(empty_resp.content)).active.iter_rows(values_only=True)
        )
        self.assertEqual(len(empty_rows), 1)
        self.assertEqual(empty_rows[0][0], "ID")

    def test_manager_admin_search_filter_and_form(self):
        """Сотрудник с правами ищет, фильтрует и открывает карточку услуги в /admin/."""
        manager = User.objects.create_user(
            username="manager_test", password="password123", is_staff=True
        )
        agency_cts = ContentType.objects.filter(app_label="agency")
        manager.user_permissions.set(Permission.objects.filter(content_type__in=agency_cts))
        self.client.force_login(manager)

        list_resp = self.client.get("/admin/agency/service/?q=реклама&archived__exact=0")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertContains(list_resp, "Локальная реклама")

        form_resp = self.client.get(f"/admin/agency/service/{self.s2.pk}/change/")
        self.assertEqual(form_resp.status_code, status.HTTP_200_OK)
        self.assertContains(form_resp, "Условия и стоимость")
        self.assertContains(form_resp, "Рекламные кампании")

    def test_admin_and_inline_reject_invalid_campaign_dates(self):
        """CampaignAdmin, CampaignInline и БД отклоняют кампанию с ends_on < starts_on."""
        manager = User.objects.create_user(
            username="manager_dates", password="password123", is_staff=True
        )
        agency_cts = ContentType.objects.filter(app_label="agency")
        manager.user_permissions.set(Permission.objects.filter(content_type__in=agency_cts))
        self.client.force_login(manager)

        # 1. CampaignAdmin отклоняет некорректные даты
        bad_admin = self.client.post(
            "/admin/agency/campaign/add/",
            {
                "service": self.s2.pk,
                "owner": manager.pk,
                "starts_on": "2030-04-02",
                "ends_on": "2030-04-01",
            },
        )
        self.assertEqual(bad_admin.status_code, status.HTTP_200_OK)
        self.assertContains(bad_admin, "Дата окончания не может быть раньше даты начала.")
        self.assertEqual(Campaign.objects.count(), 0)

        # 2. CampaignInline на странице ServiceAdmin отклоняет некорректные даты
        bad_inline = self.client.post(
            f"/admin/agency/service/{self.s2.pk}/change/",
            {
                "name": self.s2.name,
                "channel": self.s2.channel_id,
                "fee": str(self.s2.fee),
                "min_days": str(self.s2.min_days),
                "campaigns-TOTAL_FORMS": "1",
                "campaigns-INITIAL_FORMS": "0",
                "campaigns-MIN_NUM_FORMS": "0",
                "campaigns-MAX_NUM_FORMS": "1000",
                "campaigns-0-service": str(self.s2.pk),
                "campaigns-0-owner": str(manager.pk),
                "campaigns-0-starts_on": "2030-04-02",
                "campaigns-0-ends_on": "2030-04-01",
            },
        )
        self.assertEqual(bad_inline.status_code, status.HTTP_200_OK)
        self.assertContains(bad_inline, "Дата окончания не может быть раньше даты начала.")
        self.assertEqual(Campaign.objects.count(), 0)

        # 3. Ограничение на уровне БД защищает от прямого create
        with self.assertRaises(IntegrityError):
            Campaign.objects.create(
                service=self.s2,
                owner=manager,
                starts_on=date(2030, 4, 2),
                ends_on=date(2030, 4, 1),
            )

    def test_api_auth_login_redirects_to_campaigns(self):
        """После входа по /api-auth/login/ пользователь попадает на /api/campaigns/."""
        User.objects.create_user(username="client_login", password="password123")
        resp = self.client.post(
            "/api-auth/login/",
            {"username": "client_login", "password": "password123"},
        )
        self.assertRedirects(resp, "/api/campaigns/", fetch_redirect_response=False)
