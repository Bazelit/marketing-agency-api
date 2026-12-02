# Маркетинговое агентство — REST API (Вариант 11)

Серверная часть веб-приложения маркетингового агентства на Django и Django REST Framework (базовая часть на оценку «3», пункты 1–10).

- **Студент:** Гумашян Давид Артакович
- **Вариант:** 11 — Маркетинговое агентство
- **Версии:** Python `3.14.5` (совместимо с `3.12+`), Django `5.2.20`, Django REST Framework `3.18.3`

---

## 1. Запуск проекта на чистой базе

1. Создайте и активируйте виртуальное окружение:
   ```bash
   python -m venv .venv
   ```
   - Windows (PowerShell): `.\.venv\Scripts\Activate.ps1`
   - Linux / macOS: `source .venv/bin/activate`

2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```

3. Примените миграции:
   ```bash
   python manage.py migrate
   ```

4. Загрузите демонстрационные данные и создайте тестовых пользователей:
   ```bash
   python manage.py loaddata demo_data
   python manage.py create_demo_users
   ```

   Созданные учётные записи:
   - `admin` / `admin123` — суперпользователь
   - `manager` / `manager123` — сотрудник агентства (доступ в `/admin/`)
   - `anna` / `anna12345` — клиент 1
   - `boris` / `boris12345` — клиент 2

5. Запустите сервер разработки или автотесты:
   ```bash
   python manage.py runserver
   python manage.py test
   ```

Полезные адреса после запуска:
- Каталог услуг (без входа): `http://127.0.0.1:8000/api/services/`
- Личные кампании (после входа): `http://127.0.0.1:8000/api/campaigns/`
- Вход в систему (форма DRF): `http://127.0.0.1:8000/api-auth/login/`
- Админ-панель: `http://127.0.0.1:8000/admin/`

---

## 2. Основные примеры запросов к API

Перед созданием кампании войдите в браузере через `http://127.0.0.1:8000/api-auth/login/` под `anna` (`anna12345`).

### Успешный запрос (`201 Created`)

```http
POST /api/campaigns/
{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-02"}
```

Ожидаемый ответ (`201 Created`):
```json
{
  "id": 3,
  "service": 7,
  "service_name": "Баннерная реклама РСЯ",
  "owner": "anna",
  "starts_on": "2030-04-02",
  "ends_on": "2030-04-02"
}
```

### Ошибка бизнес-правила (`400 Bad Request`)

```http
POST /api/campaigns/
{"service": 7, "starts_on": "2030-04-02", "ends_on": "2030-04-01"}
```

Ожидаемый ответ (`400 Bad Request`):
```json
{
  "ends_on": [
    "Дата окончания не может быть раньше даты начала."
  ]
}
```

---

## 3. Адреса для быстрой проверки пунктов (1–10)

- Каталог и пагинация (по 10): `GET /api/services/`, `GET /api/services/?page=2`, `GET /api/services/7/`
- 5 фильтров каталога:
  - `GET /api/services/?channel=2`
  - `GET /api/services/?fee_max=50000`
  - `GET /api/services/?international=true`
  - `GET /api/services/?archived=false`
  - `GET /api/services/?min_days=7`
  - Комбинация: `GET /api/services/?channel=2&archived=false`
- Поиск по названию: `GET /api/services/?search=реклама`
- Дополнительное действие `@action`: `GET /api/services/international/`
- Личные кампании: `GET /api/campaigns/`, `POST /api/campaigns/`, `DELETE /api/campaigns/{id}/`
- История изменений и экспорт в XLSX: `/admin/agency/service/` (вход `manager` / `manager123`)
