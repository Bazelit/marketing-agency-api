# Отчёт по курсовой работе (Django / DRF)

- **Студент:** Гумашян Давид Артакович
- **Вариант:** 11
- **Тема:** Маркетинговое агентство
- **Заявленная оценка:** «3» (выполнены пункты 1–10)
- **Ссылка на Git-репозиторий:** https://github.com/Bazelit/marketing-agency-api

---

## 1. Предметная область

Сервис предназначен для клиентов и сотрудников маркетингового агентства. Клиенты подбирают рекламные услуги по каналу, стоимости и сроку и оформляют свои рекламные кампании, а сотрудники ведут каталог услуг через админку, отслеживают историю изменений тарифов и выгружают каталог в Excel.

### Роли и действия

| Роль | Что видит | Что меняет |
|---|---|---|
| **Гость** | Список услуг (`/api/services/`), карточку услуги (`/api/services/{id}/`), международные услуги (`/api/services/international/`). | Ничего — каталог доступен только на чтение; доступ к `/api/campaigns/` без входа запрещён (`403`). |
| **Клиент** (после входа) | Публичный каталог услуг и **только свои** кампании (`/api/campaigns/`). | Создаёт свои кампании (`POST /api/campaigns/`) и удаляет только свои (`DELETE /api/campaigns/{id}/`). |
| **Сотрудник / Администратор** | Все каналы, услуги, кампании и историю изменений в `/admin/`. | Создаёт и редактирует услуги/каналы, смотрит историю изменений, выгружает каталог в XLSX. |

### Два конкретных сценария

1. **Обычное действие:** Клиент Анна (`anna`) без входа смотрит услуги на `/api/services/`, выбирает услугу `id=7` («Баннерная реклама РСЯ»), входит в систему и отправляет `POST /api/campaigns/` с `{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-02"}`. Сервер сохраняет кампанию за Анной и возвращает `201 Created`.
2. **Отказ по правилу:** Если Анна укажет дату окончания раньше даты начала (`starts_on="2030-04-02"`, `ends_on="2030-04-01"`), сервер отклонит запрос с кодом `400 Bad Request` и пояснением ошибки, не добавляя лишнюю запись в БД.

### Схема сущностей и связей

```mermaid
erDiagram
    Channel ||--o{ Service : "размещает (1 к 0..N)"
    Service ||--o{ Campaign : "используется в (1 к 0..N)"
    User ||--o{ Campaign : "оформляет (1 к 0..N)"

    Channel {
        int id PK
        varchar name
    }
    Service {
        int id PK
        int channel_id FK
        varchar name
        decimal fee
        bool international
        bool archived
        int min_days
    }
    Campaign {
        int id PK
        int service_id FK
        int owner_id FK
        date starts_on
        date ends_on
    }
    User {
        int id PK
        varchar username
    }
```

Как связи обеспечивают оба сценария:
- `Service.channel` (`ForeignKey` на `Channel`, `on_delete=PROTECT`) привязывает услугу к каналу (у одного канала `0..N` услуг).
- `Campaign.service` (`ForeignKey` на `Service`, `on_delete=PROTECT`) связывает кампанию с выбранной услугой.
- `Campaign.owner` (`ForeignKey` на `AUTH_USER_MODEL`, `on_delete=CASCADE`) хранит владельца кампании, что позволяет при успешном запросе закрепить запись за `request.user`, фильтровать личный список и отклонять удаление чужих записей. При ошибке валидации до сохранения новая строка `Campaign` в таблице не создаётся.

---

## 2. Описание каждого пункта задания

### Пункт 1.1. Создать модели и применить миграции

- **Что реализовано.** Описаны три связанные модели варианта: `Channel` (рекламный канал), `Service` (услуга с полями `name`, `channel`, `fee`, `international`, `archived`, `min_days`) и `Campaign` (`service`, `owner`, `starts_on`, `ends_on`). Для `Service.channel` и `Campaign.service` выбрано `on_delete=models.PROTECT`, чтобы нельзя было удалить канал или услугу, пока на них ссылаются записи.
- **Где смотреть в коде.** `agency/models.py` (классы `Channel`, `Service`, `Campaign`), `agency/migrations/0001_initial.py`.
- **Как повторить.** Выполнить команды установки и миграций из раздела 1 `README.md`. Команда `python manage.py showmigrations agency` показывает применённые миграции `[X]`.

