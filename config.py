#config.py

import os
from dotenv import load_dotenv

load_dotenv()

# директории
CONTEXT_DIR = "contexts"
SETTINGS_DIR = "settings"
TEMP_FILES_DIR = "temp"
# файлы
NEWS_IDS_FILE = "news_ids.json"
NEWSLETTER_FILE = "newsletter.txt"
SEND_OUT_STATE_FILE = "send_out.json"
RESTART_DATA_FILE = ".rt"
# новые челы будут иметь эту модель
DEFAULT_MODEL = "gemini-2.5-flash"

CODE_FILE_PREFIX = "code"
CODE_FILE_EXTENSION_TXT = ".txt"

# они могут управлять ботом (/restart, /file, /terminal)
ALLOWED = []
# ид владельца (не помню зачем)
OWNER_ID = 1491206216
# группа куда будут кидаться логи, важна
GROUP_ID = "ahajjajakwkkd"
# лимит по размеру контекста в байтах для челов не поставивших апи ключ
CONTEXT_LIMIT_FILE = 256 * 1024
# загрузка контекста для челов не поставивших апи ключ
CONTEXT_LIMIT_UPLOAD = 256 * 1024
# лимит символов тг
MAX_RESPONSE_CHUNK = 4096
# максимальное количество пар в /context
CONTEXT_PAGE_SIZE = 20
# тайпинг делей, отправляемый во время обработки запроса
TYPING_DELAY = 4
# ваш тгк (бот будет требовать на него подписаться, ВАЖНО ЕГО ДОБАВИТЬ ТУДА)
TGCHANNEL = "neyxezz_dev"

# куда будут логи кидаться?
SEND_LOGS = GROUP_ID

#api keys for users, who doesnt have api key
API_KEYS = [
    СЮДА ВСТАВЛЯЕТЕ ВАШИ КЛЮЧИ КОТОРЫЕ БУДУТ ИСПОЛЬЗОВАТЬСЯ ПО ДЕФОЛТУ ДЛЯ ЧЕЛОВ, КОТОРЫЕ НЕ УСТАНОВИЛИ СВОЙ
]

# модел
AVAILABLE_MODELS = ["gemini-2.5-flash-preview-05-20", "gemini-2.0-flash-thinking-exp-1219", "gemini-2.0-flash-thinking-exp-01-21", "gemini-2.0-flash", "gemini-2.0-flash-lite"]
# модели не поддерживающие гугл серч
BANNED_GOOGLE_SEARCH_MODELS = ["gemini-1.5-pro", "gemini-1.5-flash-8b", "gemini-1.5-flash"]
RESOURCE_INTENSIVE_MODELS = ["gemini-2.5-flash-preview-05-20", "gemini-2.0-flash-thinking-exp-1219", "gemini-2.0-flash-thinking-exp-01-21"]

# роли
AVAILABLE_ROLES = ["default", "role", "writer", "thug", "teacher", "translator", "advisor", "lawyer", "doctor"]
# языки
AVAILABLE_LANGUAGES = {
    "ru_RU": "🇷🇺 Русский",
    "en_US": "🇬🇧 English"
}
DEFAULT_LANG = "en_US"
AVAILABLE_MODES = ["default", "search", "image"]

BOT_TOKEN = os.environ.get("BOT_TOKEN")
API_HASH = os.environ.get("API_HASH")
API_ID = os.environ.get("API_ID")
APPLICATION = os.environ.get("APPLICATION")

BOT_USERNAME = os.environ.get("BOT_USERNAME")
