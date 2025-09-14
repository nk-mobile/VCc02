#!/usr/bin/env python3
"""
MCP Client для взаимодействия с MCP сервером оптимизации маршрутов
Использует HTTP API вместо stdio
"""

import asyncio
import json
import logging
import httpx
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class RouteOptimizerMCPClient:
    """MCP клиент для взаимодействия с сервером оптимизации маршрутов"""
    
    def __init__(self, server_url: str = "http://mcp-server:5001"):
        self.server_url = server_url
        self.connected = False
    
    async def connect(self):
        """Подключается к MCP серверу"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.server_url}/health", timeout=5.0)
                if response.status_code == 200:
                    self.connected = True
                    logger.info("Успешно подключились к MCP серверу")
                    return True
                else:
                    logger.error(f"MCP сервер недоступен: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Ошибка подключения к MCP серверу: {str(e)}")
            return False
    
    async def disconnect(self):
        """Отключается от MCP сервера"""
        self.connected = False
        logger.info("Отключились от MCP сервера")
    
    async def optimize_route(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Оптимизирует маршрут через MCP сервер"""
        if not self.connected:
            await self.connect()
        
        if not self.connected:
            raise RuntimeError("MCP клиент не подключен к серверу")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.server_url}/mcp/optimize_delivery_route",
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    raise ValueError(f"Ошибка MCP сервера: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Ошибка при вызове MCP инструмента: {str(e)}")
            # Fallback: возвращаем исходный порядок адресов
            return {
                "optimized_route": [addr["address"] for addr in data.get("addresses", [])],
                "explanation": f"Ошибка MCP: {str(e)}",
                "total_estimated_time": "неизвестно"
            }
    
    async def get_example_data(self) -> Dict[str, Any]:
        """Получает пример данных для тестирования"""
        if not self.connected:
            await self.connect()
        
        if not self.connected:
            raise RuntimeError("MCP клиент не подключен к серверу")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.server_url}/mcp/get_route_example",
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    raise ValueError(f"Ошибка MCP сервера: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Ошибка при получении примера данных: {str(e)}")
            # Fallback: возвращаем статический пример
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
    
    async def list_available_tools(self) -> list:
        """Возвращает список доступных инструментов"""
        return [
            "optimize_delivery_route",
            "get_route_example"
        ]

# Глобальный экземпляр клиента
mcp_client = RouteOptimizerMCPClient()

async def get_mcp_client() -> RouteOptimizerMCPClient:
    """Возвращает подключенный MCP клиент"""
    if not mcp_client.connected:
        await mcp_client.connect()
    return mcp_client
