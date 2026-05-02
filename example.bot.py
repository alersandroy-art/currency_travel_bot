import telebot
import os
from dotenv import load_dotenv

# Загружаем переменные окружения из файла .env
load_dotenv()

# Получаем токен бота из переменных окружения
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
	# Если токен не задан — прекращаем выполнение с ошибкой
	raise ValueError("Не установлен BOT_TOKEN")

# 👇 ВСТАВЬТЕ ЭТИ ДВЕ СТРОКИ НИЖЕ:
print("Бот успешно запущен!")
bot.infinity_polling()

# Создаём экземпляр бота для дальнейшей регистрации обработчиков
bot = telebot.TeleBot(BOT_TOKEN)

import threading
import time
import datetime
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

import storage
import weather_app

# Временное хранилище состояний — ожидание ввода от пользователя, кеш прогнозов
pending_actions: dict[int, dict] = {}
forecasts_cache: dict[int, dict] = {}


def _format_current(data: dict, place_name: str | None = None) -> str:
	try:
		name = place_name or data.get('name') or ''
		main = data.get('main', {})
		weather = data.get('weather', [{}])[0]
		wind = data.get('wind', {})
		lines = [f"Погода в {name}: {main.get('temp')}°C, {weather.get('description')}"]
		lines.append(f"Влажность: {main.get('humidity')}%  Давление: {main.get('pressure')} hPa")
		lines.append(f"Ветер: {wind.get('speed')} м/с  Направление: {wind.get('deg')}")
		return "\n".join(lines)
	except Exception:
		return "Не удалось получить текущую погоду."


def _group_forecast_by_day(forecast_list: list[dict]) -> list[dict]:
	days: dict[str, list[dict]] = {}
	for item in forecast_list:
		dt = datetime.datetime.fromtimestamp(item.get('dt'))
		key = dt.date().isoformat()
		days.setdefault(key, []).append(item)
	result = []
	for day, items in sorted(days.items()):
		temps = [it['main']['temp'] for it in items if 'main' in it]
		descs = [it['weather'][0]['description'] for it in items if it.get('weather')]
		summary = {
			'date': day,
			'min': min(temps) if temps else None,
			'max': max(temps) if temps else None,
			'desc': max(set(descs), key=descs.count) if descs else '',
			'items': items
		}
		result.append(summary)
	return result


def _format_forecast_overview(days: list[dict]) -> str:
	lines = ["5-дневный прогноз:"]
	for i, d in enumerate(days, 1):
		lines.append(f"{i}. {d['date']}: {d['min']}°C — {d['max']}°C, {d['desc']}")
	return "\n".join(lines)


def _format_forecast_day(day: dict) -> str:
	lines = [f"Детали прогноза на {day['date']}: {day['desc']}"]
	for it in day['items']:
		dt = datetime.datetime.fromtimestamp(it['dt']).strftime('%H:%M')
		t = it['main']['temp']
		desc = it['weather'][0]['description']
		lines.append(f"{dt}: {t}°C, {desc}")
	return "\n".join(lines)


def _ensure_user_record(user_id: int):
	data = storage.load_user(user_id)
	if not data:
		storage.save_user(user_id, {})


@bot.message_handler(commands=['start'])
def cmd_start(msg):
	kb = ReplyKeyboardMarkup(resize_keyboard=True)
	kb.add(KeyboardButton('Погода (город)'))
	kb.add(KeyboardButton('Прогноз 5 дней'))
	kb.add(KeyboardButton('Отправить местоположение'), KeyboardButton('Подписаться на уведомления'))
	kb.add(KeyboardButton('Сравнить города'), KeyboardButton('Расширенные данные'))
	bot.send_message(msg.chat.id, 'Выберите действие:', reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == 'Погода (город)')
def ask_city_weather(msg):
	pending_actions[msg.chat.id] = {'action': 'weather_by_city'}
	bot.send_message(msg.chat.id, 'Введите название города:')


