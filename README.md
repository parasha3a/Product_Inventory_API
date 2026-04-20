# Product Inventory API (финальный проект)

REST API на **FastAPI** + **SQLAlchemy** + **SQLite**: управление **категориями** и **товарами** на складе, с бизнес-правилами, валидацией, API-ключом, тестами и мини-интерфейсом.

## Быстрый старт

```bash
cd Final_API
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # при необходимости поправьте API_KEY и путь к БД
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Интерактивная документация (Swagger): [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)  
- Проверка без ключа: `GET /health`  
- Простой UI: [http://127.0.0.1:8000/ui/](http://127.0.0.1:8000/ui/)  

## Безопасность

Во все запросы к `/api/v1/...` добавляйте заголовок:

```http
X-API-Key: <ваш ключ из .env>
```

Значение задаётся переменной `API_KEY` (см. `.env.example`). При неверном или отсутствующем ключе возвращается **401 Unauthorized** (стандарт для аутентификации; остальные ошибки — по таблице ниже).

## Сущности и логика (не «голый CRUD»)

| Сущность | Описание |
|----------|----------|
| **Category** | Название (уникальное), описание. |
| **Product** | SKU (уникальный), название, описание, цена &gt; 0, количество ≥ 0, связь `category_id` → категория. |

**Правила:**

1. Нельзя удалить категорию, если к ней привязан хотя бы один товар.  
2. Товар можно создать/перевести в категорию только если категория существует.  
3. Склад: `POST /api/v1/products/{id}/stock-adjustment` с телом `{"delta": <int>}` — положительное число увеличивает остаток, отрицательное уменьшает. **Нельзя** увести остаток ниже нуля (имитация «нельзя продать больше, чем есть»).  
4. Уникальность SKU и названия категории обеспечивается БД; при конфликте — **400** с пояснением.

Фильтр списка товаров: `GET /api/v1/products?category_id=...` (опционально).

## Endpoints (сводка)

Базовый префикс: `/api/v1`. Формат данных — **JSON**. Ниже для краткости указан префикс `/api/v1`.

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/health` | Статус сервиса (без API-ключа). **Ответ:** `{"status":"ok"}` |
| POST | `/categories` | Создать категорию. **Тело:** `{"name":"...", "description": null}`. **201** + объект категории. |
| GET | `/categories` | Список категорий. **200** |
| GET | `/categories/{id}` | Одна категория. **200** / **404** |
| PUT | `/categories/{id}` | Обновить (частично). **200** / **404** / **400** при дубликате имени |
| DELETE | `/categories/{id}` | Удалить. **200** / **404** / **400** если есть товары |
| POST | `/products` | Создать товар. **201** / **400** |
| GET | `/products` | Список товаров (опционально `?category_id=`). **200** |
| GET | `/products/{id}` | Один товар. **200** / **404** |
| PUT | `/products/{id}` | Обновить товар. **200** / **404** / **400** |
| DELETE | `/products/{id}` | Удалить товар. **200** / **404** |
| POST | `/products/{id}/stock-adjustment` | Изменить остаток на `delta`. **200** / **404** / **400** если недостаточно quantity |

## Коды HTTP

| Код | Когда |
|-----|--------|
| 200 | Успешное чтение/обновление/удаление (по сценарию). |
| 201 | Ресурс создан. |
| 400 | Неверные данные, нарушение правил (в т. ч. ошибки Pydantic приведены к 400 с текстом `detail`). |
| 401 | Нет/неверный `X-API-Key`. |
| 404 | Нет сущности с указанным id. |
| 500 | Необработанная ошибка сервера (`{"detail":"Внутренняя ошибка сервера"}`). |

## Примеры

**Создать категорию**

```http
POST /api/v1/categories
X-API-Key: dev-api-key-change-me
Content-Type: application/json

{"name": "Электроника", "description": "Демо"}
```

**Пример ответа (201):** `{"id":1,"name":"Электроника","description":"Демо","created_at":"..."}`

**Создать товар**

```http
POST /api/v1/products
X-API-Key: ...
Content-Type: application/json

{
  "sku": "SKU-001",
  "name": "Наушники",
  "description": null,
  "price": "199.90",
  "quantity": 10,
  "category_id": 1
}
```

**Корректировка остатка (списание 3 шт.)**

```http
POST /api/v1/products/1/stock-adjustment
Content-Type: application/json

{"delta": -3}
```

**Ответ (200):** `{"product_id":1,"quantity_before":10,"quantity_after":7,"delta":-3}`

## Тестирование

```bash
pytest tests/ -v
```

Лог последнего прогона можно сохранить в файл (для отчёта): см. `tests/pytest_last_run.log`.

**Postman:** импорт файла `postman/Product_Inventory_API.postman_collection.json`, переменные коллекции `baseUrl` и `apiKey`. Сделайте скриншоты успешных ответов для сдачи.

## Структура проекта

```
Final_API/
  app/
    main.py           # приложение, обработчики ошибок, раздача /ui
    config.py         # настройки из .env
    database.py       # SQLite, сессии
    models.py         # Category, Product
    schemas.py        # Pydantic-схемы
    deps.py           # проверка API-ключа
    routers/          # categories, products
  static/index.html   # бонус: простой UI
  tests/              # pytest
  postman/            # коллекция Postman
  requirements.txt
  README.md
  REPORT.md           # краткий отчёт для преподавателя
```

## Деплой (бонус)

В репозитории есть черновик `render.yaml` для [Render](https://render.com): задайте секрет `API_KEY` в панели. **SQLite** на бесплатном веб-инстансе подходит для демо; данные могут сбрасываться при перезапуске — для продакшена лучше внешняя БД.

## Требования

Python 3.11+ (проверено на 3.12). Зависимости — в `requirements.txt`.
