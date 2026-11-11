import json
import re
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from django.conf import settings

DATA_DIR: Path = settings.DATA_DIR
ALLOWED_EXT = {'.json', '.xml'}
YEAR_MIN, YEAR_MAX = 1888, 2100


# ---------- Валидация ----------
def validate_movie(data: dict) -> tuple[bool, str]:
    required = ['title', 'director', 'year', 'genre', 'rating']
    for field in required:
        if field not in data:
            return False, f"Отсутствует поле '{field}'"
        if data[field] in (None, ''):
            return False, f"Поле '{field}' не может быть пустым"

    if not isinstance(data['title'], str) or len(data['title']) > 200:
        return False, "Некорректное название фильма"
    if not isinstance(data['director'], str) or len(data['director']) > 150:
        return False, "Некорректный режиссёр"
    if not isinstance(data['genre'], str) or len(data['genre']) > 100:
        return False, "Некорректный жанр"

    try:
        year = int(data['year'])
    except (TypeError, ValueError):
        return False, "Год должен быть числом"
    if not (YEAR_MIN <= year <= YEAR_MAX):
        return False, f"Год должен быть в диапазоне {YEAR_MIN}–{YEAR_MAX}"

    try:
        rating = float(data['rating'])
    except (TypeError, ValueError):
        return False, "Рейтинг должен быть числом"
    if not (0.0 <= rating <= 10.0):
        return False, "Рейтинг должен быть в диапазоне 0.0–10.0"

    return True, ""


def validate_movies_list(items) -> tuple[bool, str]:
    if not isinstance(items, list):
        return False, "Корневой элемент должен быть списком фильмов"
    if not items:
        return False, "Список фильмов пуст"
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            return False, f"Элемент #{i} не является объектом"
        ok, err = validate_movie(item)
        if not ok:
            return False, f"Фильм #{i}: {err}"
    return True, ""


# ---------- JSON ----------
def parse_json(content: str):
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        return None, f"Некорректный JSON: {e}"
    ok, err = validate_movies_list(data)
    if not ok:
        return None, err
    return data, ""


def dump_json(items: list) -> str:
    return json.dumps(items, ensure_ascii=False, indent=2)


# ---------- XML ----------
def parse_xml(content: str):
    try:
        root = ET.fromstring(content)
    except ET.ParseError as e:
        return None, f"Некорректный XML: {e}"

    items = []
    for movie_el in root.findall('movie'):
        data = {child.tag: (child.text or '').strip() for child in movie_el}
        items.append(data)

    if not items:
        return None, "В XML не найдено ни одного элемента <movie>"

    ok, err = validate_movies_list(items)
    if not ok:
        return None, err
    return items, ""


def dump_xml(items: list) -> str:
    root = ET.Element('movies')
    for item in items:
        movie_el = ET.SubElement(root, 'movie')
        for key in ('title', 'director', 'year', 'genre', 'rating'):
            child = ET.SubElement(movie_el, key)
            child.text = str(item[key])
    ET.indent(root, space='  ')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        root, encoding='unicode'
    )


# ---------- Безопасные имена файлов ----------
def safe_filename(original: str) -> str:
    """
    Никогда не доверяем имени от пользователя.
    Берём только расширение (если допустимо) и генерируем имя через uuid.
    """
    ext = Path(original).suffix.lower()
    if ext not in ALLOWED_EXT:
        ext = '.json'
    stem = re.sub(r'[^A-Za-z0-9_\-]', '_', Path(original).stem)[:30] or 'data'
    return f"{stem}_{uuid.uuid4().hex[:10]}{ext}"


def save_file(filename: str, content: str) -> Path:
    path = DATA_DIR / filename
    if DATA_DIR.resolve() not in path.resolve().parents:
        raise ValueError("Недопустимый путь файла")
    path.write_text(content, encoding='utf-8')
    return path


def parse_file(path: Path):
    content = path.read_text(encoding='utf-8')
    if path.suffix.lower() == '.json':
        return parse_json(content)
    return parse_xml(content)


def list_data_files():
    if not DATA_DIR.exists():
        return []
    files = []
    for p in sorted(DATA_DIR.iterdir()):
        if p.is_file() and p.suffix.lower() in ALLOWED_EXT:
            files.append({'name': p.name, 'fmt': p.suffix.lstrip('.').upper()})
    return files