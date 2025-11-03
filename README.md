# Децентрализованный Калькулятор

Распределённая система для выполнения математических вычислений с архитектурой Orchestrator-Node.

## Возможности

- ✅ **Математические операции**: сложение, вычитание, умножение, деление, степень, корень, логарифм
- ✅ **Парсер выражений**: полноценный парсер математических выражений с поддержкой приоритета операций и скобок
- ✅ **Распределённое выполнение**: выражения автоматически разбиваются на отдельные операции и распределяются по нодам
- ✅ **Распределённая архитектура**: масштабируемая система с несколькими вычислительными нодами
- ✅ **WebSocket коммуникация**: реалтайм связь между оркестратором и нодами
- ✅ **REST API**: простой HTTP интерфейс для отправки вычислений
- ✅ **Docker**: полная контейнеризация всех сервисов
- ✅ **Автоматическое переподключение**: ноды автоматически переподключаются при разрыве связи

## Архитектура

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ HTTP REST API
       ▼
┌─────────────────┐
│  Orchestrator   │ (порт 8000 - REST, 8001 - WebSocket)
└────────┬────────┘
         │ WebSocket
    ┌────┴────┬────────┬─────────┐
    ▼         ▼        ▼         ▼
┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐
│Node 1│  │Node 2│  │Node 3│  │ ...  │
└──────┘  └──────┘  └──────┘  └──────┘
```

### Компоненты

1. **Orchestrator** - управляет нодами и распределяет задачи
   - REST API для приёма запросов от клиентов
   - WebSocket сервер для управления нодами
   - Балансировка нагрузки между доступными нодами
   - Отслеживание статуса задач

2. **Node** - выполняет математические вычисления
   - Подключается к оркестратору через WebSocket
   - Выполняет одну операцию за раз
   - Автоматически переподключается при разрыве связи
   - Отправляет heartbeat для поддержания соединения

## Поддерживаемые операции

| Операция | Описание | Пример |
|----------|----------|---------|
| `add` | Сложение | 10 + 5 = 15 |
| `subtract` | Вычитание | 10 - 5 = 5 |
| `multiply` | Умножение | 10 × 5 = 50 |
| `divide` | Деление | 10 ÷ 5 = 2 |
| `power` | Возведение в степень | 2³ = 8 |
| `root` | Корень n-й степени | ∛8 = 2 |
| `log` | Логарифм | log₁₀(100) = 2, ln(e) = 1 |

## Быстрый старт

### Требования

- Docker
- Docker Compose

### Запуск

1. Клонируйте репозиторий:
```bash
cd decentralized-calculator
```

2. Запустите все сервисы:
```bash
docker-compose up --build
```

Это запустит:
- Orchestrator на портах 8000 (REST API) и 8001 (WebSocket)
- 3 вычислительных ноды (node-1, node-2, node-3)

3. Проверьте статус системы:
```bash
curl http://localhost:8000/
```

### Использование

#### Вычисление выражений (новое!)

```bash
# Простое выражение
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"expression": "2 + 3 * 4"}'
# Результат: 14 (с соблюдением приоритета операций)

# Со скобками
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"expression": "(10 + 5) * 2 - 8 / 4"}'
# Результат: 28 (4 операции)

# С функциями
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"expression": "2^10 + sqrt(16)"}'
# Результат: 1028 (3 операции)

# Сложное выражение
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"expression": "log(100, 10) * (5 + 3)"}'
# Результат: 16
```

#### Через curl (одиночные операции)

```bash
# Сложение
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "add", "operand1": 10, "operand2": 5}'

# Степень
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "power", "operand1": 2, "operand2": 10}'

# Корень 3-й степени
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "root", "operand1": 27, "operand2": 3}'

# Натуральный логарифм
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "log", "operand1": 2.718281828}'

# Логарифм с основанием
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "log", "operand1": 100, "operand2": 10}'

