"""Базовый HTTP-клиент с обработкой статусов и таймаутов."""

from __future__ import annotations

from typing import Any

import requests
from colorama import Fore, Style


DEFAULT_TIMEOUT = 30


class HTTPError(Exception):
    """Исключение при ошибке HTTP (статус не 2xx)."""

    def __init__(self, status_code: int, reason: str, url: str):
        self.status_code = status_code
        self.reason = reason
        self.url = url
        super().__init__(f"HTTP {status_code} {reason} для {url}")


def get(
    url: str,
    params: dict[str, Any] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    **kwargs: Any,
) -> requests.Response:
    """
    Выполняет GET-запрос с базовой проверкой статуса.

    Args:
        url: URL запроса
        params: Параметры запроса (query string)
        timeout: Таймаут в секундах
        **kwargs: Дополнительные параметры requests.get

    Returns:
        requests.Response: Объект ответа

    Raises:
        HTTPError: Если статус-код не 2xx
    """
    resp = requests.get(url, params=params, timeout=timeout, **kwargs)

    if not resp.ok:
        raise HTTPError(resp.status_code, resp.reason, resp.url)

    return resp


def post(
    url: str,
    json_body: Any | None = None,
    data: Any | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    **kwargs: Any,
) -> requests.Response:
    """
    Выполняет POST-запрос с базовой проверкой статуса.

    Args:
        url: URL запроса
        json_body: JSON-тело запроса
        data: Данные формы
        timeout: Таймаут в секундах
        **kwargs: Дополнительные параметры requests.post

    Returns:
        requests.Response: Объект ответа

    Raises:
        HTTPError: Если статус-код не 2xx
    """
    resp = requests.post(url, json=json_body, data=data, timeout=timeout, **kwargs)

    if not resp.ok:
        raise HTTPError(resp.status_code, resp.reason, resp.url)

    return resp


def safe_get(
    url: str,
    params: dict[str, Any] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    **kwargs: Any,
) -> tuple[requests.Response | None, Exception | None]:
    """
    Безопасный GET-запрос — перехватывает исключения.

    Returns:
        tuple[Response | None, Exception | None]: (ответ, ошибка)
    """
    try:
        resp = get(url, params=params, timeout=timeout, **kwargs)
        return resp, None
    except Exception as e:
        return None, e


def safe_post(
    url: str,
    json_body: Any | None = None,
    data: Any | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    **kwargs: Any,
) -> tuple[requests.Response | None, Exception | None]:
    """
    Безопасный POST-запрос — перехватывает исключения.

    Returns:
        tuple[Response | None, Exception | None]: (ответ, ошибка)
    """
    try:
        resp = post(url, json_body=json_body, data=data, timeout=timeout, **kwargs)
        return resp, None
    except Exception as e:
        return None, e


def print_error(exc: Exception, url: str | None = None) -> None:
    """Выводит информацию об ошибке в консоль."""
    if isinstance(exc, HTTPError):
        print(f"{Fore.RED}HTTP ошибка {exc.status_code} {exc.reason}{Style.RESET_ALL}")
        if url or exc.url:
            print(f"{Fore.YELLOW}URL:{Style.RESET_ALL} {url or exc.url}")
    elif isinstance(exc, requests.exceptions.Timeout):
        print(f"{Fore.RED}Таймаут: превышено время ожидания ответа{Style.RESET_ALL}")
    elif isinstance(exc, requests.exceptions.ConnectionError):
        print(f"{Fore.RED}Ошибка соединения: {exc}{Style.RESET_ALL}")
    else:
        print(f"{Fore.RED}Ошибка: {exc}{Style.RESET_ALL}")