import telebot
import os
import threading
import time
import datetime
from dotenv import load_dotenv
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

import storage
import weather_app

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("Не установлен BOT_TOKEN")

print("BOT TOKEN:", BOT_TOKEN)

bot = telebot.TeleBot(BOT_TOKEN)

pending_actions = {}
forecasts_cache = {}


# --- UI ---
def main_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(KeyboardButton('☀️ Текущая погода'), KeyboardButton('📅 Прогноз на 5 дней'))
    kb.row(KeyboardButton('📍 Отправить местоположение', request_location=True), KeyboardButton('🔔 Уведомления'))
    kb.row(KeyboardButton('⚖️ Сравнить города'), KeyboardButton('📊 Расширенные данные'))
    return kb


# --- helpers ---
def _format_current(data, place=None):
    try:
        main = data.get('main', {})
        weather = data.get('weather', [{}])[0]
        temp = main.get('temp', '?')
        feels = main.get('feels_like', '?')
        humidity = main.get('humidity', '?')
        pressure = main.get('pressure', '?')
        wind = data.get('wind', {}).get('speed', '?')
        desc = weather.get('description', '')

        place_str = str(place) if place is not None else ''
        if place_str.lower().startswith('ваш') or 'местополож' in place_str.lower():
            header = f"🌤️ {place_str}"
        else:
            header = f"🌤️ Погода в {place_str}"

        lines = [
            header,
            "",
            f"🌡️ Температура: {temp}°C",
            f"🤔 Ощущается как: {feels}°C",
            f"💧 Влажность: {humidity}%",
            f"🌬️ Ветер: {wind} м/с",
            f"📊 Давление: {pressure} гПа",
            f"☁️ {desc.capitalize()}"
        ]

        return "\n".join(lines)
    except Exception:
        return "Ошибка погоды"


def _format_advanced(data, lat=None, lon=None, place=None):
    try:
        main = data.get('main', {})
        weather = data.get('weather', [{}])[0]
        temp = main.get('temp', '?')
        feels = main.get('feels_like', '?')
        humidity = main.get('humidity', '?')
        pressure = main.get('pressure', '?')
        wind = data.get('wind', {}).get('speed', '?')
        visibility_m = data.get('visibility')
        visibility_km = f"{visibility_m/1000:.1f}" if isinstance(visibility_m, (int, float)) else '?'
        clouds = data.get('clouds', {}).get('all', '?')
        desc = weather.get('description', '').capitalize()

        sysd = data.get('sys', {})
        sunrise_ts = sysd.get('sunrise')
        sunset_ts = sysd.get('sunset')
        try:
            sunrise = datetime.datetime.fromtimestamp(sunrise_ts).strftime('%H:%M') if sunrise_ts else '?'
        except Exception:
            sunrise = '?'
        try:
            sunset = datetime.datetime.fromtimestamp(sunset_ts).strftime('%H:%M') if sunset_ts else '?'
        except Exception:
            sunset = '?'

        # UV индекс — может отсутствовать
        uvi = data.get('uvi') or data.get('current', {}).get('uvi') or '?'

        place_str = str(place) if place is not None else ''
        header = f"📊 Расширенные данные о погоде\n📍 {place_str}"

        lines = [header, "", f"🌡️ Температура: {temp}°C (ощущается как {feels}°C)", f"💧 Влажность: {humidity}%", f"📊 Давление: {pressure} гПа", f"🌬️ Ветер: {wind} м/с", f"👁️ Видимость: {visibility_km} км", f"☁️ Облачность: {clouds}%", f"🌅 Восход: {sunrise}", f"🌇 Закат: {sunset}", f"☀️ UV индекс: {uvi}"]

        # Блок качества воздуха
        if lat is not None and lon is not None:
            components = weather_app.get_air_pollution(lat, lon)
            if components:
                analysis = weather_app.analyze_air_pollution(components, extended=True)
                level = analysis.get('level', 'Неизвестно')
                desc_aq = analysis.get('description', '')
                lines.append("")
                lines.append("🏙️ Качество воздуха:")
                lines.append(f"Общий статус воздуха: {level}")
                lines.append("Превышения нормы:")

                norms = {
                    'pm2_5': (25.0, 'PM2.5'),
                    'pm10': (50.0, 'PM10'),
                    'o3': (100.0, 'O3'),
                    'no2': (40.0, 'NO2'),
                    'so2': (20.0, 'SO2'),
                    'co': (10000.0, 'CO')
                }

                for key, (_, label) in norms.items():
                    val = components.get(key)
                    if val is None:
                        continue
                    try:
                        val_f = float(val)
                        norm = norms[key][0]
                        if val_f <= norm:
                            status = 'Удовлетворительно'
                        else:
                            pct = val_f / norm * 100 if norm > 0 else 0
                            status = f'Превышение {pct:.0f}%'
                        lines.append(f"{label}: {val_f:.2f} µg/m³ - {status}")
                    except Exception:
                        lines.append(f"{label}: {val} µg/m³")
            else:
                lines.append("")
                lines.append("Данные о качестве воздуха недоступны.")

        return "\n".join(lines)
    except Exception:
        return "Ошибка получения расширённых данных"


