import re
from pathlib import Path
from config import Config

WORKSPACE = Path(Config.WORKSPACE_DIR).resolve()

def safe_path(user_path: str) -> Path:
    if not user_path:
        return WORKSPACE
    clean = re.sub(r'[^a-zA-Z0-9_\-./]', '', user_path)
    target = (WORKSPACE / clean).resolve()
    if not str(target).startswith(str(WORKSPACE)):
        raise PermissionError("Доступ за пределы рабочей директории запрещён.")
    return target

def sanitize_input(text: str) -> str:
    return re.sub(r'[\x00-\x1f\x7f]', '', text)