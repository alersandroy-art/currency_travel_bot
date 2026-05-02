from pathlib import Path
from storage import USER_DATA_FILE, load_user, save_user, delete_user, user_exists, get_all_users


def demo():
    print("Путь к файлу данных:", USER_DATA_FILE)

    # Резервируем существующий файл, если он есть
    backup = None
    if USER_DATA_FILE.exists():
        backup = USER_DATA_FILE.with_suffix('.bak.json')
        USER_DATA_FILE.replace(backup)
        print("Создан бэкап:", backup)

    try:
        # Сохраняем двух пользователей
        save_user(123, {
            "city": "Moscow",
            "lat": 55.75,
            "lon": 37.61,
            "notifications": {"enabled": True, "interval_h": 2}
        })
        save_user(456, {
            "city": "Saint Petersburg",
            "lat": 59.93,
            "lon": 30.36,
            "notifications": {"enabled": False, "interval_h": 0}
        })

        print("Сохранённые ID пользователей:", get_all_users())

        # Чтение пользователя
        print("Данные пользователя 123:", load_user(123))

        # Проверка существования
        print("Пользователь 999 существует?:", user_exists(999))

        # Удаление пользователя
        deleted = delete_user(456)
        print("Удалён 456?:", deleted)
        print("ID после удаления:", get_all_users())

        # Показать содержимое файла
        print("Содержимое файла User_Data.json:")
        if USER_DATA_FILE.exists():
            print(USER_DATA_FILE.read_text(encoding='utf-8'))
        else:
            print('<файл не найден>')

    finally:
        # Убираем тестовый файл и восстанавливаем бэкап, если он был
        if USER_DATA_FILE.exists():
            USER_DATA_FILE.unlink()
        if backup and backup.exists():
            backup.replace(USER_DATA_FILE)
            print("Восстановлен бэкап")


if __name__ == '__main__':
    demo()
