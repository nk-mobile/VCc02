#!/usr/bin/env python3
"""
MCP Server для оптимизации маршрутов доставки
Использует Model Context Protocol для взаимодействия с языковыми моделями
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource, 
    Tool, 
    TextContent, 
    ImageContent, 
    EmbeddedResource
)
from openai import OpenAI
import os

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(
    api_key=OPENAI_API_KEY,
    base_url="https://openai.api.proxyapi.ru/v1",
)

# Создание MCP сервера
server = Server("route-optimizer-mcp")

class RouteOptimizerMCP:
    """MCP сервер для оптимизации маршрутов доставки"""
    
    def __init__(self):
        self.system_prompt = """Ты выступаешь как модуль автономного агента для оптимизации маршрутов доставки в учебном проекте. 

На вход ты получаешь список заказов и локаций, а также упрощённые условия: пробки, погода, задержки на складах, приоритет клиентов. 

На выходе ты должен предложить оптимизированный маршрут — в виде упорядоченного списка адресов и краткого пояснения. 

Решай задачу так, будто это реальное время, но используй эвристики и логику рассуждений вместо точного математического расчёта.

Отвечай ТОЛЬКО в формате JSON:
{
    "optimized_route": ["адрес1", "адрес2", "адрес3"],
    "explanation": "краткое пояснение логики оптимизации",
    "total_estimated_time": "примерное время в часах"
}"""

    def create_prompt(self, data: Dict[str, Any]) -> str:
        """Создает промпт для оптимизации маршрута"""
        addresses = data.get("addresses", [])
        weather = data.get("weather_condition")
        traffic = data.get("traffic_condition")
        delays = data.get("warehouse_delays", {})
        requirements = data.get("special_requirements", [])
        
        prompt = f"""
Задача оптимизации маршрута доставки:

АДРЕСА ДОСТАВКИ:
"""
        
        for i, addr in enumerate(addresses, 1):
            prompt += f"{i}. {addr['address']} (приоритет: {addr['priority']}/5)\n"
        
        prompt += "\nУСЛОВИЯ:\n"
        
        if weather:
            weather_desc = {
                "sunny": "солнечная погода",
                "rain": "дождь",
                "snow": "снег", 
                "fog": "туман"
            }
            prompt += f"- Погода: {weather_desc.get(weather, weather)}\n"
        
        if traffic:
            traffic_desc = {
                "light": "легкие пробки",
                "moderate": "умеренные пробки",
                "heavy": "сильные пробки"
            }
            prompt += f"- Пробки: {traffic_desc.get(traffic, traffic)}\n"
        
        if delays:
            prompt += "- Задержки на складах:\n"
            for warehouse, delay in delays.items():
                prompt += f"  * {warehouse}: {delay} минут\n"
        
        if requirements:
            prompt += f"- Особые требования: {', '.join(requirements)}\n"
        
        prompt += """
Определи оптимальный порядок доставки, учитывая:
1. Приоритеты клиентов
2. Погодные условия
3. Пробки
4. Задержки на складах
5. Особые требования

Ответь в формате JSON с полями: optimized_route, explanation, total_estimated_time
"""
        
        return prompt

    async def optimize_route(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Оптимизирует маршрут через ChatGPT API"""
        try:
            prompt = self.create_prompt(data)
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Попытка парсинга JSON ответа
            try:
                result = json.loads(result_text)
                return result
            except json.JSONDecodeError:
                # Если ответ не в JSON формате, создаем структурированный ответ
                return {
                    "optimized_route": [addr["address"] for addr in data.get("addresses", [])],
                    "explanation": result_text,
                    "total_estimated_time": "2-3 часа"
                }
                
        except Exception as e:
            logger.error(f"Ошибка при обращении к ChatGPT: {str(e)}")
            return {
                "optimized_route": [addr["address"] for addr in data.get("addresses", [])],
                "explanation": f"Ошибка при обращении к ChatGPT: {str(e)}",
                "total_estimated_time": "неизвестно"
            }

