import json
from pathlib import Path
from security import safe_path, sanitize_input
from logger import setup_logger

logger = setup_logger(__name__)

def read_file(file_path: str) -> str:
    try:
        path = safe_path(file_path)
        if not path.exists():
            return f"📭 Файл `{file_path}` не найден."
        content = path.read_text(encoding='utf-8')
        logger.info(f"Прочитан файл: {file_path}")
        return content
    except Exception as e:
        logger.error(f"Ошибка чтения {file_path}: {e}")
        return f"❌ Ошибка чтения: {e}"

def write_file(file_path: str, content: str) -> str:
    try:
        path = safe_path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sanitize_input(content), encoding='utf-8')
        logger.info(f"Записан файл: {file_path}")
        return f"✅ Файл `{file_path}` сохранён."
    except Exception as e:
        logger.error(f"Ошибка записи {file_path}: {e}")
        return f"❌ Ошибка записи: {e}"

def list_files(directory: str = "") -> str:
    try:
        path = safe_path(directory) if directory else safe_path(".")
        items = [p.relative_to(safe_path(".")).as_posix() for p in path.iterdir()]
        return "\n".join(items) if items else "📂 Директория пуста."
    except Exception as e:
        logger.error(f"Ошибка списка файлов: {e}")
        return f"❌ Ошибка: {e}"

def search_in_files(query: str, directory: str = "") -> str:
    try:
        path = safe_path(directory) if directory else safe_path(".")
        if not path.exists():
            return f"📭 Директория {directory} не найдена."
        results = []
        for f in path.rglob("*"):
            if f.is_file() and f.suffix in [".txt", ".md", ".json", ".csv"]:
                try:
                    content = f.read_text(encoding='utf-8', errors='ignore')
                    if query.lower() in content.lower():
                        results.append(f.relative_to(safe_path(".")).as_posix())
                except:
                    continue
        return "\n".join(results) if results else f"🔍 Строка '{query}' не найдена."
    except Exception as e:
        logger.error(f"Ошибка поиска: {e}")
        return f"❌ Ошибка: {e}"