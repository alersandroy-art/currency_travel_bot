import storage


def test_storage_save_load_delete(tmp_path, monkeypatch):
    # Перенаправляем файл данных в временную папку
    file = tmp_path / "User_Data.json"
    monkeypatch.setattr(storage, "USER_DATA_FILE", file)

    # Начальное состояние
    assert not file.exists()

    # Сохранение пользователя
    storage.save_user(1, {
        "city": "TestCity",
        "lat": 1.0,
        "lon": 2.0,
        "notifications": {"enabled": True, "interval_h": 1}
    })

    assert file.exists()
    assert storage.user_exists(1) is True

    # Чтение
    data = storage.load_user(1)
    assert data["city"] == "TestCity"

    # Список пользователей
    assert storage.get_all_users() == [1]

    # Удаление
    assert storage.delete_user(1) is True
    assert storage.user_exists(1) is False
    assert storage.get_all_users() == []
