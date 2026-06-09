# ydl_config.py - настройки для yt-dlp

def get_ydl_opts():
    """Возвращает базовые настройки для yt-dlp"""
    return {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'outtmpl': 'downloads/%(title)s.%(ext)s',
        'quiet': True,
        'no_warnings': True,
        'socket_timeout': 60,
        'retries': 10,
        'fragment_retries': 10,
        'continuedl': True,
        'buffersize': 1024 * 1024,
        'http_chunk_size': 10 * 1024 * 1024,
        'geo_bypass': True,
        'extractor_args': {
            'youtube': {
                'raise_incomplete_data': ['Incomplete Data Received'],
                'player_client': ['android', 'web'],
            }
        }
    }


def get_search_opts():
    """Настройки для поиска (без скачивания)"""
    return {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,  # Не скачиваем, только получаем информацию
        'force_generic_extractor': False,
    }


# Альтернативные настройки для проблемных соединений (опционально)
def get_ydl_opts_with_proxy(proxy_url=None):
    """Настройки с прокси для обхода блокировок"""
    opts = get_ydl_opts()
    if proxy_url:
        opts['proxy'] = proxy_url
    opts['geo_bypass_country'] = 'US'
    return opts