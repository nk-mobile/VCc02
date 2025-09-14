#!/usr/bin/env python3
"""
Упрощенный MCP Server для оптимизации маршрутов доставки
Использует простой HTTP подход вместо stdio
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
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

# FastAPI приложение для MCP сервера
app = FastAPI(title="Route Optimizer MCP Server", version="1.0.0")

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

# Модели данных
class Address(BaseModel):
    address: str
    priority: int = 1

class DeliveryRequest(BaseModel):
    addresses: List[Address]
    weather_condition: Optional[str] = None
    traffic_condition: Optional[str] = None
    warehouse_delays: Optional[Dict[str, int]] = None
    special_requirements: Optional[List[str]] = None

# MCP инструменты как HTTP endpoints
@app.post("/mcp/optimize_delivery_route")
async def mcp_optimize_delivery_route(request: DeliveryRequest):
    """MCP инструмент: оптимизация маршрута доставки"""
    try:
        data = {
            "addresses": [{"address": addr.address, "priority": addr.priority} for addr in request.addresses],
            "weather_condition": request.weather_condition,
            "traffic_condition": request.traffic_condition,
            "warehouse_delays": request.warehouse_delays,
            "special_requirements": request.special_requirements
        }
        
        result = await optimizer.optimize_route(data)
        return result
        
    except Exception as e:
        logger.error(f"Ошибка в MCP инструменте optimize_delivery_route: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/mcp/get_route_example")
async def mcp_get_route_example():
    """MCP инструмент: получение примера данных"""
    return {
        "addresses": [
            {"address": "ул. Ленина, 10, Москва", "priority": 3},
            {"address": "пр. Мира, 25, Москва", "priority": 5},
            {"address": "ул. Тверская, 15, Москва", "priority": 2}
        ],
        "weather_condition": "rain",
        "traffic_condition": "heavy",
        "special_requirements": ["хрупкий груз", "срочная доставка"]
    }

@app.get("/mcp/docs")
async def mcp_docs():
    """MCP ресурс: документация"""
    return {
        "title": "Документация по оптимизации маршрутов доставки",
        "content": """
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
    }

@app.get("/health")
async def health_check():
    """Проверка состояния MCP сервера"""
    return {"status": "healthy", "service": "mcp-server"}

@app.get("/")
async def root():
    """Корневой endpoint"""
    return {
        "message": "Route Optimizer MCP Server",
        "version": "1.0.0",
        "endpoints": {
            "optimize": "/mcp/optimize_delivery_route",
            "example": "/mcp/get_route_example",
            "docs": "/mcp/docs",
            "health": "/health"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5001)
