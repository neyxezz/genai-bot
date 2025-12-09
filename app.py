from pyrogram import Client
from config import APPLICATION, BOT_TOKEN, API_HASH, API_ID, SEND_LOGS
from utils import ChatLogger

app = Client(APPLICATION, bot_token=BOT_TOKEN, api_hash=API_HASH, api_id=API_ID)

logger = ChatLogger(app)
logger.configure(chat_id=SEND_LOGS)