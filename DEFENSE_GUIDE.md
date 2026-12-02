# Короткая шпаргалка к защите (Вариант 11 — оценка «3»)

## Контрольный вопрос твоего варианта (стр. 43)

> **Вопрос:** Клиент отправил дату окончания `31 апреля`. Покажи ответ API и объясни, на каком этапе возникла ошибка.

**Что ответить:**
- В апреле 30 дней, поэтому дата `"2030-04-31"` не существует.
- Запрос `POST /api/campaigns/` с телом `{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-31"}` вернёт **`400 Bad Request`**:
  ```json
  {"ends_on": ["Неправильный формат date. Используйте один из этих форматов: YYYY-MM-DD."]}
  ```
- **Этап ошибки:** На этапе разбора и валидации самого поля `DateField` (`to_internal_value()`) в сериализаторе `CampaignSerializer` — **ещё до** вызова нашего метода `validate()`.

---

## Часть 1. Django (короткие ответы + где у тебя в коде)

1. **MTV vs MVC:** `Model` (`agency/models.py` — таблицы БД), `Template` (HTML в `/admin/` или JSON через `serializers.py`), `View` (`agency/views.py` — логика обработки запросов; маршруты в `urls.py`).
2. **Структура проекта и apps:** `config/` — общие настройки (`settings.py`, `urls.py`), `agency/` — приложение предметной области (`AgencyConfig` в `INSTALLED_APPS`).
3. **HTTP-методы:** `GET` — чтение (без изменения БД, параметры в URL), `POST` — создание (данные в теле JSON), `PUT`/`PATCH` — обновление, `DELETE` — удаление.
4. **Статусы HTTP:**
   - `2xx`: `200 OK` (список/карточка), `201 Created` (создана кампания), `204 No Content` (удалена кампания).
   - `3xx`: `302 Found` (редирект после входа в `/admin/`).
   - `4xx`: `400 Bad Request` (`ends_on < starts_on`), `403 Forbidden` (запрос к `/api/campaigns/` без входа), `404 Not Found` (`GET /api/services/999/` или удаление чужой кампании).
   - `5xx`: `500 Internal Server Error` (непредвиденная ошибка сервера).
5. **Middleware:** Прослойка между запросом и view (`MIDDLEWARE` в `settings.py`). В проекте: сессии, CSRF, аутентификация, `HistoryRequestMiddleware` (запоминает, кто изменил услугу). Пишется как класс с `__init__` и `__call__`.
6. **CSRF:** Подделка межсайтовых запросов. При сессионном входе браузер сам шлёт cookie `sessionid`, поэтому для `POST`/`DELETE` Django требует `csrfmiddlewaretoken` / заголовок `X-CSRFToken`, чтобы чужой сайт не отправил запрос от лица пользователя.
7. **`login`, `logout`, `get_user_model()`:** Записывают пользователя в сессию, выходят из сессии, возвращают текущую модель пользователя (используется в `tests.py` и `create_demo_users.py`; в моделях — `settings.AUTH_USER_MODEL`).
8. **`reverse` и `reverse_lazy`:** Строят URL по `name` маршрута, чтобы не хардкодить пути. `reverse` вычисляет сразу, `reverse_lazy` — отложенно (нужен на уровне атрибутов класса). Пример: `reverse("service-list")` -> `'/api/services/'`.
9. **Связи и `on_delete`:** `ForeignKey` (1 ко многим: `Service.channel`, `Campaign.service`, `Campaign.owner`), `ManyToManyField` (многие ко многим), `OneToOneField` (1 к 1). `PROTECT` не даёт удалить канал/услугу, пока на них есть ссылки; `CASCADE` удаляет кампании при удалении пользователя.
10. **Класс `Meta`:** Хранит настройки модели: `verbose_name`, `verbose_name_plural`, `ordering = ["name", "id"]` (`Service.Meta`).
11. **Миграции:** Версионированные файлы изменения структуры БД (`makemigrations` создаёт файл, `migrate` применяет к БД). Хранятся в Git, чтобы у всех была одна схема; конфликт решается `makemigrations --merge`.
12. **Индексы vs ограничения:** Индексы (`db_index=True`, `Meta.indexes`) ускоряют поиск, а ограничения (`unique=True` у `Channel.name`, `UniqueConstraint`) запрещают некорректные/дублирующиеся данные на уровне БД.
13. **`QuerySet` и ленивая загрузка:** `QuerySet` не делает SQL-запрос, пока данные реально не понадобятся (итерация, `list()`, `count()`, срез, `get()`).
14. **Проблема N+1, `select_related`, `prefetch_related`:** Когда для N услуг делается 1 запрос списка и N запросов за каналом. `select_related("channel")` делает SQL `JOIN` для `ForeignKey` (`ServiceViewSet.queryset`); `prefetch_related` — второй запрос `IN (...)` для `ManyToMany` / обратных связей.
15. **`F()` и `Q()`:** `F()` обращается к полю прямо в SQL; `Q()` объединяет условия через `&` (И), `|` (ИЛИ), `~` (НЕ).
16. **Миксины:** Небольшие классы-примеси с готовыми методами (`ReadOnlyModelViewSet` состоит из `RetrieveModelMixin` + `ListModelMixin` + `GenericViewSet`; в `admin.py` — `ExportMixin`).
17–20. **Админка (`agency/admin.py`):** `@admin.register`, `__str__`, `list_display`, `@admin.display`, `search_fields`, `list_filter`, `fieldsets`, `inlines` (`TabularInline` — таблицей, `StackedInline` — карточками), `raw_id_fields` / `autocomplete_fields` (поиск вместо огромного выпадающего списка при тысячах записей).