---

### Пункт 1.2. Сделать каталог доступным для просмотра без входа

- **Что реализовано.** Реализованы эндпоинты `GET /api/services/` и `GET /api/services/{id}/` без авторизации. Для `ServiceViewSet` выбран `ReadOnlyModelViewSet`, поэтому гость может только читать каталог и не может его изменять.
- **Где смотреть в коде.** `agency/serializers.py` (`ServiceSerializer`), `agency/views.py` (`ServiceViewSet`), `agency/urls.py`, `agency/tests.py` (`CampaignAPITests.test_guest_reads_catalog_and_gets_404_on_missing`).
- **Как повторить и результат.** После загрузки `demo_data` открыть без входа в браузере:
  - `GET /api/services/` -> `200 OK`, `count: 12`, данные 10 услуг на первой странице.
  - `GET /api/services/7/` -> `200 OK`, карточка услуги «Баннерная реклама РСЯ».
  - `GET /api/services/999/` -> `404 Not Found`.

---

### Пункт 1.3. Показывать каждому пользователю только его записи

- **Что реализовано.** Настроен ресурс `/api/campaigns/` (`GET`, `POST`, `DELETE`) с `SessionAuthentication` и правами `IsAuthenticated`, а в настройках задан `LOGIN_REDIRECT_URL = "/api/campaigns/"`, чтобы после входа через `/api-auth/login/` пользователь сразу попадал в свои кампании, а не на `/accounts/profile/`. Изоляция записей обеспечивается тем, что `get_queryset()` фильтрует по `owner=self.request.user`, а `perform_create()` подставляет `owner=self.request.user`.
- **Где смотреть в коде.** `agency/views.py` (`CampaignViewSet`), `agency/serializers.py` (`CampaignSerializer`), `config/settings.py` (`LOGIN_REDIRECT_URL`), `config/urls.py` (`api-auth/`), `agency/tests.py` (`CampaignAPITests`, `test_api_auth_login_redirects_to_campaigns`).
- **Как повторить и результат.**
  1. Без входа `GET /api/campaigns/` и `POST /api/campaigns/` возвращают `403 Forbidden`.
  2. Войти на `/api-auth/login/` под `anna` (`anna12345`), отправить `POST /api/campaigns/` с `{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-02"}` -> `201 Created`, `owner: "anna"`.
  3. `GET /api/campaigns/` -> `200 OK`, видны только кампании Анны (кампания Бориса не отображается).
  4. `DELETE /api/campaigns/<id_чужой>/` -> `404 Not Found`; `DELETE /api/campaigns/<id_своей>/` -> `204 No Content`.

---

### Пункт 2.1. Валидация (бизнес-правило варианта)

- **Что реализовано.** Реализовано базовое правило варианта: дата окончания кампании (`ends_on`) должна быть не раньше даты начала (`starts_on`), однодневная кампания допустима. Проверка реализована на уровне модели в `Campaign.clean()` (срабатывает в API, `CampaignAdmin` и `CampaignInline`), продублирована в БД через `CheckConstraint` (`campaign_ends_on_gte_starts_on`) и вызывается в `CampaignSerializer.validate()`.
- **Где смотреть в коде.** `agency/models.py` (`Campaign.clean`, `Campaign.Meta.constraints`), `agency/migrations/0003_campaign_campaign_ends_on_gte_starts_on.py`, `agency/serializers.py` (`CampaignSerializer.validate`).
- **Как повторить и результат.** Войти под `anna` и отправить два `POST /api/campaigns/`:
  - Допустимый: `{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-02"}` -> `201 Created`.
  - С ошибкой: `{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-01"}` -> `400 Bad Request` (`{"ends_on": ["Дата окончания не может быть раньше даты начала."]}`). Новая запись в БД не появилась.

---

### Пункт 2.2. Автоматические тесты

- **Что реализовано.** Написаны API-тесты на базе `APITestCase` для всех 4 обязательных сценариев, включая граничный случай перехода через границу месяца (`31 января -> 1 февраля` даёт `201`, обратный порядок даёт `400`).
- **Где смотреть в коде.** `agency/tests.py` (`CampaignAPITests`: `test_create_campaign_for_authenticated_user`, `test_invalid_dates_month_boundary_returns_400`, `test_unauthenticated_post_rejected_with_403`, `test_user_sees_and_deletes_only_own_campaigns`).
- **Как повторить и результат.** Выполнить `python manage.py test`. Все 14 тестов проходят на тестовой БД (`Ran 14 tests ... OK`).

