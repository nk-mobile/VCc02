# 🔄 Миграция на Model Context Protocol (MCP)

## Обзор изменений

Проект был успешно мигрирован для поддержки Model Context Protocol (MCP) - современного протокола для взаимодействия с языковыми моделями.

## 🆕 Новые компоненты

### 1. MCP Server (`agent/mcp_server.py`)
- **Назначение**: MCP сервер для оптимизации маршрутов
- **Инструменты**:
  - `optimize_delivery_route` - оптимизация маршрута доставки
  - `get_route_example` - получение примера данных
- **Ресурсы**:
  - `route-optimizer://docs` - документация по использованию

### 2. MCP Client (`backend/mcp_client.py`)
- **Назначение**: Клиент для взаимодействия с MCP сервером
- **Функции**:
  - Подключение к MCP серверу через stdio
  - Вызов инструментов MCP
  - Обработка ошибок и fallback

## 🔧 Изменения в существующих компонентах

### Backend (`backend/main.py`)
- ✅ Добавлена поддержка MCP клиента
- ✅ Гибридный подход: MCP + HTTP fallback
- ✅ Новый endpoint: `GET /mcp/status`
- ✅ Автоматическое переключение на HTTP при проблемах с MCP

### Docker Configuration (`docker-compose.yml`)
- ✅ Добавлен сервис `mcp-server`
- ✅ Обновлены зависимости между сервисами
- ✅ Добавлена переменная `USE_MCP`

### Dependencies
- ✅ `agent/requirements.txt`: добавлены `mcp==1.0.0`, `fastmcp==0.1.0`
- ✅ `backend/requirements.txt`: добавлен `mcp==1.0.0`

## 🚀 Как запустить

### 1. Настройка окружения
```bash
# Скопируйте файл с переменными окружения
cp env.mcp.example .env

# Отредактируйте .env и добавьте ваш OpenAI API ключ
nano .env
```

### 2. Запуск системы
```bash
# Автоматический запуск
./start.sh

# Или ручной запуск
docker-compose up --build
```

### 3. Проверка MCP статуса
```bash
curl http://localhost:8001/mcp/status
```

## 🔄 Режимы работы

### MCP режим (по умолчанию)
- `USE_MCP=true`
- Backend использует MCP клиент для взаимодействия с MCP сервером
- Более эффективное взаимодействие с языковыми моделями

### HTTP режим (fallback)
- `USE_MCP=false`
- Backend использует традиционный HTTP подход
- Автоматически активируется при проблемах с MCP

## 📊 Преимущества MCP

1. **Стандартизация**: Единый протокол для взаимодействия с языковыми моделями
2. **Эффективность**: Более оптимизированная передача данных
3. **Расширяемость**: Легкое добавление новых инструментов и ресурсов
4. **Надежность**: Встроенная обработка ошибок и fallback механизмы

## 🛠️ Отладка

### Просмотр логов MCP сервера
```bash
docker-compose logs -f mcp-server
```

### Проверка статуса MCP
```bash
curl http://localhost:8001/mcp/status
```

### Перезапуск MCP сервера
```bash
docker-compose restart mcp-server
```

## 🔍 API Endpoints

### Новые endpoints
- `GET /mcp/status` - статус MCP подключения
- `GET /example` - теперь поддерживает MCP

### Обновленные endpoints
- `POST /optimize-route` - теперь использует MCP (с HTTP fallback)

## 📝 Конфигурация

### Переменные окружения
```bash
# Включить/выключить MCP
USE_MCP=true

# API ключ OpenAI
OPENAI_API_KEY=your_key_here
```

### Отключение MCP
```bash
export USE_MCP=false
docker-compose up --build
```

## ✅ Совместимость

- ✅ Полная обратная совместимость с HTTP подходом
- ✅ Автоматический fallback при проблемах с MCP
- ✅ Сохранение всех существующих API endpoints
- ✅ Поддержка всех существующих функций

## 🎯 Следующие шаги

1. Протестируйте систему с MCP
2. Проверьте fallback на HTTP режим
3. Настройте мониторинг MCP статуса
4. Рассмотрите добавление дополнительных MCP инструментов
