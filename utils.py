import subprocess, datetime, uuid, asyncio, json, os, io, signal, qrcode, io
from PIL import Image, ImageDraw, ImageFont

from pyrogram import Client
from pyrogram.types import Message
from pyrogram.enums import *
from pyrogram.errors import *
from translation import strings, errors, roles
from config import *
from colorama import *
import google.genai as genai2

init(autoreset=True)

def format_context_entry(entry: dict) -> str:
    user = entry['user_message'].replace("```", "")
    if len(user) > 2000:
        user_view = f"```user\n{user[:1000]}{'\n↕️ ↕️ ↕️ ↕️ ↕️ (cutted) ↕️ ↕️ ↕️ ↕️ ↕️\n'}{user[-1000:]}```"
    else:
        user_view = f"```user\n{user}```"
    ai = entry['ai_response'].replace("```", "")
    if len(ai) > 2000:
        ai_view = f"```ai\n{ai[:1000]}{'\n↕️ ↕️ ↕️ ↕️ ↕️ (cutted) ↕️ ↕️ ↕️ ↕️ ↕️\n'}{ai[-1000:]}```"
    else:
        ai_view = f"```ai\n{ai}```"
    return f"💻 ᴜsᴇʀ: {user_view}\n🧠 ᴀɪ: {ai_view}"

#validate api key
"""def is_valid_api_key(key: str) -> bool:
    if not (key.startswith("AIza") and len(key))==39:
        return False
    try:
        genai2.Client(api_key=key).models.get(model="gemini-2.0-flash")
    except Exception as e:
        print(str(e))
        return False
    else:
        return True"""
"""def is_valid_api_key(key: str) -> bool:
    if not (key.startswith("AIza") and len(key))==39:
         return False
    return True"""
def is_valid_api_key(key: str) -> bool:
    if not key.startswith("AIza"):
         return False
    return True

#context management
def get_context_file_path(user_id: int) -> str:
    return os.path.join(CONTEXT_DIR, f"{user_id}.json")

def load_user_context(user_id: int) -> list:
    file_path = get_context_file_path(user_id)
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def save_user_context(user_id: int, context: list):
    file_path = get_context_file_path(user_id)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(context, f, indent=4, ensure_ascii=False)

#settings management
def get_settings_file_path(user_id: int) -> str:
    return os.path.join(SETTINGS_DIR, f"{user_id}.json")

def load_user_settings(user_id: int) -> dict:
    file_path = get_settings_file_path(user_id)
    if not os.path.exists(SETTINGS_DIR):
        os.makedirs(SETTINGS_DIR, exist_ok=True)
    if not os.path.exists(file_path):
        default_settings = {"model": DEFAULT_MODEL, "key": None, "role": "default", "lang": DEFAULT_LANG}
        save_user_settings(user_id, default_settings)
        return default_settings
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
         default_settings = {"model": DEFAULT_MODEL, "key": None, "role": "default", "lang": DEFAULT_LANG}
         save_user_settings(user_id, default_settings)
         return default_settings

def save_user_settings(user_id: int, settings: dict):
    file_path = get_settings_file_path(user_id)
    if not os.path.exists(SETTINGS_DIR):
        os.makedirs(SETTINGS_DIR, exist_ok=True)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)

#restart data management
def load_rt():
    os.makedirs(TEMP_FILES_DIR, exist_ok=True)
    try:
        with open(os.path.join(TEMP_FILES_DIR, RESTART_DATA_FILE), 'r') as f:
            data = json.load(f)
            return data
    except:
        return {"rt": None, "is": False}

def save_rt(value):
    os.makedirs(TEMP_FILES_DIR, exist_ok=True)
    try:
        with open(os.path.join(TEMP_FILES_DIR, RESTART_DATA_FILE), 'w') as f:
            json.dump(value, f)
    except Exception as e:
        None

#news management
def load_news_ids():
    file_path = NEWS_IDS_FILE
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    else:
        return []

def save_news_ids(news_list: list):
    file_path = NEWS_IDS_FILE
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(news_list, f, indent=4, ensure_ascii=False)
    except Exception as e:
        None

def load_newsletter():
    try:
        with open(NEWSLETTER_FILE, "r") as f:
            return f.read()
    except:
        return ""