# --- handlers ---
@bot.message_handler(commands=['start'])
def start(msg):
    bot.send_message(msg.chat.id, "Выберите действие:", reply_markup=main_menu())


@bot.message_handler(func=lambda m: m.text == '☀️ Текущая погода')
def weather_btn(msg):
    pending_actions[msg.chat.id] = 'weather'
    bot.send_message(msg.chat.id, "Введите город:")


@bot.message_handler(func=lambda m: m.text == '📅 Прогноз на 5 дней')
def forecast_btn(msg):
    pending_actions[msg.chat.id] = 'forecast'
    bot.send_message(msg.chat.id, "Введите город для прогноза:")


@bot.message_handler(func=lambda m: m.text == '🔔 Уведомления')
def notifications_btn(msg):
    uid = msg.chat.id
    user = storage.load_user(uid)
    notif = user.get('notifications', {})
    enabled = notif.get('enabled', False)

    if enabled:
        notif['enabled'] = False
        user['notifications'] = notif
        storage.save_user(uid, user)
        bot.send_message(uid, "❌ Уведомления отключены", reply_markup=main_menu())
        return

    # Включаем уведомления — берем интервал из настроек, по умолчанию 2 часа
    notif['enabled'] = True
    notif.setdefault('interval_h', 2)
    interval = notif.get('interval_h', 2)
    user['notifications'] = notif
    storage.save_user(uid, user)

    text = (
        "✅ Уведомления включены!\n\n"
        f"Вы будете получать уведомления каждые {interval} часа о важных изменениях погоды."
    )

    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton('❌ Отключить уведомления', callback_data='disable_notifications'))
    bot.send_message(uid, text, reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == '⚖️ Сравнить города')
def compare_btn(msg):
    pending_actions[msg.chat.id] = 'compare'
    bot.send_message(msg.chat.id, "Введите два города через запятую, например: Москва, Санкт-Петербург")


@bot.message_handler(func=lambda m: m.text == '📊 Расширенные данные')
def advanced_btn(msg):
    pending_actions[msg.chat.id] = 'advanced'
    bot.send_message(msg.chat.id, "Введите город для получения расширенных данных:")


@bot.message_handler(content_types=['location'])
def location_handler(msg):
    lat = msg.location.latitude
    lon = msg.location.longitude
    data = weather_app.get_current_weather(lat, lon)
    bot.send_message(msg.chat.id, _format_current(data, "Ваше местоположение"), reply_markup=main_menu())


