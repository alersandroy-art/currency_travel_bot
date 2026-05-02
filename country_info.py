"""Форматированный вывод ответа REST Countries (v3.1) в консоль с подсветкой colorama."""

from __future__ import annotations

import json
import sys
from typing import Any

import requests
from colorama import Fore, Style, init

from http_client import HTTPError, get, print_error

# Windows-консоль и сброс стилей после каждого фрагмента текста.
init(autoreset=True)

# REST Countries API: имя страны подставляется в конец пути.
REST_COUNTRIES_NAME_URL = "https://restcountries.com/v3.1/name"


def _configure_stdout_utf8() -> None:
    """Чтобы кириллица и символы вроде €/² не ломали вывод в cp1251."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


_configure_stdout_utf8()


def _fmt_int(n: int | float) -> str:
    """Число с пробелами в качестве разделителя групп (читаемость в RU-консоли)."""
    s = f"{int(n):,}"
    return s.replace(",", " ")


def _line(label: str, value: str) -> None:
    """Одна строка: подпись (бирюзовая) и значение (зелёное)."""
    print(f"  {Fore.CYAN}{label}:{Style.RESET_ALL} {Fore.GREEN}{value}{Style.RESET_ALL}")


def _print_country_block(data: dict[str, Any], index: int, total: int) -> None:
    """Вывод одной страны из JSON."""
    title = Fore.MAGENTA + Style.BRIGHT
    reset = Style.RESET_ALL
    header = f"=== Страна {index} из {total} ===" if total > 1 else "=== Страна ==="
    print(f"\n{title}{header}{reset}")

    name = data.get("name") or {}
    common = name.get("common", "—")
    official = name.get("official", "—")
    _line("Общее название", str(common))
    _line("Официальное название", str(official))

    cap = data.get("capital")
    if isinstance(cap, list):
        _line("Столица", ", ".join(str(c) for c in cap) if cap else "—")
    else:
        _line("Столица", str(cap) if cap else "—")

    reg = data.get("region") or "—"
    sub = data.get("subregion") or "—"
    _line("Регион", f"{reg} — {sub}")

    if "population" in data:
        _line("Население", _fmt_int(data["population"]))
    if "area" in data:
        area = data["area"]
        _line("Площадь", f"{_fmt_int(area)} км2" if isinstance(area, (int, float)) else str(area))

    cur = data.get("currencies")
    if isinstance(cur, dict) and cur:
        parts = []
        for code, info in cur.items():
            if isinstance(info, dict):
                sym = info.get("symbol", "")
                nam = info.get("name", "")
                parts.append(f"{code} ({sym}) — {nam}".strip())
            else:
                parts.append(str(info))
        _line("Валюты", "; ".join(parts))
    else:
        _line("Валюты", "—")

    lang = data.get("languages")
    if isinstance(lang, dict) and lang:
        _line("Языки", ", ".join(str(v) for v in lang.values()))
    else:
        _line("Языки", "—")

    borders = data.get("borders")
    if isinstance(borders, list) and borders:
        _line("Коды соседей (границы)", ", ".join(borders))
    else:
        _line("Границы", "нет или не указаны")

    tz = data.get("timezones")
    if isinstance(tz, list) and tz:
        _line("Часовые пояса", ", ".join(tz))

    tld = data.get("tld")
    if isinstance(tld, list) and tld:
        _line("Домены верхнего уровня", ", ".join(tld))

    latlng = data.get("latlng")
    if isinstance(latlng, list) and len(latlng) >= 2:
        _line("Координаты (шир, дол)", f"{latlng[0]}, {latlng[1]}")

    fifa = data.get("fifa")
    if fifa:
        _line("FIFA", str(fifa))

    flags = data.get("flags")
    if isinstance(flags, dict):
        png = flags.get("png")
        if png:
            _line("Флаг (png)", str(png))


def fetch_country(country_name: str, timeout: int = 30) -> tuple[list[dict[str, Any]] | None, Exception | None]:
    """
    Получает данные о стране через REST Countries API.

    Args:
        country_name: Название страны
        timeout: Таймаут запроса

    Returns:
        tuple[list[dict] | None, Exception | None]: (список стран, ошибка)
    """
    from urllib.parse import quote

    name = country_name.strip()
    url = f"{REST_COUNTRIES_NAME_URL}/{quote(name, safe='')}"

    try:
        resp = get(url, timeout=timeout)
        payload = resp.json()
        return payload if isinstance(payload, list) else [payload], None
    except Exception as e:
        return None, e


def print_countries(countries: list[dict[str, Any]] | None, error: Exception | None, url: str | None = None) -> None:
    """
    Печатает информацию о странах или ошибку.

    Args:
        countries: Список стран (словарей)
        error: Ошибка, если есть
        url: URL запроса для вывода в случае ошибки
    """
    if error:
        print_error(error, url)
        return

    if not countries:
        print(f"{Fore.YELLOW}Пустой список стран.{Style.RESET_ALL}")
        return

    total = len(countries)
    for i, item in enumerate(countries, start=1):
        if isinstance(item, dict):
            _print_country_block(item, i, total)
        else:
            print(f"{Fore.RED}Неожиданный элемент списка:{Style.RESET_ALL} {item!r}")


def print_countries_from_response(resp: requests.Response) -> None:
    """
    Разбирает ответ GET restcountries.com и печатает сведения по стране(ам).
    При ошибке HTTP или не-JSON выводит понятное сообщение.
    """
    print(f"\n{Fore.YELLOW}Статус:{Style.RESET_ALL} {resp.status_code} {resp.reason}")
    print(f"{Fore.YELLOW}URL:{Style.RESET_ALL} {resp.url}")

    if resp.status_code != 200:
        try:
            err = resp.json()
            msg = err.get("message", err) if isinstance(err, dict) else err
            print(f"{Fore.RED}Ошибка API:{Style.RESET_ALL} {msg}")
        except json.JSONDecodeError:
            snippet = resp.text[:500]
            print(f"{Fore.RED}Тело ответа (фрагмент):{Style.RESET_ALL}\n{snippet}")
        return

    try:
        payload: Any = resp.json()
    except json.JSONDecodeError:
        print(f"{Fore.RED}Не удалось разобрать JSON.{Style.RESET_ALL}")
        print(resp.text[:2000])
        return

    if isinstance(payload, list):
        if not payload:
            print(f"{Fore.YELLOW}Пустой список стран.{Style.RESET_ALL}")
            return
        total = len(payload)
        for i, item in enumerate(payload, start=1):
            if isinstance(item, dict):
                _print_country_block(item, i, total)
            else:
                print(f"{Fore.RED}Неожиданный элемент списка:{Style.RESET_ALL} {item!r}")
        return

    if isinstance(payload, dict):
        if "status" in payload and payload.get("status") != 200:
            print(f"{Fore.RED}Ошибка:{Style.RESET_ALL} {payload.get('message', payload)}")
            return
        _print_country_block(payload, 1, 1)
        return

    print(f"{Fore.RED}Неизвестный формат ответа:{Style.RESET_ALL} {type(payload).__name__}")