@bot.message_handler(func=lambda m: m.text == 'Прогноз 5 дней')
def forecast_5d_entry(msg):
	user = storage.load_user(msg.chat.id)
	if user.get('lat') and user.get('lon'):
		lat = user['lat']; lon = user['lon']
		city = user.get('city') or f"координаты ({lat},{lon})"
	else:
		pending_actions[msg.chat.id] = {'action': 'forecast_ask_city'}
		bot.send_message(msg.chat.id, 'У вас нет сохранённого местоположения. Введите название города:')
		return

	forecast_list = weather_app.get_forecast_5d3h(lat, lon)
	if not forecast_list:
		bot.send_message(msg.chat.id, 'Не удалось получить прогноз.')
		return

	days = _group_forecast_by_day(forecast_list)
	forecasts_cache[msg.chat.id] = {'city': city, 'days': days}
	text = _format_forecast_overview(days)
	ikb = InlineKeyboardMarkup()
	for i, d in enumerate(days):
		ikb.add(InlineKeyboardButton(f"{i+1}. {d['date']}", callback_data=f"forecast:{i}"))
	bot.send_message(msg.chat.id, text, reply_markup=ikb)


@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith('forecast:'))
def callback_forecast(c):
	try:
		idx = int(c.data.split(':')[1])
		cache = forecasts_cache.get(c.message.chat.id)
		if not cache:
			bot.answer_callback_query(c.id, 'Кэш прогноза устарел, повторите запрос.')
			return
		days = cache['days']
		if idx < 0 or idx >= len(days):
			bot.answer_callback_query(c.id, 'Неверный день.')
			return
		day = days[idx]
		text = _format_forecast_day(day)
		ikb = InlineKeyboardMarkup()
		ikb.add(InlineKeyboardButton('Назад', callback_data='forecast:back'))
		bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=ikb)
		bot.answer_callback_query(c.id)
	except Exception:
		bot.answer_callback_query(c.id, 'Ошибка обработки.')


@bot.callback_query_handler(func=lambda c: c.data == 'forecast:back')
def callback_forecast_back(c):
	cache = forecasts_cache.get(c.message.chat.id)
	if not cache:
		bot.answer_callback_query(c.id, 'Кэш устарел.')
		return
	text = _format_forecast_overview(cache['days'])
	ikb = InlineKeyboardMarkup()
	for i, d in enumerate(cache['days']):
		ikb.add(InlineKeyboardButton(f"{i+1}. {d['date']}", callback_data=f"forecast:{i}"))
	bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=ikb)
	bot.answer_callback_query(c.id)


@bot.message_handler(content_types=['location'])
def handle_location(msg):
	loc = msg.location
	lat = loc.latitude; lon = loc.longitude
	place = weather_app.get_city_name_by_coords(lat, lon)
	user_data = storage.load_user(msg.chat.id)
	user_data.update({'lat': lat, 'lon': lon, 'city': place})
	storage.save_user(msg.chat.id, user_data)
	data = weather_app.get_current_weather(lat, lon)
	text = _format_current(data, place)
	bot.send_message(msg.chat.id, text)


@bot.message_handler(func=lambda m: m.text == 'Подписаться на уведомления')
def toggle_notifications(msg):
	user_id = msg.chat.id
	_ensure_user_record(user_id)
	user = storage.load_user(user_id)
	notif = user.get('notifications', {})
	enabled = notif.get('enabled', False)
	notif['enabled'] = not enabled
	notif.setdefault('interval_h', 2)
	user['notifications'] = notif
	storage.save_user(user_id, user)
	bot.send_message(user_id, 'Уведомления включены' if notif['enabled'] else 'Уведомления выключены')


@bot.message_handler(func=lambda m: m.text == 'Сравнить города')
def ask_compare(msg):
	pending_actions[msg.chat.id] = {'action': 'compare_cities'}
	bot.send_message(msg.chat.id, 'Введите два города через точку с запятой, например: Москва; Санкт-Петербург')


@bot.message_handler(func=lambda m: m.text == 'Расширенные данные')
def ask_extended(msg):
	pending_actions[msg.chat.id] = {'action': 'extended'}
	bot.send_message(msg.chat.id, 'Введите город или отправьте местоположение для расширенных данных:')


