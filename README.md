# 🎵 MusicMatch Bot

Telegram бот для поиска и скачивания музыки с YouTube, а также получения оценок треков с сайта risazatvorchestvo.com.

## Возможности

- 🔍 Поиск треков на YouTube
- ⬇️ Скачивание в формате MP3
- 🎧 Инлайн-кнопки для выбора трека
- 📊 Парсинг оценок треков с risazatvorchestvo.com

## Команды

- `/start` - Запустить бота
- `/help` - Помощь
- `/music <название>` - Найти и скачать трек
- `/risa <название>` - Найти оценку трека на сайте

## Установка

1. Клонируй репозиторий
2. Установи зависимости: `pip install -r requirements.txt`
3. Создай файл `bot.env` с токеном: `BOT_TOKEN=твой_токен`
4. Запусти: `python bot.py`

## Технологии

- Python 3.14+
- python-telegram-bot
- yt-dlp
- BeautifulSoup4
- static-ffmpeg
