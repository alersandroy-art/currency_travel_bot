#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для хранения данных пользователей в JSON файле.
"""

import json
from pathlib import Path

USER_DATA_FILE = Path("User_Data.json")


def _load_all_data() -> dict:
    """
    Загружает все данные из файла.

    Returns:
        Словарь с данными всех пользователей или пустой словарь.
    """
    if not USER_DATA_FILE.exists():
        return {}
    
    try:
        with open(USER_DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def _save_all_data(data: dict) -> None:
    """
    Сохраняет все данные в файл.

    Args:
        data: Словарь с данными всех пользователей.
    """
    with open(USER_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def load_user(user_id: int) -> dict:
    """
    Загружает данные пользователя по ID.

    Args:
        user_id: Уникальный идентификатор пользователя.

    Returns:
        Словарь с данными пользователя или пустой словарь, если пользователь не найден.
        Формат: {"city": "...", "lat": ..., "lon": ..., "notifications": {"enabled": true, "interval_h": 2}}
    """
    all_data = _load_all_data()
    return all_data.get(str(user_id), {})


def save_user(user_id: int, data: dict) -> None:
    """
    Сохраняет данные пользователя по ID.

    Args:
        user_id: Уникальный идентификатор пользователя.
        data: Словарь с данными пользователя.
            Ожидаемый формат:
            {
                "city": str,
                "lat": float,
                "lon": float,
                "notifications": {
                    "enabled": bool,
                    "interval_h": int
                }
            }
    """
    all_data = _load_all_data()
    all_data[str(user_id)] = data
    _save_all_data(all_data)


def delete_user(user_id: int) -> bool:
    """
    Удаляет данные пользователя по ID.

    Args:
        user_id: Уникальный идентификатор пользователя.

    Returns:
        True если пользователь был удалён, False если пользователь не существовал.
    """
    all_data = _load_all_data()
    if str(user_id) in all_data:
        del all_data[str(user_id)]
        _save_all_data(all_data)
        return True
    return False


def user_exists(user_id: int) -> bool:
    """
    Проверяет, существует ли пользователь.

    Args:
        user_id: Уникальный идентификатор пользователя.

    Returns:
        True если пользователь существует, False иначе.
    """
    all_data = _load_all_data()
    return str(user_id) in all_data


def get_all_users() -> list[int]:
    """
    Получает список всех ID пользователей.

    Returns:
        Список идентификаторов пользователей.
    """
    all_data = _load_all_data()
    return [int(uid) for uid in all_data.keys()]