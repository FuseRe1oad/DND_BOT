import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # VK
    VK_GROUP_TOKEN = os.getenv("VK_GROUP_TOKEN")
    VK_GROUP_ID = int(os.getenv("VK_GROUP_ID", 0))
    
    # GigaChat
    GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")
    
    # Другое
    WORKSPACE_DIR = os.getenv("WORKSPACE_DIR", "./workspace")
    MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 10))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def validate(cls):
        if not cls.VK_GROUP_TOKEN:
            raise ValueError("VK_GROUP_TOKEN не задан в .env")
        if not cls.VK_GROUP_ID:
            raise ValueError("VK_GROUP_ID не задан в .env")
        if not cls.GIGACHAT_CREDENTIALS:
            raise ValueError("GIGACHAT_CREDENTIALS не задан в .env")