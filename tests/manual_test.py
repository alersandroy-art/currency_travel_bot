# Тестовый скрипт для эмуляции нажатий и проверки вывода бота
from types import SimpleNamespace
import time
import sys
import os

# Добавляем корень проекта в sys.path, чтобы импортировать модули
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import bot
import weather_app

captured = []

# Подменяем отправку сообщений — будем сохранять и печатать
original_send = bot.bot.send_message

def fake_send(chat_id, text, reply_markup=None):
    msg = {'chat_id': chat_id, 'text': text, 'reply_markup': str(type(reply_markup))}
    captured.append(msg)
    print('--- SEND_MESSAGE ---')
    print(text)
    print('--- END ---\n')
    return SimpleNamespace(message_id=1)

bot.bot.send_message = fake_send
# Подменяем answer_callback_query, чтобы не обращаться к Telegram API
original_answer = getattr(bot.bot, 'answer_callback_query', None)
def fake_answer_callback(callback_query_id, text=None, show_alert=None, url=None, cache_time=None):
    print('--- ANSWER_CALLBACK ---', text)
    return True

bot.bot.answer_callback_query = fake_answer_callback

# Подменяем методы weather_app для детерминированного вывода
def fake_get_coordinates(city):
    return (54.734, 55.9578)

def fake_get_current_weather(lat, lon):
    return {
        'main': {'temp': 10.7, 'feels_like': 10.0, 'humidity': 82, 'pressure': 1013},
        'wind': {'speed': 5},
        'weather': [{'description': 'небольшой проливной дождь'}]
    }

# Прогноз: создаём несколько пунктов на одну дату
now = int(time.time())
items = []
for h in [3, 6, 9, 12, 15, 18, 21]:
    items.append({'dt': now + h*3600, 'main': {'temp': 10 + h/3}, 'weather': [{'description': 'небольшой проливной дождь'}]})


# Подменяем функции
weather_app.get_coordinates = fake_get_coordinates
weather_app.get_current_weather = fake_get_current_weather
weather_app.get_forecast_5d3h = lambda lat, lon: items
# Подменяем данные качества воздуха для теста
weather_app.get_air_pollution = lambda lat, lon: {
    'o3': 73.06,
    'pm2_5': 12.0,
    'pm10': 20.0,
    'no2': 5.0,
    'so2': 2.0,
    'co': 100.0
}

# Эмуляция: кнопка 'Текущая погода'
uid = 12345
msg_start = SimpleNamespace(text='☀️ Текущая погода', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.weather_btn(msg_start)

# Пользователь вводит город
msg_city = SimpleNamespace(text='Уфа', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.catch_all(msg_city)

# Эмуляция: Расширенные данные
msg_adv_start = SimpleNamespace(text='📊 Расширенные данные', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.advanced_btn(msg_adv_start)
msg_city2 = SimpleNamespace(text='Уфа', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.catch_all(msg_city2)

# Эмуляция: Сравнить города
msg_cmp_start = SimpleNamespace(text='⚖️ Сравнить города', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.compare_btn(msg_cmp_start)
msg_cmp = SimpleNamespace(text='Уфа, Москва', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.catch_all(msg_cmp)

# Эмуляция: Уведомления (включение и отключение через callback)
msg_notif = SimpleNamespace(text='🔔 Уведомления', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.notifications_btn(msg_notif)
# Найдём и нажмём кнопку отключения
call_disable = SimpleNamespace(data='disable_notifications', from_user=SimpleNamespace(id=uid), id='cb1')
bot.disable_notifications_callback(call_disable)

# Эмуляция: Прогноз на 5 дней (выбор дня через callback)
msg_fc_start = SimpleNamespace(text='📅 Прогноз на 5 дней', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.forecast_btn(msg_fc_start)
msg_city3 = SimpleNamespace(text='Уфа', chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid))
bot.catch_all(msg_city3)

# Теперь смоделируем callback для первого доступного дня
# Получим ключ из кеша
cache = bot.forecasts_cache.get(uid)
if cache and 'days' in cache:
    key = list(cache['days'].keys())[0]
    call = SimpleNamespace(data=f'forecast_day:{key}', from_user=SimpleNamespace(id=uid), id='1')
    bot.forecast_day_callback(call)

# Восстанавливаем оригинал
bot.bot.send_message = original_send
if original_answer is not None:
    bot.bot.answer_callback_query = original_answer

print('\nCaptured messages count:', len(captured))
