import requests
import json
import os
import time


def get_currency_rates(base: str) -> dict:
    url = f"https://open.er-api.com/v6/latest/{base}"
    response = requests.get(url)

    if response.status_code != 200:
        raise Exception(f"Ошибка получения данных с API: {response.status_code}")

    return response.json()


def save_to_file(data: dict, path: str = "currency_rate.json"):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def read_from_file(path: str = "currency_rate.json") -> dict:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def is_file_fresh(path: str = "currency_rate.json", max_age: int = 86400) -> bool:
    if not os.path.exists(path):
        return False

    file_time = os.path.getmtime(path)
    return (time.time() - file_time) < max_age


if __name__ == "__main__":
    base = "USD"

    if is_file_fresh():
        data = read_from_file()
    else:
        data = get_currency_rates(base)
        save_to_file(data)

    rates = data.get("rates", {})

    print(f"Base: {base}")
    print(f"RUB: {rates.get('RUB')}")
    print(f"EUR: {rates.get('EUR')}")
    print(f"GBP: {rates.get('GBP')}")