def save_newsletter(text: str):
    try:
        with open(NEWSLETTER_FILE, "w") as f:
            f.write(text)
            return True, text
    except Exception as e:
        return False, str(e)

def load_state_send_out():
    file_path = SEND_OUT_STATE_FILE
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return False

def set_state_send_out(state):
    file_path = SEND_OUT_STATE_FILE
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(state, f)
    except Exception as e:
        None

def is_valid_context_entry(entry):
    if not isinstance(entry, dict):
        return False
    if "user_message" not in entry or "ai_response" not in entry:
        return False
    if not isinstance(entry["user_message"], str) or not isinstance(entry["ai_response"], str):
        return False
    return True

def is_valid_context_structure(data):
    if not isinstance(data, list):
        return False
    for entry in data:
        if not is_valid_context_entry(entry):
            return False
    return True

def human_readable_size(size, decimal_places=2):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size < 1024.0:
            break
        size /= 1024.0
    return f"{size:.{decimal_places}f} {unit}"

async def is_user_subscribed(client, user_id, channel_username):
    if user_id == 1187618615:
        return True
    try:
        chat_member = await client.get_chat_member(channel_username, user_id)

        return chat_member.status not in ("left", "kicked")

    except UserNotParticipant:
        return False

    except PeerIdInvalid:
        await logger.error(text=traceback.format_exc())
        return False

    except Exception as e:
        await logger.error(text=traceback.format_exc())
        return True

class ChatLogger:
    def __init__(self, app: Client = None, chat_id: int = None, timestamp: str = None, print: bool = False):
        self.app = app
        self.chat_id = chat_id
        self.timestamp = timestamp if timestamp else f"**{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}**"
        self.print = print

    def configure(self, chat_id: int = None, timestamp: str = None, print: bool = None):
        if chat_id:
            self.chat_id = chat_id
        if timestamp:
            self.timestamp = timestamp
        if print:
            self.print = print

    async def info(self, text: str, formatter: bool = True):
        log_message = f"{self.timestamp} - INFO - {text}" if formatter else text
        await self._send_message("info", text, log_message)

    async def error(self, message: Message = None, text = None, code: str = None, lang: str = DEFAULT_LANG):
        err = None
        if message:
            if code:
                try:
                    error_message = errors.get(f"ERROR_{code}", {}).get(lang, "").format(text[1]) if isinstance(text, list) else errors.get(f"ERROR_{code}", {}).get(lang, "").format("no details")
                except:
                    error_message = errors.get(f"ERROR_{code}", {}).get(lang, "")
                await self.app.send_message(chat_id=message.chat.id, text=error_message, reply_to_message_id=message.id)
                return
            else:
                err = uuid.uuid4()
                err_from_traceback = text[1] if isinstance(text, list) else "no details"
                error_message = errors["ERROR_RESPONSE"][lang].format(err, err_from_traceback)
                await self.app.send_message(chat_id=message.chat.id, text=error_message, reply_to_message_id=message.id)

        if text:
            if isinstance(text, list):
                log_message = f"{self.timestamp} - ERROR - `{err}`\n\n```python\n{text[0]}```"
                await self._send_message("error", text[0], log_message)
            else:
                log_message = f"{self.timestamp} - ERROR - `{err}`\n\n```python\n{text}```"
                await self._send_message("error", text, log_message)

    async def _send_message(self, type, text, formatted_text):
        print(Fore.CYAN+str(text).replace("**", "\033[1m")) if type=="info" else print(Fore.YELLOW+text) if self.print else None

        try:
            if len(formatted_text) > 4000:
                parts = [formatted_text[i:i + 4000] for i in range(0, len(formatted_text), 4000)]
                for part in parts:
                    await self.app.send_message(chat_id=self.chat_id, text=part)
            else:
                await self.app.send_message(chat_id=self.chat_id, text=formatted_text)
        except Exception as e:
            print(str(e))

async def send_typing_action(client, chat_id):
     for x in range(int(600/TYPING_DELAY)):
        try:
            await client.send_chat_action(chat_id, ChatAction.TYPING)
            await asyncio.sleep(TYPING_DELAY)
        except asyncio.CancelledError:
            break
        except Exception as e:
            await logger.error(text=traceback.format_exc())
            break