---

## Часть 2. DRF (короткие ответы + где у тебя в коде)

1. **REST и ресурс:** URL называют сущности (`/api/services/`, `/api/services/7/`), а действия задаются HTTP-методами (`GET`, `POST`, `DELETE`).
2. **Классы представлений:** `APIView` (ручной) -> `GenericAPIView` (queryset + serializer) -> `ViewSet`/`GenericViewSet` -> `ReadOnlyModelViewSet` (`ServiceViewSet` — только чтение) и `ModelViewSet` (`CampaignViewSet` — полный набор, ограниченный `http_method_names`).
3. **Роутеры:** `DefaultRouter` (у нас в `agency/urls.py`) в отличие от `SimpleRouter` создаёт главную страницу `/api/`. `router.register("campaigns", CampaignViewSet, basename="campaign")` — `basename` обязателен, когда во ViewSet нет статического `queryset` (у нас там `get_queryset()`).
4. **`@action`:** `detail=False` — на весь список (`/api/services/international/`), `detail=True` — на конкретный объект по `id`. Параметры: `methods`, `detail`, `url_path`.
5. **Сериализаторы:** Переводят объекты в JSON и проверяют входящий JSON. `ModelSerializer` сам создаёт поля по модели (`ServiceSerializer`, `CampaignSerializer`), обычный `Serializer` — для произвольных данных без модели.
6. **Валидация в сериализаторе:** `Meta` (`model`, `fields`, `read_only_fields = ["owner"]`), `validate_<field>` — проверка одного поля, `validate(self, attrs)` — проверка нескольких полей сразу (`ends_on >= starts_on` в `CampaignSerializer`).
7. **`get_serializer_context()`:** Передаёт в сериализатор `request`, `format`, `view`; переопределяют, если сериализатору нужны доп. данные из запроса.
8. **Аутентификация vs авторизация:** Аутентификация (`SessionAuthentication`) проверяет *кто* пользователь (`request.user` из cookie сессии); авторизация (`permission_classes = [IsAuthenticated]`) проверяет *права*. Изоляция: `get_queryset()` фильтрует `owner=self.request.user`, `perform_create()` сохраняет `owner=self.request.user`.
9. **Пагинация и фильтрация:** `PageNumberPagination` (`PAGE_SIZE = 10`), `DjangoFilterBackend` + `ServiceFilter`, `SearchFilter`. Стабильная сортировка `order_by("name", "id")` нужна, чтобы при переходе между страницами объекты с одинаковым именем не повторялись и не терялись.
10. **Тестирование DRF (`agency/tests.py`):** `APITestCase` и `APIClient` работают на отдельной временной тестовой БД; `force_authenticate` подставляет пользователя в запрос без формы входа; важно проверять не только статус (201/400/403), но и записи в БД (`Campaign.objects.count()`).