@bot.message_handler(func=lambda m: True)
def catch_all(msg):
	uid = msg.chat.id
	state = pending_actions.get(uid)
	text = msg.text.strip() if msg.text else ''
	if not state:
		bot.send_message(uid, 'Не понимаю. Используйте меню /start для выбора действия.')
		return

	action = state.get('action')
	if action == 'weather_by_city':
		city = text
		coords = weather_app.get_coordinates(city)
		if not coords:
			bot.send_message(uid, f'Город {city} не найден.')
		else:
			lat, lon = coords
			data = weather_app.get_current_weather(lat, lon)
			bot.send_message(uid, _format_current(data, city))
		pending_actions.pop(uid, None)
	elif action == 'forecast_ask_city':
		city = text
		coords = weather_app.get_coordinates(city)
		if not coords:
			bot.send_message(uid, f'Город {city} не найден.')
			pending_actions.pop(uid, None)
			return
		lat, lon = coords
		forecast_list = weather_app.get_forecast_5d3h(lat, lon)
		if not forecast_list:
			bot.send_message(uid, 'Не удалось получить прогноз.')
			pending_actions.pop(uid, None)
			return
		days = _group_forecast_by_day(forecast_list)
		forecasts_cache[uid] = {'city': city, 'days': days}
		text2 = _format_forecast_overview(days)
		ikb = InlineKeyboardMarkup()
		for i, d in enumerate(days):
			ikb.add(InlineKeyboardButton(f"{i+1}. {d['date']}", callback_data=f"forecast:{i}"))
		bot.send_message(uid, text2, reply_markup=ikb)
		pending_actions.pop(uid, None)
	elif action == 'compare_cities':
		parts = [p.strip() for p in text.split(';') if p.strip()]
		if len(parts) != 2:
			bot.send_message(uid, 'Неверный формат. Введите два города через ";".')
			return
		coords1 = weather_app.get_coordinates(parts[0])
		coords2 = weather_app.get_coordinates(parts[1])
		if not coords1 or not coords2:
			bot.send_message(uid, 'Не удалось найти один из городов.')
			pending_actions.pop(uid, None)
			return
		d1 = weather_app.get_current_weather(*coords1)
		d2 = weather_app.get_current_weather(*coords2)
		t1 = d1.get('main', {}).get('temp')
		t2 = d2.get('main', {}).get('temp')
		table = f"Сравнение температур:\n{parts[0]:20} | {t1}°C\n{parts[1]:20} | {t2}°C"
		bot.send_message(uid, table)
		pending_actions.pop(uid, None)
	elif action == 'extended':
		# пытаемся понять, город или координаты
		coords = weather_app.get_coordinates(text)
		if coords:
			lat, lon = coords
			place = text
		else:
			bot.send_message(uid, 'Не удалось распознать город. Попробуйте отправить местоположение.')
			return
		data = weather_app.get_current_weather(lat, lon)
		air = weather_app.get_air_pollution(lat, lon)
		analysis = weather_app.analyze_air_pollution(air, extended=True)
		parts = [_format_current(data, place)]
		parts.append(f"AQI: {analysis.get('aqi')} — {analysis.get('level')}")
		bot.send_message(uid, "\n".join(parts))
		pending_actions.pop(uid, None)
	else:
		bot.send_message(uid, 'Нераспознанное действие.')
		pending_actions.pop(uid, None)


def notification_worker():
	while True:
		users = storage.get_all_users()
		for uid in users:
			user = storage.load_user(uid)
			notif = user.get('notifications', {})
			if not notif.get('enabled'):
				continue
			lat = user.get('lat'); lon = user.get('lon')
			if lat is None or lon is None:
				continue
			# Проверяем прогноз на завтра: если будет дождь — уведомляем
			forecast_list = weather_app.get_forecast_5d3h(lat, lon)
			if not forecast_list:
				continue
			days = _group_forecast_by_day(forecast_list)
			if len(days) < 2:
				continue
			tomorrow = days[1]
			if 'дожд' in (tomorrow.get('desc') or '').lower():
				try:
					bot.send_message(uid, f"Внимание: завтра ожидается дождь в {user.get('city', '')} — {tomorrow.get('desc')}")
				except Exception:
					pass
			# Обновляем информацию о последней известной температуре
			curr = weather_app.get_current_weather(lat, lon)
			temp = curr.get('main', {}).get('temp')
			last = user.get('last_temp')
			if last is not None and temp is not None and abs(temp - last) >= 5:
				try:
					bot.send_message(uid, f"Погода изменилась на {temp - last:+.1f}°C в {user.get('city','')}")
				except Exception:
					pass
			user['last_temp'] = temp
			storage.save_user(uid, user)
		# Спать 2 часа
		time.sleep(2 * 60 * 60)


def start_backgrounds():
	t = threading.Thread(target=notification_worker, daemon=True)
	t.start()


if __name__ == '__main__':
	start_backgrounds()
	bot.infinity_polling(timeout=60, long_polling_timeout=5)

