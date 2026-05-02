#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для работы с API OpenWeather: получение координат и погоды с кэшированием.
"""

import os
import requests
import time
import json
import datetime
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()
API_KEY = os.getenv("API_KEY")

def safe_get(url: str) -> requests.Response | None:
    """
    Безопасный HTTP GET запрос с retry логикой.

    Повторы: 0, 1, 2, 4 секунды.
    Retry при: 429, timeout, connection error, request exception.
    """
    delays = [0, 1, 2, 4]
    for attempt, delay in enumerate(delays, 1):
        if delay > 0:
            time.sleep(delay)
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 429:
                if attempt < len(delays):
                    continue
                else:
                    print("Ошибка: Превышен лимит запросов (429).")
                    return None
            return response
        except requests.exceptions.Timeout:
            if attempt < len(delays):
                continue
            else:
                print("Ошибка: Таймаут запроса.")
                return None
        except requests.exceptions.ConnectionError:
            if attempt < len(delays):
                continue
            else:
                print("Ошибка: Проблема с подключением.")
                return None
        except requests.exceptions.RequestException as e:
            if attempt < len(delays):
                continue
            else:
                print(f"Ошибка запроса: {str(e)}")
                return None
    return None

def save_cache(city: str, lat: float, lon: float, data: dict):
    """Сохраняет данные погоды в кэш-файл."""
    cache = {
        "city": city,
        "lat": lat,
        "lon": lon,
        "fetched_at": datetime.datetime.now().isoformat(),
        "data": data
    }
    with open("weather_cache.json", "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=4)

def load_cache() -> dict | None:
    """Загружает данные из кэш-файла."""
    try:
        with open("weather_cache.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None

def is_cache_fresh(cache: dict, max_hours: int = 3) -> bool:
    """Проверяет, свежий ли кэш (меньше max_hours часов)."""
    if not cache or "fetched_at" not in cache:
        return False
    fetched_at = datetime.datetime.fromisoformat(cache["fetched_at"])
    now = datetime.datetime.now()
    return (now - fetched_at).total_seconds() < max_hours * 3600

def get_coordinates(city: str, limit: int = 1) -> tuple[float, float] | None:
    """
    Получает координаты города через OpenWeather Geocoding API.

    Args:
        city: Название города для поиска.
        limit: Максимальное количество результатов (используется для выбора первого).

    Returns:
        Кортеж (lat, lon) для первого найденного города или None при ошибке/отсутствии города.
    """
    if not city.strip():
        print("Ошибка: Название города не может быть пустым.")
        return None
    
    url = f"https://api.openweathermap.org/geo/1.0/direct?q={city}&limit={limit}&appid={API_KEY}&lang=ru"
    response = safe_get(url)
    
    if response is None:
        return None
    
    if response.status_code == 401:
        print("Ошибка: Неверный API ключ.")
        return None
    elif response.status_code == 429:
        print("Ошибка: Превышен лимит запросов.")
        return None
    elif response.status_code >= 400:
        print(f"Ошибка геокодинга: HTTP {response.status_code}")
        return None
    elif response.status_code >= 500:
        print(f"Ошибка сервера: HTTP {response.status_code}")
        return None
    
    try:
        data = response.json()
    except (json.JSONDecodeError, ValueError):
        print("Ошибка: Некорректный ответ от API.")
        return None
    
    if not data:
        print(f"Ошибка: Город '{city}' не найден.")
        return None
    
    try:
        first_result = data[0]
        lat = first_result.get("lat")
        lon = first_result.get("lon")
        
        if lat is None or lon is None:
            print(f"Ошибка: Не удалось получить координаты для '{city}'.")
            return None
        
        return (float(lat), float(lon))
    except (KeyError, TypeError, ValueError) as e:
        print(f"Ошибка: Некорректный формат ответа API.")
        return None

def get_weather_by_coordinates(city: str, lat: float, lon: float) -> dict:
    """
    Получает данные погоды по координатам через OpenWeather Current Weather API.

    Сохраняет данные в кэш при успехе.
    Возвращает dict данных или пустой dict при ошибке.
    """
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric&lang=ru"
    response = safe_get(url)
    
    if response is None:
        return {}
    
    if response.status_code == 401:
        print("Ошибка: Неверный API ключ.")
        return {}
    elif response.status_code == 429:
        print("Ошибка: Превышен лимит запросов.")
        return {}
    elif response.status_code == 404:
        print("Ошибка: Местоположение не найдено.")
        return {}
    elif response.status_code >= 400:
        print(f"Ошибка погоды: HTTP {response.status_code}")
        return {}
    elif response.status_code >= 500:
        print(f"Ошибка сервера: HTTP {response.status_code}")
        return {}
    
    try:
        data = response.json()
        save_cache(city, lat, lon, data)
        return data
    except (json.JSONDecodeError, ValueError):
        print("Ошибка: Некорректный ответ от API.")
        return {}


def get_current_weather(lat: float, lon: float) -> dict:
    """
    Получает текущую погоду по координатам через Current Weather API.

    Args:
        lat: Широта.
        lon: Долгота.

    Returns:
        Полный словарь ответа API или пустой словарь при ошибке.
    """
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric&lang=ru"
    response = safe_get(url)
    
    if response is None:
        return {}
    
    if response.status_code == 401:
        print("Ошибка: Неверный API ключ.")
        return {}
    elif response.status_code == 429:
        print("Ошибка: Превышен лимит запросов.")
        return {}
    elif response.status_code == 404:
        print("Ошибка: Местоположение не найдено.")
        return {}
    elif response.status_code >= 400:
        print(f"Ошибка погоды: HTTP {response.status_code}")
        return {}
    elif response.status_code >= 500:
        print(f"Ошибка сервера: HTTP {response.status_code}")
        return {}
    
    try:
        return response.json()
    except (json.JSONDecodeError, ValueError):
        print("Ошибка: Некорректный ответ от API.")
        return {}


def get_forecast_5d3h(lat: float, lon: float) -> list[dict]:
    """
    Получает 5-дневный прогноз погоды (с интервалом 3 часа) через Forecast API.

    Args:
        lat: Широта.
        lon: Долгота.

    Returns:
        Список словарей с прогнозами на 3 часа или пустой список при ошибке.
    """
    url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}&units=metric&lang=ru"
    response = safe_get(url)
    
    if response is None:
        return []
    
    if response.status_code == 401:
        print("Ошибка: Неверный API ключ.")
        return []
    elif response.status_code == 429:
        print("Ошибка: Превышен лимит запросов.")
        return []
    elif response.status_code == 404:
        print("Ошибка: Местоположение не найдено.")
        return []
    elif response.status_code >= 400:
        print(f"Ошибка прогноза: HTTP {response.status_code}")
        return []
    elif response.status_code >= 500:
        print(f"Ошибка сервера: HTTP {response.status_code}")
        return []
    
    try:
        data = response.json()
        return data.get("list", [])
    except (json.JSONDecodeError, ValueError):
        print("Ошибка: Некорректный ответ от API.")
        return []


def get_air_pollution(lat: float, lon: float) -> dict:
    """
    Получает текущие данные о загрязнении воздуха через Air Pollution API.

    Args:
        lat: Широта.
        lon: Долгота.

    Returns:
        Словарь с компонентами загрязнения (data["list"][0]["components"]) или пустой словарь при ошибке.
    """
    url = f"https://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
    response = safe_get(url)
    
    if response is None:
        return {}
    
    if response.status_code == 401:
        print("Ошибка: Неверный API ключ.")
        return {}
    elif response.status_code == 429:
        print("Ошибка: Превышен лимит запросов.")
        return {}
    elif response.status_code == 404:
        print("Ошибка: Местоположение не найдено.")
        return {}
    elif response.status_code >= 400:
        print(f"Ошибка загрязнения воздуха: HTTP {response.status_code}")
        return {}
    elif response.status_code >= 500:
        print(f"Ошибка сервера: HTTP {response.status_code}")
        return {}
    
    try:
        data = response.json()
        air_list = data.get("list", [])
        if not air_list:
            return {}
        return air_list[0].get("components", {})
    except (json.JSONDecodeError, ValueError, KeyError, TypeError):
        print("Ошибка: Некорректный ответ от API.")
        return {}


def get_city_name_by_coords(lat: float, lon: float) -> str | None:
    """Обратное геокодирование: возвращает название города по координатам или None."""
    url = f"https://api.openweathermap.org/geo/1.0/reverse?lat={lat}&lon={lon}&limit=1&appid={API_KEY}&lang=ru"
    response = safe_get(url)
    if response is None:
        return None
    if response.status_code >= 400:
        return None
    try:
        data = response.json()
    except (json.JSONDecodeError, ValueError):
        return None
    if not data:
        return None
    try:
        first = data[0]
        name = first.get('name')
        state = first.get('state')
        country = first.get('country')
        parts = [p for p in (name, state, country) if p]
        return ", ".join(parts) if parts else None
    except (KeyError, TypeError, IndexError):
        return None


def analyze_air_pollution(components: dict, extended: bool = False) -> dict:
    """
    Анализирует компоненты загрязнения воздуха и определяет индекс AQI.

    Использует упрощённую шкалу на основе PM2.5 (приближение к OpenWeather AQI):
        AQI 1: Good - PM2.5 от 0 до 20
        AQI 2: Fair - PM2.5 от 20 до 80
        AQI 3: Moderate - PM2.5 от 80 до 250
        AQI 4: Poor - PM2.5 от 250 до 350
        AQI 5: Very Poor - PM2.5 > 350

    Args:
        components: Словарь компонентов загрязнения (из get_air_pollution).
        extended: Если True, добавляет детальную информацию по каждому веществу.

    Returns:
        Словарь с анализом:
        {
            "aqi": int | None,
            "level": str,
            "description": str,
            "components": components,
            "details": dict (только при extended=True)
        }
    """
    pm25 = components.get("pm2_5")
    
    if pm25 is None:
        return {
            "aqi": None,
            "level": "Неизвестно",
            "description": "Данные о PM2.5 отсутствуют.",
            "components": components
        }
    
    # Определение AQI на основе PM2.5
    if pm25 <= 20:
        aqi = 1
        level = "Хорошо"
        description = "Качество воздуха хорошее. Загрязнение отсутствует или минимально."
    elif pm25 <= 80:
        aqi = 2
        level = "Приемлемо"
        description = "Качество воздуха приемлемое. Возможны незначительные риски для чувствительных людей."
    elif pm25 <= 250:
        aqi = 3
        level = "Умеренно"
        description = "Умеренное качество воздуха. Возможны риски для людей с респираторными заболеваниями."
    elif pm25 <= 350:
        aqi = 4
        level = "Плохо"
        description = "Плохое качество воздуха. Возможны серьёзные риски для здоровья."
    else:
        aqi = 5
        level = "Очень плохо"
        description = "Очень плохое качество воздуха. Опасно для всех групп населения."
    
    result = {
        "aqi": aqi,
        "level": level,
        "description": description,
        "components": components
    }
    
    if extended:
        details = {
            "pm2_5": {
                "value": components.get("pm2_5"),
                "unit": "µg/m³",
                "description": "Мелкодисперсные частицы (диаметр ≤ 2.5 мкм). Опасны, так как проникают глубоко в лёгкие."
            },
            "pm10": {
                "value": components.get("pm10"),
                "unit": "µg/m³",
                "description": "Взвешенные частицы (диаметр ≤ 10 мкм). Раздражают дыхательные пути."
            },
            "o3": {
                "value": components.get("o3"),
                "unit": "µg/m³",
                "description": "Озон. Может вызывать респираторные проблемы при высоких концентрациях."
            },
            "no2": {
                "value": components.get("no2"),
                "unit": "µg/m³",
                "description": "Диоксид азота. Основной компонент выхлопных газов, раздражает лёгкие."
            },
            "so2": {
                "value": components.get("so2"),
                "unit": "µg/m³",
                "description": "Диоксид серы. Вызывает раздражение дыхательных путей."
            },
            "co": {
                "value": components.get("co"),
                "unit": "µg/m³",
                "description": "Оксид углерода. Снижает доставку кислорода к тканям."
            }
        }
        result["details"] = details
    
    return result


def print_air_quality_block(city: str, aqi, level: str, desc: str, components: dict):
    """Печатает блок качества воздуха в табличном виде, похожий на vozduh.jpg."""
    print(f"\nПараметры воздуха в {city}:")
    if aqi is not None:
        print(f"AQI: {aqi} — {level} — {desc}")
    else:
        print(f"Качество воздуха: {level} — {desc}")

    norms = {
        "pm2_5": (25.0, "PM2.5"),
        "pm10": (50.0, "PM10"),
        "o3": (100.0, "O3"),
        "no2": (40.0, "NO2"),
        "so2": (20.0, "SO2"),
        "co": (10000.0, "CO")
    }

    # Заголовок таблицы
    print("+----------+-----------+---------+-----------------+")
    print("| Параметр | Значение  | Норма   | Статус          |")
    print("+----------+-----------+---------+-----------------+")

    for key, (norm, label) in norms.items():
        val = components.get(key)
        if val is None:
            row_val = "-"
            status = "нет данных"
        else:
            try:
                val_f = float(val)
            except (TypeError, ValueError):
                row_val = str(val)
                status = "неизвестно"
            else:
                row_val = f"{val_f:.1f}"
                if val_f <= norm:
                    status = "в пределах нормы"
                else:
                    pct = val_f / norm * 100 if norm > 0 else 0
                    status = f"превышение {pct:.0f}%"

        # Ограничим ширину колонок и выведем строку
        print(f"| {label:8} | {row_val:9} | ≤{norm:6.0f} | {status:15} |")

    print("+----------+-----------+---------+-----------------+")


def print_weather(city: str, data: dict, place_name: str | None = None):
    """Выводит погоду в читаемом формате (совместимо с weather.py).

    Если `place_name` задан, он будет добавлен перед значением температуры
    — полезно при запросе по координатам, чтобы показать имя города.
    """
    try:
        temp = data['main']['temp']
        desc = data['weather'][0]['description']
        if place_name:
            print(f"Погода в {city}: {place_name} {temp}°C, {desc}")
        else:
            print(f"Погода в {city}: {temp}°C, {desc}")
    except Exception:
        print("Не удалось обработать данные погоды для вывода.")


def get_city_input() -> str:
    """Получает ввод города с проверкой."""
    while True:
        city = input("Пожалуйста, введите название города: ").strip()
        if city:
            return city
        print("Название города не может быть пустым. Попробуйте снова.")


def get_coordinates_input() -> tuple[float, float]:
    """Получает ввод координат с проверкой.

    Принимает ввод в формате: "55.7558, 37.6176" (широта, долгота).
    """
    while True:
        s = input("Пожалуйста, введите широту и долготу через запятую (например 55.7558, 37.6176): ").strip()
        if not s:
            print("Ввод не может быть пустым.")
            continue
        parts = [p.strip() for p in s.split(',') if p.strip()]
        if len(parts) != 2:
            print("Ожидается два числа, разделённых запятой. Попробуйте снова.")
            continue
        try:
            lat = float(parts[0])
            lon = float(parts[1])
        except ValueError:
            print("Неверный формат числа. Введите числа в формате 55.7558, 37.6176.")
            continue

        if not (-90 <= lat <= 90):
            print("Широта должна быть между -90 и 90.")
            continue
        if not (-180 <= lon <= 180):
            print("Долгота должна быть между -180 и 180.")
            continue

        return lat, lon


def handle_weather_request(city: str, lat: float, lon: float, place_name: str | None = None):
    """Обрабатывает запрос погоды и параметры воздуха; предлагает кэш при ошибке."""
    data = get_weather_by_coordinates(city, lat, lon)
    if data:
        print_weather(city, data, place_name)
    else:
        cache = load_cache()
        if cache and is_cache_fresh(cache):
            ans = input("Показать последние сохранённые данные? (y/n): ").strip().lower()
            if ans == 'y':
                print_weather(cache["city"], cache["data"], None)
        else:
            print("Нет свежих данных в кэше.")

    # Получаем и выводим параметры воздуха
    components = get_air_pollution(lat, lon)
    if components:
        analysis = analyze_air_pollution(components, extended=True)
        aqi = analysis.get("aqi")
        level = analysis.get("level")
        desc = analysis.get("description")
        print_air_quality_block(city, aqi, level, desc, analysis.get("components", {}))
    else:
        print("Данные о загрязнении воздуха недоступны.")


def main():
    """Основной цикл CLI для `weather_app.py` (совместим с `weather.py`)."""
    print("Добро пожаловать в приложение погоды!")
    while True:
        print("\nМеню:")
        print("1 — Узнать погоду по городу")
        print("2 — Узнать погоду по координатам")
        print("0 — Выход")
        choice = input("Выберите опцию (0-2): ").strip()

        if choice == "0":
            print("Спасибо за использование! До свидания.")
            break
        elif choice == "1":
            city_name = get_city_input()
            coords = get_coordinates(city_name, limit=1)
            if coords is None:
                print(f"Город '{city_name}' не найден или ошибка API.")
                continue
            lat, lon = coords
            handle_weather_request(city_name, lat, lon)
        elif choice == "2":
            lat, lon = get_coordinates_input()
            city = f"координат ({lat:.4f}, {lon:.4f})"
            place_name = get_city_name_by_coords(lat, lon)
            handle_weather_request(city, lat, lon, place_name)
        else:
            print("Неверный выбор. Пожалуйста, выберите 0, 1 или 2.")


if __name__ == "__main__":
    main()