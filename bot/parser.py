# parser.py - Парсинг сайта risazatvorchestvo.com

import requests
from bs4 import BeautifulSoup
import re

def search_tracks_on_risa(query, max_results=5):
    """
    Ищет треки на сайте risazatvorchestvo.com по названию
    Возвращает список треков с ссылками
    """
    search_url = f"https://risazatvorchestvo.com/?s={query}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        response = requests.get(search_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Ищем ссылки на треки (обычно в тегах <a> с определенными классами)
        # Нужно найти, как на сайте выглядят ссылки на страницы треков
        # Это пример — тебе нужно будет адаптировать под реальную структуру
        
        track_links = []
        
        # Ищем все ссылки, которые ведут на /track/ или /reviews/
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link['href']
            # Ищем ссылки на страницы треков
            if '/track/' in href or '/reviews/' in href:
                title = link.get_text(strip=True)
                if title and len(title) > 3:  # Отсекаем пустые ссылки
                    track_links.append({
                        'title': title[:100],
                        'url': href if href.startswith('http') else f"https://risazatvorchestvo.com{href}"
                    })
                    
                    if len(track_links) >= max_results:
                        break
        
        return track_links
        
    except Exception as e:
        print(f"Ошибка поиска на сайте: {e}")
        return []


def parse_track_rating(track_url):
    """
    Парсит страницу трека и извлекает оценки
    Возвращает словарь с оценками
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        response = requests.get(track_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Находим все блоки с рецензиями
        # На сайте risazatvorchestvo.com рецензии обычно оформлены как отдельные блоки
        # Нужно найти их классы через инспектор браузера
        
        ratings = {
            'track_title': '',
            'total_score': None,
            'scores': {
                'рифмы/образы': None,
                'структура/ритмика': None,
                'реализация стиля': None,
                'индивидуальность/харизма': None,
                'атмосфера/вайб': None
            },
            'reviews': []
        }
        
        # Пробуем найти название трека
        title_tag = soup.find('h1')
        if title_tag:
            ratings['track_title'] = title_tag.get_text(strip=True)
        
        # Ищем итоговую оценку — обычно число от 0 до 100
        # Паттерны: "68 баллов", "78", "Оценка: 62"
        text = soup.get_text()
        
        # Ищем числа, похожие на оценки
        score_patterns = [
            r'(\d{2,3})\s*баллов',  # "68 баллов"
            r'Оценка[:\s]*(\d{2,3})',  # "Оценка: 62"
            r'(\d{2,3})\s*/?\s*\d{0,3}',  # "78" или "78/90"
        ]
        
        for pattern in score_patterns:
            match = re.search(pattern, text)
            if match:
                score = int(match.group(1))
                if 0 <= score <= 100:
                    ratings['total_score'] = score
                    break
        
        # Ищем оценки по категориям (если есть в рецензии)
        # Обычно выглядят как "Рифмы/образы - 8"
        categories = {
            'рифмы/образы': r'Рифмы/?образы\s*[-–—:]\s*(\d{1,2})',
            'структура/ритмика': r'Структура/?ритмика\s*[-–—:]\s*(\d{1,2})',
            'реализация стиля': r'Реализация\s+стиля\s*[-–—:]\s*(\d{1,2})',
            'индивидуальность/харизма': r'Индивидуальность/?харизма\s*[-–—:]\s*(\d{1,2})',
            'атмосфера/вайб': r'Атмосфера/?вайб\s*[-–—:]\s*(\d{1,2})'
        }
        
        for category, pattern in categories.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                ratings['scores'][category] = int(match.group(1))
        
        return ratings
        
    except Exception as e:
        print(f"Ошибка парсинга страницы: {e}")
        return None


def parse_review_page(review_url):
    """
    Парсит отдельную страницу рецензии
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        response = requests.get(review_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        review_data = {
            'title': '',
            'rating': None,
            'content': '',
            'date': '',
            'author': ''
        }
        
        # Находим автора
        author_tag = soup.find('a', href=lambda x: x and '/user/' in x)
        if author_tag:
            review_data['author'] = author_tag.get_text(strip=True)
        
        # Находим дату
        date_pattern = r'(\d{2}\.\d{2}\.\d{4})'
        text = soup.get_text()
        date_match = re.search(date_pattern, text)
        if date_match:
            review_data['date'] = date_match.group(1)
        
        # Находим оценку
        score_match = re.search(r'(\d{2,3})\s*баллов', text)
        if score_match:
            review_data['rating'] = int(score_match.group(1))
        else:
            score_match = re.search(r'^(\d{2,3})$', text, re.MULTILINE)
            if score_match:
                review_data['rating'] = int(score_match.group(1))
        
        # Находим содержание рецензии (ищем самый большой блок текста)
        content_blocks = soup.find_all('p')
        if content_blocks:
            review_data['content'] = '\n\n'.join([block.get_text(strip=True) for block in content_blocks[:5]])
        
        return review_data
        
    except Exception as e:
        print(f"Ошибка парсинга рецензии: {e}")
        return None