# Статус нод
curl http://localhost:8000/nodes
```

#### Через Python клиент

1. Установите зависимости для клиента:
```bash
pip install aiohttp
```

2. Интерактивный режим:
```bash
python client.py interactive
```

3. Одиночное вычисление:
```bash
python client.py calc add 10 5
python client.py calc power 2 10
python client.py calc log 100 10
```

4. Запуск тестов:
```bash
python client.py test
```

5. Проверка статуса нод:
```bash
python client.py nodes
```

## API Documentation

### REST API

После запуска системы документация доступна по адресу:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Основные эндпоинты

#### POST /evaluate (рекомендуется)
Вычислить математическое выражение.

**Request:**
```json
{
  "expression": "2 + 3 * 4"
}
```

**Response:**
```json
{
  "expression": "2 + 3 * 4",
  "result": 14.0,
  "operations_count": 2,
  "success": true,
  "error": null
}
```

**Поддерживаемый синтаксис:**
- Операторы: `+`, `-`, `*`, `/`, `^` (или `**`)
- Функции: `sqrt(x)`, `root(x, n)`, `log(x)`, `log(x, base)`
- Скобки: `(`, `)`
- Приоритет операций: соблюдается математический порядок
- Примеры:
  - `2 + 3 * 4` → 14
  - `(2 + 3) * 4` → 20
  - `2^10` → 1024
  - `sqrt(16) + log(100, 10)` → 6

#### POST /calculate
Отправить одиночную операцию на выполнение.

**Request:**
```json
{
  "operation": "add",
  "operand1": 10.0,
  "operand2": 5.0
}
```

**Response:**
```json
{
  "task_id": "uuid",
  "status": "completed",
  "result": 15.0,
  "error": null,
  "node_id": "node-1"
}
```

#### GET /nodes
Получить информацию о подключённых нодах.

**Response:**
```json
{
  "total_nodes": 3,
  "available_nodes": 3,
  "busy_nodes": 0,
  "nodes": {
    "node-1": {
      "is_busy": false,
      "current_task": null,
      "connected_at": 1699000000.0
    }
  }
}
```

#### GET /tasks/{task_id}
Получить статус задачи по ID.

## Разработка

### Локальный запуск без Docker

#### Orchestrator

```bash
cd orchestrator
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### Node

```bash
cd node
pip install -r requirements.txt
export NODE_ID=node-1
export ORCHESTRATOR_WS_URL=ws://localhost:8001/ws
python -m uvicorn app.main:app --host 0.0.0.0 --port 8002
```

### Структура проекта

```
decentralized-calculator/
├── orchestrator/              # Orchestrator сервис
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py           # FastAPI приложение
│   │   ├── websocket.py      # Управление WebSocket подключениями
│   │   ├── parser.py         # Парсер математических выражений (Lexer + Parser)
│   │   ├── evaluator.py      # Выполнение AST через ноды
│   │   ├── models.py         # Pydantic модели
│   │   └── config.py         # Конфигурация
│   ├── Dockerfile
│   └── requirements.txt
├── node/                      # Node сервис
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py           # FastAPI приложение с WS клиентом
│   │   ├── calculator.py     # Математические операции
│   │   ├── models.py         # Pydantic модели
│   │   └── config.py         # Конфигурация
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml         # Docker Compose конфигурация
├── client.py                  # Тестовый клиент
├── Makefile                   # Make команды
├── start.sh                   # Скрипт запуска
├── stop.sh                    # Скрипт остановки
├── README.md
└── .gitignore
```

### Масштабирование

Добавить больше нод:

```bash
docker-compose up --scale node1=5
```

Или добавить в `docker-compose.yml` новые сервисы.

## Мониторинг

Логи всех сервисов:
```bash
docker-compose logs -f
```

Логи конкретного сервиса:
```bash
docker-compose logs -f orchestrator
docker-compose logs -f node1
```

## Технологии

- **Python 3.11**
- **FastAPI** - современный async web framework
- **WebSockets** - real-time коммуникация
- **Pydantic** - валидация данных и настройки
- **Docker & Docker Compose** - контейнеризация
- **Uvicorn** - ASGI сервер

## Особенности реализации

### Senior-level practices

1. **Типизация**: Полная type hints поддержка
2. **Валидация**: Pydantic модели для всех данных
3. **Конфигурация**: Централизованное управление через pydantic-settings
4. **Логирование**: Структурированное логирование всех операций
5. **Error handling**: Graceful обработка ошибок и таймаутов
6. **Async/await**: Полностью асинхронная архитектура
7. **Connection resilience**: Автоматическое переподключение нод
8. **Load balancing**: Распределение задач между доступными нодами
9. **Docker best practices**: Multi-stage builds, health checks
10. **API documentation**: Автоматическая генерация OpenAPI/Swagger
11. **Parser/Lexer**: Собственный лексический и синтаксический анализатор
12. **AST**: Построение и выполнение абстрактного синтаксического дерева
13. **Operator precedence**: Правильная обработка приоритета операций

### WebSocket протокол

Сообщения между оркестратором и нодами:

```json
{
  "message_type": "register|task|result|heartbeat",
  "data": { ... }
}
```

## Лицензия

MIT

## Автор

Senior Python Developer