---

### Пункт 3. Разбить список на страницы

- **Что реализовано.** Подключена глобальная пагинация `PageNumberPagination` с `PAGE_SIZE = 10` и задан постоянный порядок сортировки `("name", "id")` в `ServiceViewSet` и `Service.Meta`.
- **Где смотреть в коде.** `config/settings.py` (`REST_FRAMEWORK`), `agency/views.py` (`ServiceViewSet.queryset`), `agency/tests.py` (`test_pagination_splits_eleven_services`).
- **Как повторить и результат.** В `demo_data` загружены 12 услуг (две из них с одинаковым названием «Спецпакет Старт», `id=11` и `id=12`):
  - `GET /api/services/?page=1` -> `200 OK`, `count: 12`, 10 записей.
  - `GET /api/services/?page=2` -> `200 OK`, оставшиеся 2 записи (`id=1` и `id=4`).
  - В тесте при 11 услугах на 1-й странице 10 объектов, на 2-й — 1, все `id` уникальны.

---

### Пункт 4. Добавить пять фильтров из варианта

- **Что реализовано.** Настроен `ServiceFilter(django_filters.FilterSet)` и подключён через `DjangoFilterBackend` в `ServiceViewSet`. Поддержаны все 5 параметров варианта: `channel`, `fee_max`, `international`, `archived`, `min_days`.
- **Где смотреть в коде.** `agency/filters.py` (`ServiceFilter`), `agency/views.py` (`ServiceViewSet.filter_backends`, `filterset_class`), `agency/tests.py` (`CatalogFiltersAndSearchTests.test_five_filters_and_combo_and_empty_results`).
- **Как повторить и результат.** Проверено на `demo_data`:
  - `GET /api/services/?channel=2` -> `200`, `id`: `[7, 5, 6, 12, 8]`.
  - `GET /api/services/?fee_max=50000` -> `200`, `id`: `[7, 3, 5, 9, 11, 12, 8, 1, 4]`.
  - `GET /api/services/?international=true` -> `200`, `id`: `[2, 6, 9, 8]`.
  - `GET /api/services/?archived=false` -> `200`, `id`: `[7, 10, 2, 3, 5, 6, 9, 11, 12, 1]`.
  - `GET /api/services/?min_days=7` -> `200`, `id`: `[2, 3, 5, 9]`.
  - Комбинация `GET /api/services/?channel=2&archived=false` -> `200`, `id`: `[7, 5, 6, 12]`.
  - При отсутствии совпадений (`?fee_max=1000`) -> `200`, `results: []`.

---

### Пункт 5. Добавить поиск по части текста

- **Что реализовано.** Подключён `filters.SearchFilter` с полем поиска `search_fields = ["name"]` в `ServiceViewSet`.
- **Где смотреть в коде.** `agency/views.py` (`ServiceViewSet.filter_backends`, `search_fields`), `agency/tests.py` (`test_search_by_name`).
- **Как повторить и результат.** Запрос `GET /api/services/?search=реклама` вернул `200 OK` с услугами `id=7` («Баннерная реклама РСЯ») и `id=5` («Контекстная реклама в поиске»); остальные услуги (например, «Таргетинг ВКонтакте») не попали в выдачу.

---

### Пункт 6. Реализовать одно действие через `@action`

- **Что реализовано.** Выбрано и реализовано GET-действие `GET /api/services/international/` (`detail=False`), которое возвращает только услуги для международных кампаний (`international=True`).
- **Где смотреть в коде.** `agency/views.py` (`ServiceViewSet.international`), `agency/tests.py` (`test_international_action`).
- **Как повторить и результат.** Запрос `GET /api/services/international/` (без входа) вернул `200 OK`, в `results` попали 4 международные услуги (`id`: `[2, 6, 9, 8]`).

---

### Пункт 7. Сделать сохранение истории изменений

