import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

def setup_logger(name: str = "agent", log_file: str = "agent.log", level=logging.INFO):
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Форматтер без эмодзи
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Файловый обработчик с ротацией
    file_handler = RotatingFileHandler(
        LOG_DIR / log_file, maxBytes=5*1024*1024, backupCount=5, encoding='utf-8'
    )
    file_handler.setFormatter(formatter)

    # Консольный обработчик с правильной кодировкой
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger