# utils.py - вспомогательные функции для работы с yt-dlp

import yt_dlp
import os
import asyncio
from src.ydl_config import get_ydl_opts, get_search_opts


async def search_tracks(query, max_results=5):
    """Ищет треки на YouTube и возвращает список результатов"""
    ydl_opts = get_search_opts()
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            search_result = ydl.extract_info(f"ytsearch{max_results}:{query}", download=False)
            
            if not search_result or not search_result.get('entries'):
                return []
            
            tracks = []
            for entry in search_result['entries']:
                tracks.append({
                    'title': entry.get('title', 'Без названия'),
                    'video_id': entry.get('id', ''),
                    'url': f"https://www.youtube.com/watch?v={entry.get('id', '')}",
                    'duration': entry.get('duration', 0),
                })
            return tracks
            
    except Exception as e:
        print(f"Ошибка поиска: {e}")
        return []


async def download_track(video_url, title):
    """Скачивает трек и возвращает путь к файлу"""
    ydl_opts = get_ydl_opts()
    
    # Создаём папку для загрузок, если её нет
    if not os.path.exists('downloads'):
        os.makedirs('downloads')
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Скачиваем трек
            info = ydl.extract_info(video_url, download=True)
            
            # Получаем путь к скачанному файлу
            file_path = ydl.prepare_filename(info)
            mp3_path = os.path.splitext(file_path)[0] + '.mp3'
            
            return mp3_path, info
            
    except Exception as e:
        print(f"Ошибка скачивания: {e}")
        raise


async def download_with_retry(video_url, title, max_retries=3):
    """Скачивает с повторными попытками при ошибках"""
    for attempt in range(max_retries):
        try:
            return await download_track(video_url, title)
        except Exception as e:
            print(f"Попытка {attempt + 1} не удалась: {e}")
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(5)  # Ждём 5 секунд перед следующей попыткой
    return None, None