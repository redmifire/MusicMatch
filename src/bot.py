# src.py - главный файл с ботом

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from src.parser import search_tracks_on_risa, parse_track_rating, parse_review_page
import os
import static_ffmpeg
from dotenv import load_dotenv
from src.ydl_config import get_ydl_opts  # если нужны прямые настройки
from src.utils import search_tracks, download_with_retry
load_dotenv('src.env')

TOKEN = os.getenv('src_TOKEN')

if not TOKEN:
    raise ValueError('Токен бота не найден')

# Подключаем FFmpeg
static_ffmpeg.add_paths()

# Временное хранилище результатов поиска
search_results = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎵 Привет! Я музыкальный бот!\n\n"
        "Отправь /music <название трека>, чтобы найти музыку.\n"
        "Пример: /music Imagine Dragons Believer"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 Команды бота:\n"
        "/start — Запустить бота\n"
        "/help — Помощь\n"
        "/risa — Рецензии на трек\n"
        "/music <название> — Найти трек\n\n"
        "После поиска нажми на кнопку с нужным треком, чтобы скачать."
    )

async def search_track_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /music — показывает кнопки с найденными треками"""
    search_query = ' '.join(context.args)
    
    if not search_query:
        await update.message.reply_text(
            "🎵 Укажи название трека.\n"
            "Например: `/music Imagine Dragons Believer`",
            parse_mode='Markdown'
        )
        return
    
    await update.message.reply_text(f"🔍 Ищу: *{search_query}*...", parse_mode='Markdown')
    
    # Ищем треки
    tracks = await search_tracks(search_query, max_results=5)
    
    if not tracks:
        await update.message.reply_text("❌ Ничего не найдено. Попробуй другое название.")
        return
    
    # Создаём кнопки для каждого трека
    keyboard = []
    for i, track in enumerate(tracks):
        # Уникальный ID для каждой кнопки
        callback_id = f"dl_{i}_{track['video_id'][:8]}"
        
        # Сохраняем информацию о треке по этому ID
        search_results[callback_id] = track
        
        # Текст кнопки: название + длительность
        button_text = f"🎵 {track['title'][:50]}"
        if track.get('duration'):
            duration_int = int(track['duration'])
            minutes = duration_int // 60
            seconds = duration_int % 60
            button_text += f" ({minutes}:{seconds:02d})"
        
        keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_id)])
    
    # Добавляем кнопку отмены
    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="cancel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Формируем сообщение со списком
    message_text = f"🎧 *Найденные треки для '{search_query}':*\n\n"
    for i, track in enumerate(tracks, 1):
        duration_str = ""
        if track.get('duration'):
            dur_int = int(track['duration'])
            duration_str = f" [{dur_int//60}:{dur_int%60:02d}]"
        message_text += f"{i}. {track['title'][:60]}{duration_str}\n"
    message_text += "\n👇 *Нажми на нужный трек, чтобы скачать*"
    
    await update.message.reply_text(message_text, reply_markup=reply_markup, parse_mode='Markdown')

async def handle_track_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатие на кнопку с треком"""
    query = update.callback_query
    await query.answer()  # Обязательно отвечаем на callback
    
    callback_data = query.data
    
    # Обработка отмены
    if callback_data == "cancel":
        await query.edit_message_text("❌ Поиск отменён.")
        return
    
    # Получаем информацию о выбранном треке
    track_info = search_results.get(callback_data)
    if not track_info:
        await query.edit_message_text("❌ Информация о треке устарела. Попробуй поискать заново.")
        return
    
    # Сообщаем пользователю, что начали скачивание
    await query.edit_message_text(
        f"⬇️ Скачиваю: *{track_info['title']}*\n"
        f"Пожалуйста, подожди...",
        parse_mode='Markdown'
    )
    
    try:
        # Скачиваем трек
        mp3_path, info = await download_with_retry(track_info['url'], track_info['title'])
        
        if mp3_path and os.path.exists(mp3_path):
            # Отправляем аудиофайл
            with open(mp3_path, 'rb') as audio_file:
                await query.message.reply_audio(
                    audio=audio_file,
                    title=track_info['title'],
                    performer=track_info.get('original_query', 'YouTube Music'),
                    duration=int(track_info['duration']) if track_info.get('duration') else None
                )
            
            # Удаляем временный файл
            os.remove(mp3_path)
            
            # Удаляем сообщение со статусом скачивания
            await query.delete_message()
        else:
            raise Exception("Не удалось создать аудиофайл")
            
    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка скачивания: {error_msg}")
        
        if "Read timed out" in error_msg or "Timeout" in error_msg:
            await query.message.reply_text(
                "⏰ Превышено время ожидания.\n"
                "Попробуй:\n"
                "• Выбрать другой трек\n"
                "• Повторить попытку позже"
            )
        else:
            await query.message.reply_text(f"❌ Ошибка при скачивании: {error_msg[:200]}")
    
    # Очищаем кэш (удаляем использованный трек из хранилища)
    search_results.pop(callback_data, None)