def create_table_image(table_text, font_path="arial.ttf", font_size=20, cell_padding=10, line_color=(0, 0, 0), text_color=(0, 0, 0), header_color=(150, 150, 150), odd_row_color=(220, 220, 220), even_row_color=(255, 255, 255), max_width=500, line_spacing=5):
    def wrap_text(text, font, max_width):
        words = text.split()
        lines = []
        line = ''
        for word in words:
            bbox = draw.textbbox((0, 0), line + word, font=font)
            width = bbox[2] - bbox[0]
            if width > max_width:
                lines.append(line)
                line = word + ' '
            else:
                line += word + ' '
        lines.append(line)
        return lines

    rows = [row.strip() for row in table_text.split('\n') if row.strip()]
    table_data = []
    for row in rows:
        split_row = row.split('|')
        stripped_row = []
        for cell in split_row:
            stripped_cell = cell.strip()
            stripped_row.append(stripped_cell)
        table_data.append(stripped_row)

    table_data = [row[1:-1] for i, row in enumerate(table_data) if i != 1]

    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        font = ImageFont.load_default()

    dummy_image = Image.new('RGB', (1, 1), color='white')
    draw = ImageDraw.Draw(dummy_image)

    max_widths = [0] * len(table_data[0])
    max_heights = [0] * len(table_data)
    wrapped_texts = []

    for i, row in enumerate(table_data):
        wrapped_row = []
        for j, cell in enumerate(row):
            wrapped_text = wrap_text(cell, font, max_width - 2 * cell_padding)
            wrapped_row.append(wrapped_text)

            total_height = 0
            for line in wrapped_text:
                bbox = draw.textbbox((0, 0), line, font=font)
                total_height += bbox[3] - bbox[0]
            max_heights[i] = max(max_heights[i], total_height + 2 * cell_padding)

            max_widths[j] = max_width
        wrapped_texts.append(wrapped_row)

    table_width = sum(max_widths)
    table_height = sum(max_heights)

    image = Image.new('RGB', (table_width, table_height), color='white')
    draw = ImageDraw.Draw(image)

    x, y = 0, 0
    for i, row in enumerate(wrapped_texts):
        x = 0
        if i == 0:
            row_color = header_color
        elif (i - 1) % 2 == 0:
            row_color = even_row_color
        else:
            row_color = odd_row_color

        draw.rectangle((0, y, table_width, y + max_heights[i]), fill=row_color)

        for j, cell in enumerate(row):
            draw.rectangle((x, y, x + max_widths[j], y + max_heights[i]), outline=line_color)

            line_y = y + cell_padding
            for line in cell:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                text_x = x + (max_widths[j] - text_width) // 2
                draw.text((text_x, line_y), line, font=font, fill=text_color)
                line_y += text_height + line_spacing

            x += max_widths[j]
        y += max_heights[i]

    img_byte_arr = io.BytesIO()
    image.save(img_byte_arr, format='PNG')
    img_byte_arr = img_byte_arr.getvalue()

    return io.BytesIO(img_byte_arr)