# 💥 универсальный обработчик
@bot.message_handler(content_types=['text'])
def catch_all(msg):
    print("CATCH:", msg.text)

    uid = msg.chat.id
    action = pending_actions.get(uid)

    if not action:
        bot.send_message(uid, "Используйте меню", reply_markup=main_menu())
        return

    city = msg.text.strip()

    coords = weather_app.get_coordinates(city)
    if not coords:
        bot.send_message(uid, f"Город не найден: {city}")
        pending_actions.pop(uid, None)
        return

    lat, lon = coords

    # --- погода ---
    if action == 'weather':
        data = weather_app.get_current_weather(lat, lon)
        bot.send_message(uid, _format_current(data, city), reply_markup=main_menu())

    # --- прогноз ---
    elif action == 'forecast':
        forecast = weather_app.get_forecast_5d3h(lat, lon)

        if not forecast:
            bot.send_message(uid, "Ошибка прогноза")
            pending_actions.pop(uid, None)
            return

        # сгруппировать по дате
        days = {}
        for item in forecast:
            d = datetime.datetime.fromtimestamp(item['dt']).date()
            days.setdefault(d, []).append(item)

        # взять первые 5 дат
        dates = sorted(days.keys())[:5]

        kb = InlineKeyboardMarkup()
        # кешируем данные для callback
        forecasts_cache[uid] = {
            'city': city,
            'days': {d.isoformat(): days[d] for d in dates}
        }

        weekday_names = ['Понедельник','Вторник','Среда','Четверг','Пятница','Суббота','Воскресенье']

        for d in dates:
            items = days[d]
            temps = [it['main']['temp'] for it in items if 'main' in it]
            avg = round(sum(temps) / len(temps), 1) if temps else '?'
            wday = weekday_names[d.weekday()]
            label = f"☀️ {d.strftime('%d.%m')} - {wday} ({avg}°C)"
            kb.add(InlineKeyboardButton(label, callback_data=f"forecast_day:{d.isoformat()}"))

        header = f"Прогноз погоды на 5 дней\n📍 {city}\nВыберите день для подробного прогноза:"
        bot.send_message(uid, header, reply_markup=kb)

    # --- сравнение ---
    elif action == 'compare':
        parts = [p.strip() for p in city.split(',') if p.strip()]
        if len(parts) < 2:
            bot.send_message(uid, "Нужно два города через запятую.", reply_markup=main_menu())
            pending_actions.pop(uid, None)
            return

        c1, c2 = parts[0], parts[1]
        coords1 = weather_app.get_coordinates(c1)
        coords2 = weather_app.get_coordinates(c2)

        if not coords1 or not coords2:
            bot.send_message(uid, "Один или оба города не найдены.", reply_markup=main_menu())
            pending_actions.pop(uid, None)
            return

        d1 = weather_app.get_current_weather(*coords1)
        d2 = weather_app.get_current_weather(*coords2)

        formatted1 = _format_current(d1, c1)
        formatted2 = _format_current(d2, c2)

        s = f"Сравнение {c1} / {c2}:\n\n{formatted1}\n\n{formatted2}"
        bot.send_message(uid, s, reply_markup=main_menu())

    # --- расширенные данные ---
    elif action == 'advanced':
        data = weather_app.get_current_weather(lat, lon)
        if not data:
            bot.send_message(uid, "Ошибка получения данных.", reply_markup=main_menu())
            pending_actions.pop(uid, None)
            return
        bot.send_message(uid, _format_advanced(data, lat, lon, city), reply_markup=main_menu())

    pending_actions.pop(uid, None)


@bot.callback_query_handler(func=lambda call: call.data and call.data.startswith('forecast_day:'))
def forecast_day_callback(call):
    uid = call.from_user.id
    key = call.data.split(':', 1)[1]
    user_cache = forecasts_cache.get(uid)

    if not user_cache or 'days' not in user_cache or key not in user_cache['days']:
        bot.answer_callback_query(call.id, "Данные устарели. Повторите запрос.")
        return

    items = user_cache['days'][key]
    city = user_cache.get('city', '')
    date_str = datetime.date.fromisoformat(key).strftime('%d.%m.%Y')
    header = f"📅 Подробный прогноз на {date_str}\n📍 {city}\n"

    lines = [header]
    for it in items:
        dt = datetime.datetime.fromtimestamp(it['dt']).strftime('%H:%M')
        temp = it['main'].get('temp', '?')
        desc = it.get('weather', [{}])[0].get('description', '')
        lines.append(f"{dt}: {temp}°C, {desc}")

    text = "\n".join(lines)

    bot.answer_callback_query(call.id)
    bot.send_message(uid, text, reply_markup=main_menu())


@bot.callback_query_handler(func=lambda call: call.data == 'disable_notifications')
def disable_notifications_callback(call):
    uid = call.from_user.id
    user = storage.load_user(uid)
    notif = user.get('notifications', {})
    notif['enabled'] = False
    user['notifications'] = notif
    storage.save_user(uid, user)

    bot.answer_callback_query(call.id)
    bot.send_message(uid, "❌ Уведомления отключены", reply_markup=main_menu())


# --- background ---
def start_backgrounds():
    threading.Thread(target=lambda: None, daemon=True).start()


# --- run ---
if __name__ == '__main__':
    start_backgrounds()

    bot.delete_webhook(drop_pending_updates=True)

    print("Бот запущен")

    bot.infinity_polling(skip_pending=True, none_stop=True)