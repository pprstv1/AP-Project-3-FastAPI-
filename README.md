API-сервис сокращения ссылок

Это небольшой сервис на FastAPI для сокращения ссылок. 
Возможности:
- регистрироваться и входить
- создавать короткие ссылки (в т.ч. с кастомным alias)
- смотреть статистику по ссылке
- обновлять и удалять свои ссылки
- искать ссылки по исходному URL
- задавать срок жизни ссылки

ЗАПУСК
Требуется установленный Docker и Docker Compose.
В корне проекта выполните:
```bash
docker compose up --build
```
После старта сервис будет доступен по адресу:
- API: http://localhost:8000
- Документация Swagger: http://localhost:8000/docs

РЕГИСТРАЦИЯ И АВТОРИЗАЦИЯ
Регистрация и вход работают через JSON-запросы:
- POST /auth/register
- POST /auth/login
Тело запроса одинаковое:
```json
{
  "username": "user1",
  "password": "pass1"
}
```
В ответ приходит access_token. Его нужно передавать в заголовке:
Authorization: Bearer <token>

СОЗДАНИЕ КОРОТКОЙ СССЫЛКИ
Эндпоинт: POST /links/shorten
Минимальный запрос:
```json
{
  "original_url": "https://example.com"
}
```
Можно указать свой alias и срок жизни:
```json
{
  "original_url": "https://example.com/page",
  "custom_alias": "mylink",
  "expires_at": "2026-12-31T23:59:00"
}
```
В ответ приходит короткий код и готовая короткая ссылка:
```json
{
  "short_code": "mylink",
  "original_url": "https://example.com/page",
  "short_link": "http://localhost:8000/links/mylink"
}
```

ОСНОВНОЙ ФУНКЦИОНАЛ

- GET /links/{short_code} - переход по короткой ссылке (редирект на оригинал)
- GET /links/{short_code}/stats - статистика по ссылке (оригинальный URL, дата создания, количество кликов, дата последнего перехода)
- PUT /links/{short_code} - обновление длинного URL (только для владельца ссылки)
- DELETE /links/{short_code} - удаление ссылки (только для владельца)
- GET /links/search?original_url=... - поиск всех коротких ссылок по исходному URL

GET и POST доступны без авторизации. PUT и DELETE работают только для пользователя, который создавал ссылку (с токеном в заголовке Authorization).

Примеры через curl

Регистрация:
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"user1","password":"pass1"}'
```

Создание короткой ссылки:
```bash
curl -X POST http://localhost:8000/links/shorten \
  -H "Content-Type: application/json" \
  -d '{"original_url":"https://ya.ru"}'
```

Статистика по ссылке:
```bash
curl http://localhost:8000/links/ya/stats
```

Удаление ссылки (нужен токен создателя):
```bash
curl -X DELETE http://localhost:8000/links/ya \
  -H "Authorization: Bearer <token>"
```

ХРАНЕНИЕ ДАННЫХ И КЭШ
Сервис использует PostgreSQL для хранения пользователей и ссылок. Таблицы создаются автоматически при старте приложения.
Для ускорения используется Redis:
- кэшируется результат редиректа по short_code
- кэшируется ответ GET /links/{short_code}/stats
- при обновлении или удалении ссылки соответствующие записи в кэше очищаются.

ТЕСТЫ
Установка зависимостей из корня проекта:
```bash
pip install -r requirements.txt
```
Запуск тестов:
```bash
pytest tests -v
```
Покрытие кода (отчёт в терминале и HTML в htmlcov/):
```bash
coverage run -m pytest tests
coverage report
coverage html
```
Нагрузочное тестирование (сервис должен быть запущен на http://localhost:8000):
```bash
locust -f locustfile.py --host=http://localhost:8000
```
В браузере открыть http://localhost:8080, задать число пользователей и RPS, запустить сценарий.