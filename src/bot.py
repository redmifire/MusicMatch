# bot.py - обновлённое главное меню с сайтом

import os
import logging
from dotenv import load_dotenv
from pathlib import Path

# Telegram импорты
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler, MessageHandler, filters

# FFmpeg
import static_ffmpeg
static_ffmpeg.add_paths()

# Загрузка токена
load_dotenv('bot.env')
TOKEN = os.getenv('BOT_TOKEN')

if not TOKEN:
    raise ValueError("Токен бота не найден в файле bot.env")

# Состояния для ConversationHandler
WAITING_FOR_TRACK_NAME = 1

# Временное хранилище результатов поиска
search_results = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Приветственное сообщение с кнопками"""
    
    # Проверяем, откуда пришёл вызов (из команды /start или из callback)
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        message = query.message
    else:
        message = update.message
    
    # Создаём кнопки (плитки) — ДОБАВЛЕНА КНОПКА С САЙТОМ
    keyboard = [
        [InlineKeyboardButton("🎵 Поиск музыки", callback_data="search_music")],
        [InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
         InlineKeyboardButton("📊 GitHub", callback_data="github")],
        [InlineKeyboardButton("🌐 Наш сайт", callback_data="website", url="https://redmifire.github.io/MusicMatch")],
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = (
        "🎵 *Добро пожаловать в MusicMatch Bot!*\n\n"
        "Я помогу тебе найти и скачать любую музыку.\n\n"
        "📖 *Как пользоваться:*\n"
        "• Нажми кнопку «Поиск музыки»\n"
        "• Введи название трека или исполнителя\n"
        "• Выбери нужный вариант из списка\n"
        "• Получи аудиофайл!\n\n"
        "👇 *Выбери действие:*"
    )
    
    # Если это callback — редактируем существующее сообщение
    if update.callback_query:
        await query.edit_message_text(
            welcome_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    else:
        # Если это команда /start — отправляем новое
        await message.reply_text(
            welcome_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на кнопки"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "search_music":
        # Редактируем текущее сообщение, просим ввести название
        await query.edit_message_text(
            "🎵 *Отлично! Теперь отправь мне название трека или исполнителя.*\n\n"
            "Примеры:\n"
            "• SALUKI\n"
            "• A$THMA BOYS\n"
            "• CUPSIZE\n\n"
            "Просто напиши название в чат 👇",
            parse_mode='Markdown'
        )
        # Сохраняем ID сообщения в контексте, чтобы потом редактировать его
        context.user_data['menu_message_id'] = query.message.message_id
        return WAITING_FOR_TRACK_NAME
    
    elif query.data == "help":
        help_text = (
            "📖 *Команды и помощь:*\n\n"
            "• Нажми кнопку «Поиск музыки» и введи название трека\n"
            "• Или используй команду /music [название]\n\n"
            "*Примеры:*\n"
            "/music Imagine Dragons Believer\n"
            "/music Miyagi\n\n"
            "*Советы:*\n"
            "• Чем точнее название, тем лучше результат\n"
            "• Можно искать на русском или английском\n"
            "• Если первый вариант не подходит, выбери другой\n\n"
            "👇 *Нажми кнопку «Назад» для возврата в меню*"
        )
        
        # Кнопка "Назад"
        keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            help_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    
    elif query.data == "github":
        github_text = (
            "📊 *GitHub репозиторий*\n\n"
            "Исходный код бота:\n"
            "https://github.com/redmifire/MusicMatch\n\n"
            "⭐ Поставь звезду, если тебе полезен проект!\n\n"
            "👇 *Нажми кнопку «Назад» для возврата в меню*"
        )
        
        # Кнопка "Назад"
        keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            github_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    
    elif query.data == "website":
        # Кнопка с сайтом обрабатывается автоматически через url
        # Этот блок не нужен, так как кнопка с url работает без callback
        pass
    
    elif query.data == "back_to_menu":
        # Возвращаем главное меню в том же сообщении
        keyboard = [
            [InlineKeyboardButton("🎵 Поиск музыки", callback_data="search_music")],
            [InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
             InlineKeyboardButton("📊 GitHub", callback_data="github")],
            [InlineKeyboardButton("🌐 Наш сайт", callback_data="website", url="https://redmifire.github.io/MusicMatch")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🎵 *Главное меню*\n\nВыбери действие:",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )


async def handle_track_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстового сообщения с названием трека"""
    track_name = update.message.text.strip()
    
    if not track_name:
        await update.message.reply_text("Пожалуйста, введи название трека.")
        return WAITING_FOR_TRACK_NAME
    
    # Отправляем сообщение о поиске
    status_msg = await update.message.reply_text(f"🔍 Ищу: *{track_name}*...", parse_mode='Markdown')
    
    # Импортируем функцию поиска
    try:
        from utils import search_tracks
    except ImportError:
        await status_msg.edit_text(
            "⚠️ Функция поиска временно недоступна.\n"
            "Используй команду /music для поиска."
        )
        return ConversationHandler.END
    
    # Ищем треки
    tracks = await search_tracks(track_name, max_results=5)
    
    if not tracks:
        await status_msg.edit_text(
            f"❌ Ничего не найдено для '{track_name}'\n\n"
            f"Попробуй:\n"
            f"• Уточнить название\n"
            f"• Написать на английском\n"
            f"• Использовать команду /music\n\n"
            f"👇 *Нажми кнопку «Назад» для возврата в меню*"
        )
        # Показываем кнопку "Назад"
        keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await status_msg.edit_reply_markup(reply_markup=reply_markup)
        return ConversationHandler.END
    
    # Создаём кнопки с результатами
    keyboard = []
    for i, track in enumerate(tracks):
        callback_id = f"dl_{i}_{track['video_id'][:8]}"
        search_results[callback_id] = track
        track['original_query'] = track_name
        
        button_text = f"🎵 {track['title'][:50]}"
        if track.get('duration'):
            duration_int = int(track['duration'])
            minutes = duration_int // 60
            seconds = duration_int % 60
            button_text += f" ({minutes}:{seconds:02d})"
        
        keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_id)])
    
    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="cancel_search")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Формируем сообщение со списком
    message_text = f"🎧 *Результаты поиска для '{track_name}':*\n\n"
    for i, track in enumerate(tracks, 1):
        duration_str = ""
        if track.get('duration'):
            dur_int = int(track['duration'])
            duration_str = f" [{dur_int//60}:{dur_int%60:02d}]"
        message_text += f"{i}. {track['title'][:60]}{duration_str}\n"
    message_text += "\n👇 *Нажми на нужный трек, чтобы скачать*"
    
    # Редактируем сообщение со статусом поиска
    await status_msg.edit_text(message_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    return ConversationHandler.END

async def handle_track_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатия на кнопку с треком"""
    query = update.callback_query
    await query.answer()
    
    callback_data = query.data
    
    if callback_data == "cancel_search":
        # Возвращаем главное меню
        keyboard = [
            [InlineKeyboardButton("🎵 Поиск музыки", callback_data="search_music")],
            [InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
             InlineKeyboardButton("📊 GitHub", callback_data="github")],
            [InlineKeyboardButton("🌐 Наш сайт", callback_data="website", url="https://redmifire.github.io/MusicMatch")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🎵 *Главное меню*\n\nВыбери действие:",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        return
    
    track_info = search_results.get(callback_data)
    if not track_info:
        await query.edit_message_text("❌ Информация о треке устарела. Попробуй поискать заново.")
        return
    
    # Редактируем сообщение, показываем статус скачивания
    await query.edit_message_text(
        f"⬇️ Скачиваю: *{track_info['title']}*\nПожалуйста, подожди...",
        parse_mode='Markdown'
    )
    
    try:
        from utils import download_with_retry
        
        video_url = f"https://www.youtube.com/watch?v={track_info['video_id']}"
        mp3_path, info = await download_with_retry(video_url, track_info['title'])
        
        if mp3_path and os.path.exists(mp3_path):
            # Отправляем аудиофайл (это новое сообщение)
            with open(mp3_path, 'rb') as audio_file:
                await query.message.reply_audio(
                    audio=audio_file,
                    title=track_info['title'],
                    performer=track_info.get('original_query', 'YouTube Music'),
                    duration=int(track_info['duration']) if track_info.get('duration') else None
                )
            
            os.remove(mp3_path)
            
            # После скачивания показываем главное меню в том же сообщении
            keyboard = [
                [InlineKeyboardButton("🎵 Поиск музыки", callback_data="search_music")],
                [InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
                 InlineKeyboardButton("📊 GitHub", callback_data="github")],
                [InlineKeyboardButton("🌐 Наш сайт", callback_data="website", url="https://redmifire.github.io/MusicMatch")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                "✅ *Готово!* Трек успешно скачан!\n\n"
                "🎵 *Главное меню*\n\nВыбери действие:",
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        else:
            raise Exception("Файл не создан")
            
    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка скачивания: {error_msg}")
        
        if "Read timed out" in error_msg:
            await query.edit_message_text(
                "⏰ *Превышено время ожидания.*\n\n"
                "Попробуй другой трек или повтори позже.\n\n"
                "👇 *Нажми кнопку «Назад» для возврата в меню*"
            )
        else:
            await query.edit_message_text(
                f"❌ *Ошибка:* {error_msg[:200]}\n\n"
                f"👇 *Нажми кнопку «Назад» для возврата в меню*"
            )
        
        # Показываем кнопку "Назад"
        keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_reply_markup(reply_markup=reply_markup)
    
    search_results.pop(callback_data, None)

async def music_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /music для обратной совместимости"""
    if context.args:
        track_name = ' '.join(context.args)
        # Имитируем вызов handle_track_name
        update.message.text = track_name
        await handle_track_name(update, context)
    else:
        await update.message.reply_text(
            "🎵 *Как пользоваться командой /music:*\n\n"
            "Напиши: `/music название трека`\n"
            "Пример: `/music Imagine Dragons Believer`",
            parse_mode='Markdown'
        )

async def handle_cancel_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопки Отмена при поиске треков"""
    query = update.callback_query
    await query.answer()
    
    # Возвращаем главное меню
    keyboard = [
        [InlineKeyboardButton("🎵 Поиск музыки", callback_data="search_music")],
        [InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
         InlineKeyboardButton("📊 GitHub", callback_data="github")],
        [InlineKeyboardButton("🌐 Наш сайт", callback_data="website", url="https://redmifire.github.io/MusicMatch")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🎵 *Главное меню*\n\nВыбери действие:",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    help_text = (
        "📖 *Помощь по MusicMatch Bot*\n\n"
        "*Команды:*\n"
        "/start — Главное меню\n"
        "/help — Эта справка\n"
        "/music [название] — Найти трек\n\n"
        "*Как пользоваться:*\n"
        "1. Нажми кнопку «Поиск музыки»\n"
        "2. Введи название трека\n"
        "3. Выбери подходящий вариант\n"
        "4. Слушай!\n\n"
        "Бот полностью бесплатный и без ограничений!"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')

def main():
    print("🎵 MusicMatch Bot запускается...")
    
    app = Application.builder().token(TOKEN).build()
    
    # ConversationHandler для ожидания названия трека
    conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(button_handler, pattern="^search_music$"),
            CommandHandler("music", music_command),
        ],
        states={
            WAITING_FOR_TRACK_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_track_name),
            ],
        },
        fallbacks=[
            CommandHandler("start", start),
            CallbackQueryHandler(button_handler, pattern="^back_to_menu$"),
        ],
    )
    
    # Регистрируем обработчики
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(button_handler, pattern="^(help|github|back_to_menu|search_music)$"))
    app.add_handler(CallbackQueryHandler(handle_track_selection, pattern="^dl_"))
    
    # 👇 ЭТОТ ОБРАБОТЧИК НУЖНО ДОБАВИТЬ (или раскомментировать)
    app.add_handler(CallbackQueryHandler(handle_cancel_search, pattern="^cancel_search$"))
    
    print("✅ Бот запущен!")
    app.run_polling()

if __name__ == '__main__':
    main()