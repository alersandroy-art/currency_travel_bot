#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI приложение для получения погоды через OpenWeather API.
Исправленная версия: адаптирована под новую сигнатуру get_coordinates()
"""

from weather_app import get_coordinates, get_weather_by_coordinates, load_cache, is_cache_fresh

def print_weather(city: str, data: dict):
    """Выводит погоду в читаемом формате."""
    temp = data['main']['temp']
    desc = data['weather'][0]['description']
    print(f"Погода в {city}: {temp}°C, {desc}")

def get_city_input() -> str:
    """Получает ввод города с проверкой."""
    while True:
        city = input("Пожалуйста, введите название города: ").strip()
        if city:
            return city
        print("Название города не может быть пустым. Попробуйте снова.")

def get_coordinates_input() -> tuple[float, float]:
    """Получает ввод координат с проверкой."""
    while True:
        try:
            lat_str = input("Пожалуйста, введите широту (lat, например 55.7558): ").strip()
            if not lat_str:
                print("Широта не может быть пустой.")
                continue
            lat = float(lat_str)
            if not (-90 <= lat <= 90):
                print("Широта должна быть между -90 и 90.")
                continue
            lon_str = input("Пожалуйста, введите долготу (lon, например 37.6176): ").strip()
            if not lon_str:
                print("Долгота не может быть пустой.")
                continue
            lon = float(lon_str)
            if not (-180 <= lon <= 180):
                print("Долгота должна быть между -180 и 180.")
                continue
            return lat, lon
        except ValueError:
            print("Неверный формат числа. Введите числовые значения.")

def handle_weather_request(city: str, lat: float, lon: float):
    """Обрабатывает запрос погоды и предлагает кэш при ошибке."""
    data = get_weather_by_coordinates(city, lat, lon)
    if data:
        print_weather(city, data)
    else:
        cache = load_cache()
        if cache and is_cache_fresh(cache):
            ans = input("Показать последние сохранённые данные? (y/n): ").strip().lower()
            if ans == 'y':
                print_weather(cache["city"], cache["data"])
        else:
            print("Нет свежих данных в кэше.")

def main():
    """Основной цикл CLI."""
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
            # Новая сигнатура get_coordinates возвращает кортеж (lat, lon) или None
            coords = get_coordinates(city_name, limit=1)
            if coords is None:
                print(f"Город '{city_name}' не найден или ошибка API.")
                continue
            lat, lon = coords
            handle_weather_request(city_name, lat, lon)
        elif choice == "2":
            lat, lon = get_coordinates_input()
            city = f"координат ({lat:.4f}, {lon:.4f})"
            handle_weather_request(city, lat, lon)
        else:
            print("Неверный выбор. Пожалуйста, выберите 0, 1 или 2.")

if __name__ == "__main__":
    main()