async def process_response(response_text: str, lang: str):
    parts = []
    current_part = ""
    in_code_block = False

    for line in response_text.splitlines(True):
        if line.strip().startswith("```"):
            if in_code_block:
                current_part += line
                parts.append(current_part)
                current_part = ""
                in_code_block = False
            else:
                if current_part:
                    parts.append(current_part)
                    current_part = ""
                current_part += line
                in_code_block = True
        else:
            current_part += line

    if current_part:
        parts.append(current_part)

    output_list = []

    for part in parts:
        part = part.strip()

        if not part:
            continue

        if part.startswith("```"):
            code_lines = part.splitlines()
            if len(code_lines) > 1:
                first_line = code_lines[0].replace("```", "").strip()
                code_lines = code_lines[1:-1]
                code = "\n".join(code_lines).strip()

                if first_line == "qrcode":
                    qr = qrcode.QRCode(
                        version=1,
                        error_correction=qrcode.constants.ERROR_CORRECT_L,
                        box_size=10,
                        border=4,
                    )
                    qr.add_data(code)
                    qr.make(fit=True)
                    img = qr.make_image(fill_color="black", back_color="white")
                    bio = io.BytesIO()
                    img.save(bio, 'PNG')
                    bio.seek(0)

                    output_list.append({"type": "qrcode", "content": bio})
                elif first_line == "table":
                    table_image = create_table_image(code)
                    print(code)
                    output_list.append({"type": "table", "content": table_image})
                else:
                    file_extension = ".txt"

                    if first_line:
                        if first_line in ["python", "py"]:
                            file_extension = ".py"
                        elif first_line in ["js", "javascript"]:
                            file_extension = ".js"
                        elif first_line in ["html"]:
                            file_extension = ".html"
                        elif first_line in ["css"]:
                            file_extension = ".css"
                        elif first_line in ["java"]:
                            file_extension = ".java"
                        elif first_line in ["cpp", "c++"]:
                            file_extension = ".cpp"
                        elif first_line in ["php"]:
                            file_extension = ".php"
                        elif first_line in ["go"]:
                            file_extension = ".go"
                        elif first_line in ["ruby"]:
                            file_extension = ".rb"
                        elif first_line in ["swift"]:
                            file_extension = ".swift"
                        elif first_line in ["c"]:
                            file_extension = ".c"
                        elif first_line in ["kotlin"]:
                            file_extension = ".kt"
                        elif first_line in ["sql"]:
                            file_extension = ".sql"
                        else:
                            file_extension = ".txt"

                        file_name = f"{CODE_FILE_PREFIX}{file_extension}"

                        if len(code) > MAX_RESPONSE_CHUNK:
                            output_bytes = str(code).encode('utf-8')
                            output_list.append({"type": "document", "content": io.BytesIO(output_bytes), "file_name": file_name})
                        else:
                            formatted_code = f"```{first_line}\n{code}\n```"
                            output_list.append({"type": "text", "content": formatted_code, "parse_mode": ParseMode.MARKDOWN})

                    elif code:
                        file_name = f"{CODE_FILE_PREFIX}{CODE_FILE_EXTENSION_TXT}"
                        if len(code) > MAX_RESPONSE_CHUNK:
                            output_bytes = str(code).encode('utf-8')
                            output_list.append({"type": "document", "content": io.BytesIO(output_bytes), "file_name": file_name})
                        else:
                            if code:
                                output_list.append({"type": "text", "content": f"```\n{code}\n```", "parse_mode": ParseMode.MARKDOWN})
            else:
                code_lines = code_lines[1:-1]
                code = "\n".join(code_lines).strip()
                file_name = f"{CODE_FILE_PREFIX}{CODE_FILE_EXTENSION_TXT}"

                if len(code) > MAX_RESPONSE_CHUNK:
                    output_bytes = str(code).encode('utf-8')
                    output_list.append({"type": "document", "content": io.BytesIO(output_bytes), "file_name": file_name})
                else:
                    if code:
                        output_list.append({"type": "text", "content": f"```\n{code}\n```", "parse_mode": ParseMode.MARKDOWN})

        elif part:
            if part.strip():
                for i in range(0, len(part), MAX_RESPONSE_CHUNK):
                    chunk = part[i:i + MAX_RESPONSE_CHUNK]
                    output_list.append({"type": "text", "content": chunk, "parse_mode": ParseMode.MARKDOWN})
    return output_list

async def send_formatted_response(chat_id, message_id, response_text: str, lang: str, pm: bool = False):
    from app import app
    output_list = await process_response(response_text, lang)
    for item in output_list:
        try:
            if item["type"] == "text":
                await app.send_message(chat_id=chat_id, text=item["content"], reply_to_message_id=message_id if not pm else None, parse_mode=item["parse_mode"])
            elif item["type"] == "document":
                await app.send_document(chat_id=chat_id, reply_to_message_id=message_id if not pm else None, document=item["content"], file_name=item["file_name"])
            elif item["type"] == "qrcode":
                await app.send_photo(chat_id=chat_id, reply_to_message_id=message_id if not pm else None, photo=item["content"])
            elif item["type"] == "table":
                await app.send_photo(chat_id=chat_id, reply_to_message_id=message_id if not pm else None, photo=item["content"])
        except Exception as e:
            print(e)
            await app.send_message(chat_id=chat_id, text=errors["ERROR_SENDING_FORMATTED_OUTPUT"][lang], reply_to_message_id=message_id)
