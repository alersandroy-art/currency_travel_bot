"""Ручные тестовые GET/POST к URL из консоли: выбор режима в main()."""

from __future__ import annotations

import json
from typing import Any

import requests
from colorama import Fore, Style, init

from country_info import fetch_country, print_countries
from http_client import DEFAULT_TIMEOUT, get, post, print_error, safe_get

init(autoreset=True)

# Dog CEO API: случайное фото породы.
DOG_CEO_RANDOM_IMAGE_URL = "https://dog.ceo/api/breeds/image/random"


def _print_response(resp: requests.Response) -> None:
    """Печатает код статуса, URL после редиректов и тело ответа (длинное — обрезается)."""
    print(f"\nСтатус: {resp.status_code} {resp.reason}")
    print(f"URL (итоговый): {resp.url}")
    ct = resp.headers.get("Content-Type", "")
    if ct:
        print(f"Content-Type: {ct}")
    text = resp.text
    if len(text) > 8000:
        print("\nТело (первые 8000 символов):\n")
        print(text[:8000], "\n\n... [обрезано]")
    else:
        print("\nТело ответа:\n")
        print(text)


def test_get(url: str, *, timeout: int = DEFAULT_TIMEOUT, **kwargs: Any) -> None:
    """Отправляет GET на url и выводит результат; kwargs уходят в requests.get (headers, params и т.д.)."""
    resp, error = safe_get(url, timeout=timeout, **kwargs)
    if error:
        print_error(error, url)
    else:
        _print_response(resp)


def test_get_country(country_name: str, *, timeout: int = DEFAULT_TIMEOUT) -> None:
    """GET к REST Countries по названию страны; ответ форматируется в country_info."""
    countries, error = fetch_country(country_name, timeout)
    print_countries(countries, error)


def test_get_random_dog(*, timeout: int = DEFAULT_TIMEOUT, **kwargs: Any) -> None:
    """GET к dog.ceo: выводит ссылку на случайное изображение собаки (поле message в JSON)."""
    resp, error = safe_get(DOG_CEO_RANDOM_IMAGE_URL, timeout=timeout, **kwargs)

    if error:
        print_error(error, DOG_CEO_RANDOM_IMAGE_URL)
        return

    print(f"\nСтатус: {resp.status_code} {resp.reason}")
    try:
        data = resp.json()
    except json.JSONDecodeError:
        print(f"{Fore.RED}Ответ не JSON:{Style.RESET_ALL}\n{resp.text[:1000]}")
        return

    link = data.get("message")
    if isinstance(link, str) and link:
        print(f"{Fore.CYAN}Ссылка на изображение:{Style.RESET_ALL} {Fore.GREEN}{link}{Style.RESET_ALL}")
        if data.get("status"):
            print(f"{Fore.YELLOW}status:{Style.RESET_ALL} {data.get('status')}")
    else:
        print(f"{Fore.YELLOW}Тело ответа:{Style.RESET_ALL} {data}")


def test_post(
    url: str,
    *,
    json_body: Any | None = None,
    data: Any | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    **kwargs: Any,
) -> None:
    """Отправляет POST: json_body — словарь в JSON-теле, data — как форма; kwargs — как у requests.post."""
    try:
        resp = post(url, json_body=json_body, data=data, timeout=timeout, **kwargs)
        _print_response(resp)
    except Exception as e:
        print_error(e, url)


def parse_json_line(line: str) -> Any | None:
    """Читает одну строку из консоли как JSON; если строка пустая — без тела (None)."""
    line = line.strip()
    if not line:
        return None
    return json.loads(line)


def print_menu() -> None:
    """Выводит пункты меню в консоль."""
    line = "=" * 48
    print()
    print(line)
    print("  Тест HTTP — выберите действие")
    print(line)
    print("  1 — GET запрос (любой URL)")
    print("  2 — GET запрос по стране (Название страны)")
    print("  3 — POST запрос (тело: JSON в одной строке)")
    print("  4 — Случайная собака")
    print("  q — выход")
    print(line)
    print()


def main() -> None:
    """Меню в цикле: GET по URL, страна, POST, случайная собака; при POST — строка JSON для тела."""
    while True:
        print_menu()
        choice = input("Ваш выбор (1 / 2 / 3 / 4 / q): ").strip().lower()
        if choice in ("q", "quit", "exit"):
            print("Выход.\n")
            break
        if choice not in ("1", "2", "3", "4"):
            print("Неверный выбор. Введите 1, 2, 3, 4 или q.\n")
            continue

        if choice == "4":
            test_get_random_dog()
            print()
            continue

        if choice == "2":
            country = input("Название страны (латиницей или кириллицей): ").strip()
            if not country:
                print("Название пустое, пропуск.\n")
                continue
            test_get_country(country)
            print()
            continue

        url = input("URL: ").strip()
        if not url:
            print("URL пустой, пропуск.\n")
            continue

        if choice == "1":
            test_get(url)
        else:
            raw = input("Тело POST как JSON (одна строка) или пусто: ")
            test_post(url, json_body=parse_json_line(raw))
        print()


if __name__ == "__main__":
    main()