async def risa_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Поиск трека на risazatvorchestvo.com"""
    search_query = ' '.join(context.args)
    
    if not search_query:
        await update.message.reply_text(
            "🔍 Укажи название трека для поиска на сайте.\n"
            "Пример: `/risa она фрик`",
            parse_mode='Markdown'
        )
        return
    
    await update.message.reply_text(f"🔎 Ищу '*{search_query}*' на risazatvorchestvo.com...", parse_mode='Markdown')
    
    tracks = search_tracks_on_risa(search_query, max_results=5)
    
    if not tracks:
        await update.message.reply_text("❌ Ничего не найдено на сайте. Попробуй другое название.")
        return
    
    # Создаём кнопки с результатами
    keyboard = []
    search_results = {}  # Временно сохраняем результаты
    
    for i, track in enumerate(tracks):
        callback_id = f"risa_{i}_{hash(track['url'])}"
        search_results[callback_id] = track
        keyboard.append([InlineKeyboardButton(
            f"📝 {track['title'][:50]}",
            callback_data=callback_id
        )])
    
    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="risa_cancel")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    message_text = f"🎧 *Результаты поиска на сайте:*\n\n"
    for i, track in enumerate(tracks, 1):
        message_text += f"{i}. {track['title'][:60]}\n"
    message_text += "\n👇 *Нажми на трек, чтобы посмотреть оценки*"
    
    await update.message.reply_text(message_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    # Сохраняем результаты в контексте
    context.user_data['risa_results'] = search_results

async def handle_risa_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатие на кнопку с результатом поиска на сайте"""
    query = update.callback_query
    await query.answer()
    
    callback_data = query.data
    
    if callback_data == "risa_cancel":
        await query.edit_message_text("❌ Поиск отменён.")
        return
    
    # Получаем информацию о треке
    results = context.user_data.get('risa_results', {})
    track_info = results.get(callback_data)
    
    if not track_info:
        await query.edit_message_text("❌ Информация устарела. Попробуй поискать заново.")
        return
    
    await query.edit_message_text(f"📊 Парсинг оценок для: *{track_info['title']}*...\nПожалуйста, подожди.", parse_mode='Markdown')
    
    # Парсим страницу трека
    rating_data = parse_track_rating(track_info['url'])
    
    if not rating_data or not rating_data.get('reviews'):
        # Пробуем парсить как страницу рецензии
        review_data = parse_review_page(track_info['url'])
        if review_data and review_data.get('rating'):
            await send_rating_message(query, review_data, track_info['title'])
        else:
            await query.message.reply_text("❌ Не удалось найти оценки для этого трека.")
        return
    
    await send_rating_message(query, rating_data, track_info['title'])

async def send_rating_message(query, data, title):
    """Отправляет сообщение с оценками"""
    message = f"🎵 *{title}*\n\n"
    
    if isinstance(data, dict):
        if 'rating' in data:  # Это данные из рецензии
            message += f"⭐ **Итоговая оценка:** {data['rating']}/100\n\n"
            if data.get('author'):
                message += f"👤 *Автор:* {data['author']}\n"
            if data.get('date'):
                message += f"📅 *Дата:* {data['date']}\n"
            if data.get('content'):
                # Обрезаем длинный текст
                content = data['content'][:500]
                if len(data['content']) > 500:
                    content += "..."
                message += f"\n📝 *Рецензия:*\n{content}"
        else:  # Это данные со страницы трека
            if data.get('total_score'):
                message += f"⭐ **Итоговая оценка:** {data['total_score']}/100\n\n"
            
            # Добавляем оценки по категориям
            has_category_scores = any(v is not None for v in data.get('scores', {}).values())
            if has_category_scores:
                message += "*Оценки по категориям:*\n"
                for category, score in data['scores'].items():
                    if score:
                        message += f"• {category}: {score}/10\n"
    
    await query.message.reply_text(message, parse_mode='Markdown')
    await query.delete_message()

def main():
    print("Бот запускается...")
    app = Application.builder().token(TOKEN).build()
    
    # Существующие команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("music", search_track_command))
    app.add_handler(CommandHandler("risa", risa_search))
    app.add_handler(CallbackQueryHandler(handle_risa_callback, pattern="^risa_"))
    app.add_handler(CallbackQueryHandler(handle_track_selection, pattern="^dl_"))
    
    print("Бот запущен!")
    app.run_polling()

if __name__ == '__main__':
    main()