# Инициализация оптимизатора
optimizer = RouteOptimizerMCP()

@server.list_tools()
async def handle_list_tools() -> List[Tool]:
    """Возвращает список доступных инструментов"""
    return [
        Tool(
            name="optimize_delivery_route",
            description="Оптимизирует маршрут доставки с учетом погодных условий, пробок и приоритетов клиентов",
            inputSchema={
                "type": "object",
                "properties": {
                    "addresses": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "address": {"type": "string"},
                                "priority": {"type": "integer", "minimum": 1, "maximum": 5}
                            },
                            "required": ["address", "priority"]
                        }
                    },
                    "weather_condition": {
                        "type": "string",
                        "enum": ["sunny", "rain", "snow", "fog"]
                    },
                    "traffic_condition": {
                        "type": "string",
                        "enum": ["light", "moderate", "heavy"]
                    },
                    "warehouse_delays": {
                        "type": "object",
                        "additionalProperties": {"type": "integer"}
                    },
                    "special_requirements": {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                },
                "required": ["addresses"]
            }
        ),
        Tool(
            name="get_route_example",
            description="Возвращает пример данных для тестирования оптимизации маршрута",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Обрабатывает вызовы инструментов"""
    try:
        if name == "optimize_delivery_route":
            result = await optimizer.optimize_route(arguments)
            return [TextContent(
                type="text",
                text=json.dumps(result, ensure_ascii=False, indent=2)
            )]
        
        elif name == "get_route_example":
            example_data = {
                "addresses": [
                    {"address": "ул. Ленина, 10, Москва", "priority": 3},
                    {"address": "пр. Мира, 25, Москва", "priority": 5},
                    {"address": "ул. Тверская, 15, Москва", "priority": 2}
                ],
                "weather_condition": "rain",
                "traffic_condition": "heavy",
                "special_requirements": ["хрупкий груз", "срочная доставка"]
            }
            return [TextContent(
                type="text",
                text=json.dumps(example_data, ensure_ascii=False, indent=2)
            )]
        
        else:
            return [TextContent(
                type="text",
                text=f"Неизвестный инструмент: {name}"
            )]
    
    except Exception as e:
        logger.error(f"Ошибка при выполнении инструмента {name}: {str(e)}")
        return [TextContent(
            type="text",
            text=f"Ошибка: {str(e)}"
        )]

@server.list_resources()
async def handle_list_resources() -> List[Resource]:
    """Возвращает список доступных ресурсов"""
    return [
        Resource(
            uri="route-optimizer://docs",
            name="Документация по оптимизации маршрутов",
            description="Документация по использованию системы оптимизации маршрутов доставки",
            mimeType="text/plain"
        )
    ]

@server.read_resource()
async def handle_read_resource(uri: str) -> str:
    """Читает ресурсы"""
    if uri == "route-optimizer://docs":
        return """
# Документация по оптимизации маршрутов доставки

## Доступные инструменты:

### optimize_delivery_route
Оптимизирует маршрут доставки с учетом различных факторов:
- Адреса доставки с приоритетами (1-5)
- Погодные условия (sunny, rain, snow, fog)
- Состояние пробок (light, moderate, heavy)
- Задержки на складах
- Особые требования

### get_route_example
Возвращает пример данных для тестирования.

## Пример использования:
```json
{
  "addresses": [
    {"address": "ул. Ленина, 10, Москва", "priority": 3},
    {"address": "пр. Мира, 25, Москва", "priority": 5}
  ],
  "weather_condition": "rain",
  "traffic_condition": "heavy"
}
```
"""
    else:
        raise ValueError(f"Неизвестный ресурс: {uri}")

async def main():
    """Основная функция запуска MCP сервера"""
    logger.info("Запуск MCP сервера для оптимизации маршрутов...")
    
    # Запуск сервера через stdio
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="route-optimizer-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())