- **Что реализовано.** К модели `Service` подключён `HistoricalRecords()` из `django-simple-history`, создана таблица `agency_historicalservice`, а `ServiceAdmin` унаследован от `SimpleHistoryAdmin`.
- **Где смотреть в коде.** `agency/models.py` (`Service.history`), `agency/migrations/0002_historicalservice.py`, `agency/admin.py` (`ServiceAdmin`), `agency/tests.py` (`test_service_history_saves_old_and_new_fee`).
- **Как повторить и результат.** Войти в `/admin/` под `manager`, открыть услугу `id=7`, изменить тариф с `28000.00` на `31000.00` и нажать кнопку «История» (`/admin/agency/service/7/history/`). В списке видны оба состояния: исходное `28000.00` (`+`) и новое `31000.00` (`~`).

---

### Пункт 8. Сделать выгрузку данных из админки в Excel

- **Что реализовано.** Подключена библиотека `django-import-export` с форматом `XLSX`. Настроены 3 метода кастомизации экспорта:
  1. `ServiceAdmin.get_export_queryset` — выбирает для выгрузки только неархивные услуги (`archived=False`).
  2. `ServiceResource.dehydrate_channel` — выводит название канала вместо числового ID.
  3. `ServiceResource.dehydrate_international` — переводит `True`/`False` в `"Да"`/`"Нет"`.
- **Где смотреть в коде.** `agency/resources.py` (`ServiceResource`), `agency/admin.py` (`ServiceAdmin` с `ExportMixin`), `agency/tests.py` (`test_excel_export_and_empty_export_headers`).
- **Как повторить и результат.** В `/admin/agency/service/` нажать «Экспорт» и отправить форму (формат `xlsx`). Скачивается файл на 11 строк (заголовок + 10 неархивных услуг с полями `ID`, `Название услуги`, `Рекламный канал`, `Стоимость услуги`, `Международная`, `Мин. дней`). Если все услуги перевести в архив, скачивается пустой XLSX-файл из 1 строки с заголовками.

---

### Пункт 9. Настроить админ-панель под задачи сотрудника

- **Что реализовано.** Модели `Channel`, `Service`, `Campaign` зарегистрированы в `admin.py`, у всех есть метод `__str__`, база наполняется фикстурой `demo_data` и командой `create_demo_users`. Реализованы 5 настроек под рабочие сценарии сотрудника:
  1. *Видеть в таблице цену, канал, статус и число кампаний без открытия карточки* -> `list_display` + `@admin.display(description="Кампаний")` (`campaigns_count`).
  2. *Найти услугу по названию или названию канала* -> `search_fields = ("name", "channel__name")`.
  3. *Отфильтровать услуги по каналу, международности и архиву* -> `list_filter = ("channel", "international", "archived")`.
  4. *Удобно заполнять карточку услуги по блокам* -> `fieldsets` («Основное», «Условия и стоимость», «Статус»).
  5. *Просматривать и добавлять кампании прямо на странице услуги* -> `inlines = (CampaignInline,)` (`TabularInline`).
- **Где смотреть в коде.** `agency/admin.py`, `agency/fixtures/demo_data.json`, `agency/management/commands/create_demo_users.py`, `agency/tests.py` (`test_manager_admin_search_filter_and_form`).
- **Как повторить и результат.** Войти в `/admin/` под `manager` / `manager123`, найти услугу по слову `реклама`, отфильтровать по `В архиве = Нет`, открыть карточку — видны сгруппированные поля `fieldsets` и таблица кампаний `CampaignInline`.

---

### Пункт 10. Подготовиться к ответам на вопросы по своему проекту

- **Что реализовано.** Подготовлена краткая шпаргалка по вопросам Части 1 (Django), Части 2 (DRF) и контрольному вопросу Варианта 11 («дата окончания 31 апреля») с привязкой к конкретным файлам этого проекта.
- **Где смотреть в коде.** `DEFENSE_GUIDE.md` в корне проекта.
- **Как повторить (контрольный вопрос Варианта 11).** Отправить `POST /api/campaigns/` с `{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-31"}` (под пользователем `anna`). Сервер вернёт `400 Bad Request`: `{"ends_on": ["Неправильный формат date. Используйте один из этих форматов: YYYY-MM-DD."]}`. Ошибка возникает при парсинге поля `DateField` до вызова `CampaignSerializer.validate()`, так как 31 апреля не существует в календаре.
