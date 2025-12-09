from pyrogram import Client
from pyrogram.types import *
from pyrogram.enums import ChatType, ChatAction, ParseMode
from pyrogram.errors import *

import asyncio, traceback, base64, random
import google.generativeai as genai
from PIL import Image
from io import BytesIO
from google import genai as genai2
from google.genai import types
from pathlib import Path

from translation import *
from config import *
from utils import *
from translation import *

from app import app, logger

async def process_invalid_command(client: Client, message: Message):
    lang = load_user_settings(message.from_user.id).get("lang", DEFAULT_LANG)
    await message.reply(strings["UNKNOWN_COMMAND"][lang])
    return

async def process_text_query(client: Client, message: Message, chat_locks):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    is_subscribed = await is_user_subscribed(client, user_id, TGCHANNEL)
    if not is_subscribed:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["SUBSCRIBE_TO_CHANNEL"][lang], url=f"https://t.me/{TGCHANNEL}")
                ]
            ]
        )
        await message.reply_text(strings["PLZ_SUBSCRIBE_TO_CHANNEL"][lang], reply_markup=keyboard)
        return

    if load_rt()["is"]:
        await message.reply(strings["BOT_RESTARTING"][lang])
        return

    mode = settings.get("mode", "default")
    role = settings.get("role", "default")
    chat_id = message.chat.id
    if chat_id not in chat_locks:
        chat_locks[chat_id] = asyncio.Lock()

    chat_lock = chat_locks[chat_id]

    if chat_lock.locked():
        status_message = await message.reply(strings["RESPONSE_BOT_BUSY"][lang])
        await chat_lock.acquire()
        await status_message.delete()
        chat_lock.release()
    else:
        async with chat_lock:
            typing_task = asyncio.create_task(send_typing_action(client, chat_id))
            try:
                filepath = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
                if os.path.exists(filepath):
                    with open(filepath, "r"):
                        if os.path.getsize(filepath) > CONTEXT_LIMIT_FILE and settings["key"] is None:
                            await message.reply(strings["RESPONSE_CONTEXT_SIZE_EXCEEDED"][lang])
                            typing_task.cancel()
                            return
                query = message.text.strip() if message.chat.type == ChatType.PRIVATE else message.text[1:].strip() if message.text.startswith("?") else message.text.strip()
                if not query:
                    typing_task.cancel()
                    return
                user_context = load_user_context(user_id)
                contents = []
                new_context = []

                for item in user_context:
                    if "user_message" in item and "ai_response" in item:
                        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=item["user_message"])]))
                        contents.append(types.Content(role="model", parts=[types.Part.from_text(text=item["ai_response"])]))
                        new_context.append(item)

                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=query)]))

                SYSTEM_INSTRUCTION = roles[role]["SYSTEM_INSTRUCTION"][lang]

                client2 = genai2.Client(api_key=settings["key"] if settings["key"] else random.choice(API_KEYS))

                if mode == "default":
                    model_name = settings["model"] if settings["key"] else DEFAULT_MODEL
                    response = await client2.aio.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION)
                    )

                elif mode == "search":
                    response = await client2.aio.models.generate_content(
                        model=settings["model"],
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_INSTRUCTION,
                            tools=[
                                types.Tool(
                                    google_search=types.GoogleSearch()
                                )
                            ]
                       ),
                    )

                elif mode == "image":
                    response = await client2.aio.models.generate_content(
                        model="gemini-2.5-flash-image-preview",
                        contents=query,
                        config=types.GenerateContentConfig(
                          response_modalities=['TEXT', 'IMAGE']
                        )
                    )

                    if hasattr(response, 'candidates'):
                        for part in response.candidates[0].content.parts:
                            if part.inline_data is not None:
                                image = Image.open(BytesIO((part.inline_data.data)))
                                image_bytes = BytesIO()
                                image.save(image_bytes, format='PNG')
                                image_bytes.seek(0)
                                await message.reply_photo(image_bytes)
                                return
                    else:
                        await message.reply(errors["EMPTY_RESPONSE"][lang])
                        return

                response_text = response.text

                if response_text:
                    new_context.append({"user_message": query, "ai_response": response_text})
                    save_user_context(user_id, new_context)

                    await send_formatted_response(message.chat.id, message.id, response_text, lang, pm=message.chat.type==ChatType.PRIVATE)
                else:
                    await message.reply(errors["EMPTY_RESPONSE"][lang])

            except Exception as e:
                code = getattr(e, 'code', None)
                await logger.error(message=message, text=[traceback.format_exc(), str(e)], code=code, lang=lang)
            finally:
                typing_task.cancel()
                await app.send_chat_action(chat_id, ChatAction.CANCEL)


async def process_image_query(client: Client, message: Message, chat_locks):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    model = settings["model"]
    role = settings.get("role", "default")
    lang = settings.get("lang", "ru_RU")
    is_subscribed = await is_user_subscribed(client, user_id, TGCHANNEL)
    if not is_subscribed:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["SUBSCRIBE_TO_CHANNEL"][lang], url=f"https://t.me/{TGCHANNEL}")
                ]
            ]
        )
        await message.reply_text(strings["PLZ_SUBSCRIBE_TO_CHANNEL"][lang], reply_markup=keyboard)
        return

    if load_rt()["is"]:
        await message.reply("Извините, но вы не можете пользоваться ботом в данный момент, так как происходит рестарт.")
        return

    mode = settings.get("mode", "default")
    role = settings.get("role", "default")
    chat_id = message.chat.id
    if chat_id not in chat_locks:
        chat_locks[chat_id] = asyncio.Lock()

    chat_lock = chat_locks[chat_id]

    if chat_lock.locked():
        status_message = await message.reply(strings["RESPONSE_BOT_BUSY"][lang])
        await chat_lock.acquire()
        await status_message.delete()
        chat_lock.release()
    else:
        async with chat_lock:
            typing_task = asyncio.create_task(send_typing_action(client, chat_id))
            try:
                filepath = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
                if os.path.exists(filepath):
                    with open(filepath, "r"):
                        if os.path.getsize(filepath) > CONTEXT_LIMIT_FILE and settings["key"] is None:
                            await message.reply(strings["RESPONSE_CONTEXT_SIZE_EXCEEDED"][lang])
                            typing_task.cancel()
                            return
                if message.reply_to_message and message.reply_to_message.photo:
                    image_message = message.reply_to_message
                else:
                    image_message = message

                file_path = await client.download_media(image_message)

                with open(file_path, "rb") as f:
                     image_data = f.read()

                prompt_text = strings["PROMPT_IMAGE_DESCRIBE"][lang]
                SYSTEM_INSTRUCTION = roles[role]["SYSTEM_INSTRUCTION"][lang]
                if message.caption:
                     prompt_text = f"{message.caption}"
                elif message.text and (message.text.startswith("?") or message.reply_to_message.from_user.username == f"{BOT_USERNAME}"):
                     prompt_text = message.text[1:].strip() if message.text.startswith("?") else message.text.strip()

                user_context = load_user_context(user_id)

                messages = []
                new_context = []
                for item in user_context:
                    if "user_message" in item and "ai_response" in item:
                        messages.append(types.Content(role="user", parts=[types.Part.from_text(text=item["user_message"])]))
                        messages.append(types.Content(role="model", parts=[types.Part.from_text(text=item["ai_response"])]))
                        new_context.append(item)

                messages.append(types.Content(role="user", parts=[
                    types.Part.from_bytes(
                        data=image_data,
                        mime_type='image/jpeg',
                    ),
                ]))

                client2 = genai2.Client(api_key=settings["key"] if settings["key"] else random.choice(API_KEYS))

                response = await client2.aio.models.generate_content(
                    model=model,
                    contents=messages,
                    config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION)
                )

                response_text = response.text
                if response_text:
                    if prompt_text != strings["PROMPT_IMAGE_DESCRIBE"][lang]:
                        new_context.append({"user_message": prompt_text, "ai_response": response_text})
                        save_user_context(user_id, new_context)
                    await send_formatted_response(message.chat.id, message.id, response_text, lang, pm=message.chat.type==ChatType.PRIVATE)
                else:
                    await message.reply(errors["EMPTY_RESPONSE"][lang])

                os.remove(file_path)
            except Exception as e:
                code = getattr(e, 'code', None)
                await logger.error(message=message, text=[traceback.format_exc(), str(e)], code=code, lang=lang)

            finally:
                if os.path.exists(file_path):
                    os.remove(file_path)
                typing_task.cancel()
                await app.send_chat_action(chat_id, ChatAction.CANCEL)


async def process_document_query(client: Client, message: Message, chat_locks):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    is_subscribed = await is_user_subscribed(client, user_id, TGCHANNEL)
    if not is_subscribed:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["SUBSCRIBE_TO_CHANNEL"][lang], url=f"https://t.me/{TGCHANNEL}")
                ]
            ]
        )
        await message.reply_text(strings["PLZ_SUBSCRIBE_TO_CHANNEL"][lang], reply_markup=keyboard)
        return

    if load_rt()["is"]:
        await message.reply("Извините, но вы не можете пользоваться ботом в данный момент, так как происходит рестарт.")
        return

    chat_id = message.chat.id
    if chat_id not in chat_locks:
        chat_locks[chat_id] = asyncio.Lock()

    chat_lock = chat_locks[chat_id]

    if chat_lock.locked():
        status_message = await message.reply(RESPONSE_BOT_BUSY)
        await chat_lock.acquire()
        await status_message.delete()
        chat_lock.release()
    else:
        async with chat_lock:
            typing_task = asyncio.create_task(send_typing_action(client, chat_id))
            try:
                filepath = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
                if os.path.exists(filepath):
                    with open(filepath, "r"):
                        if os.path.getsize(filepath) > CONTEXT_LIMIT_FILE and settings["key"] is None:
                             await message.reply(strings["RESPONSE_CONTEXT_SIZE_EXCEEDED"][lang])
                             typing_task.cancel()
                             return
                if message.document.mime_type == "application/json":
                    await message.reply(strings["SET_AS_CONTEXT"][lang])
                    return
                if message.document.mime_type != "text/plain":
                    return

                if settings["key"] is None and message.document.file_size > 256 * 1024:
                    await message.reply(strings["RESPONSE_FILE_READ_SIZE_EXCEEDED_NO_KEY"][lang])
                    return
                elif message.document.file_size > 10 * 1024 * 1024:
                    await message.reply(strings["RESPONSE_FILE_READ_SIZE_EXCEEDED"][lang])
                    return

                file_path = await client.download_media(message)

                with open(file_path, "r", encoding="utf-8") as f:
                    query = f.read()

                user_context = load_user_context(user_id)

                contents = []
                new_context = []
                for item in user_context:
                    if "user_message" in item and "ai_response" in item:
                        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=item["user_message"])]))
                        contents.append(types.Content(role="model", parts=[types.Part.from_text(text=item["ai_response"])]))
                        new_context.append(item)

                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=query)]))

                role = settings.get("role", "default")
                SYSTEM_INSTRUCTION = roles[role]["SYSTEM_INSTRUCTION"][lang]

                client2 = genai2.Client(api_key=settings["key"] if settings["key"] else random.choice(API_KEYS))

                if True:

                    model_name = settings["model"] if settings["key"] else DEFAULT_MODEL
                    response = await client2.aio.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION)
                    )

                response_text = response.text
                if response_text:
                    new_context.append({"user_message": query, "ai_response": response_text})
                    save_user_context(user_id, new_context)
                    await send_formatted_response(message.chat.id, message.id, response_text, lang, pm=message.chat.type==ChatType.PRIVATE)
                else:
                    await message.reply(errors["EMPTY_RESPONSE"][lang])

                os.remove(file_path)

            except Exception as e:
                if os.path.exists(file_path):
                    os.remove(file_path)
                code = getattr(e, 'code', None)
                await logger.error(message=message, text=[traceback.format_exc(), str(e)], code=code, lang=lang)

            finally:
                typing_task.cancel()
                await app.send_chat_action(chat_id, ChatAction.CANCEL)

async def process_audio_query(client: Client, message: Message, chat_locks):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    model = settings["model"]
    role = settings.get("role", "default")
    lang = settings.get("lang", DEFAULT_LANG)
    is_subscribed = await is_user_subscribed(client, user_id, TGCHANNEL)
    if not is_subscribed:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["SUBSCRIBE_TO_CHANNEL"][lang], url=f"https://t.me/{TGCHANNEL}")
                ]
            ]
        )
        await message.reply_text(strings["PLZ_SUBSCRIBE_TO_CHANNEL"][lang], reply_markup=keyboard)
        return

    if load_rt()["is"]:
        await message.reply("Извините, но вы не можете пользоваться ботом в данный момент, так как происходит рестарт.")
        return

    chat_id = message.chat.id
    if chat_id not in chat_locks:
        chat_locks[chat_id] = asyncio.Lock()

    chat_lock = chat_locks[chat_id]

    if chat_lock.locked():
        status_message = await message.reply(strings["RESPONSE_BOT_BUSY"][lang])
        await chat_lock.acquire()
        await status_message.delete()
        chat_lock.release()
    else:
        async with chat_lock:
            typing_task = asyncio.create_task(send_typing_action(client, chat_id))
            filepath = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
            if os.path.exists(filepath):
                with open(filepath, "r"):
                    if os.path.getsize(filepath) > CONTEXT_LIMIT_FILE and settings["key"] is None:
                         await message.reply(strings["RESPONSE_CONTEXT_SIZE_EXCEEDED"][lang])
                         typing_task.cancel()
                         return

            if message.reply_to_message and message.reply_to_message.audio:
                audio_message = message.reply_to_message
            else:
                audio_message = message

            file_path = await client.download_media(audio_message)

            prompt = strings["PROMPT_AUDIO_DESCRIBE"][lang]
            if message.text and message.text.startswith("?"):
                prompt = message.text[1:].strip()
            try:
                client2 = genai2.Client(api_key=settings["key"] if settings["key"] else random.choice(API_KEYS))
        
                with open(file_path, "rb") as f:
                    audio_bytes = f.read()
        
                SYSTEM_INSTRUCTION = roles[role]["SYSTEM_INSTRUCTION"][lang]
        
                response = await client2.aio.models.generate_content(
                    model=model,
                    contents=[
                        prompt,
                        types.Part.from_bytes(
                            data=audio_bytes,
                            mime_type='audio/mp3',
                        )
                    ],
                    config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION)
                 )

                response_text = response.text

                user_context = load_user_context(user_id)
                new_context = []

                for item in user_context:
                    if "user_message" in item and "ai_response" in item:
                        new_context.append(item)

                if response_text:
                    new_context.append({"user_message": prompt, "ai_response": response_text})
                    save_user_context(user_id, new_context)
                    await send_formatted_response(message.chat.id, message.id, response_text, lang, pm=message.chat.type==ChatType.PRIVATE)
                else:
                    await message.reply(errors["EMPTY_RESPONSE"][lang])

            except Exception as e:
                if os.path.exists(file_path):
                    os.remove(file_path)
                code = getattr(e, 'code', None)
                await logger.error(message=message, text=[traceback.format_exc(), str(e)], code=code, lang=lang)

            finally:
                if os.path.exists(file_path):
                    os.remove(file_path)
                typing_task.cancel()
                await app.send_chat_action(chat_id, ChatAction.CANCEL)

async def process_video_query(client: Client, message: Message, chat_locks):
    await message.reply("not supported yet")
    return
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    is_subscribed = await is_user_subscribed(client, user_id, TGCHANNEL)
    if not is_subscribed:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["SUBSCRIBE_TO_CHANNEL"][lang], url=f"https://t.me/{TGCHANNEL}")
                ]
            ]
        )
        await message.reply_text(strings["PLZ_SUBSCRIBE_TO_CHANNEL"][lang], reply_markup=keyboard)
        return

    if load_rt()["is"]:
        await message.reply("Извините, но вы не можете пользоваться ботом в данный момент, так как происходит рестарт.")
        return

    chat_id = message.chat.id
    if chat_id not in chat_locks:
        chat_locks[chat_id] = asyncio.Lock()

    chat_lock = chat_locks[chat_id]

    if chat_lock.locked():
        status_message = await message.reply(strings["RESPONSE_BOT_BUSY"][lang])
        await chat_lock.acquire()
        await status_message.delete()
        chat_lock.release()
    else:
        async with chat_lock:
            typing_task = asyncio.create_task(send_typing_action(client, chat_id))
            filepath = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
            if os.path.exists(filepath):
                with open(filepath, "r"):
                    if os.path.getsize(filepath) > CONTEXT_LIMIT_FILE and settings["key"] is None:
                         await message.reply(strings["RESPONSE_CONTEXT_SIZE_EXCEEDED"][lang])
                         return

            if message.reply_to_message and message.reply_to_message.video:
                video_message = message.reply_to_message
            else:
                video_message = message

            file_path = await client.download_media(video_message)

            if settings["key"]:
                genai.configure(api_key=settings["key"])
            else:
                api_key = random.choice(API_KEYS)
                genai.configure(api_key=api_key)

            try:
                myfile = genai.upload_file(file_path)

                if settings["key"]:
                    model = genai.GenerativeModel(settings["model"])
                else:
                    model = genai.GenerativeModel(DEFAULT_MODEL)

                prompt = "Опиши что происходит на видео."
                if message.caption:
                     prompt = f"{message.caption}"
                elif message.text and (message.text.startswith("?") or message.reply_to_message.from_user.username == f"{BOT_USERNAME}"):
                     prompt = message.text[1:].strip() if message.text.startswith("?") else message.text.strip()

                result = await asyncio.to_thread(model.generate_content, [myfile, prompt])
                response_text = result.text

                user_context = load_user_context(user_id)
                new_context = []

                for item in user_context:
                    if "user_message" in item and "ai_response" in item:
                        new_context.append(item)

                if response_text:
                    new_context.append({"user_message": prompt, "ai_response": response_text})
                    save_user_context(user_id, new_context)
                    await send_formatted_response(message.chat.id, message.id, response_text, lang, pm=message.chat.type==ChatType.PRIVATE)
                else:
                    await message.reply(errors["EMPTY_RESPONSE"][lang])

            except Exception as e:
                if os.path.exists(file_path):
                    os.remove(file_path)
                code = getattr(e, 'code', None)
                await logger.error(message=message, text=traceback.format_exc(), code=code, lang=lang)

            finally:
                if os.path.exists(file_path):
                    os.remove(file_path)
                typing_task.cancel()
                await app.send_chat_action(chat_id, ChatAction.CANCEL)

async def process_voice_query(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    model = settings["model"]
    role = settings.get("role", "default")
    lang = settings.get("lang", DEFAULT_LANG)

    chat_id = message.chat.id

    typing_task = asyncio.create_task(send_typing_action(client, chat_id))
    try:
        filepath = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
        if os.path.exists(filepath):
            with open(filepath, "r"):
                if os.path.getsize(filepath) > CONTEXT_LIMIT_FILE and settings["key"] is None:
                     await message.reply(strings["RESPONSE_CONTEXT_SIZE_EXCEEDED"][lang])
                     return

        voice_message = message

        file_path = await client.download_media(voice_message)

        client2 = genai2.Client(api_key=settings["key"] if settings["key"] else random.choice(API_KEYS))

        with open(file_path, "rb") as f:
            audio_bytes = f.read()

        SYSTEM_INSTRUCTION = roles[role]["SYSTEM_INSTRUCTION"][lang]

        response = await client2.aio.models.generate_content(
            model=model,
            contents=[
                "Преобразуй эту запись в текст. Только в текст.",
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type='audio/ogg',
                )
            ],
            config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION)
         )

        response_text = response.text

        await send_formatted_response(message.chat.id, message.id, response_text, lang, pm=message.chat.type==ChatType.PRIVATE)

        if os.path.exists(file_path):
            os.remove(file_path)

    except Exception as e:
        print(str(e))
        if os.path.exists(file_path):
            os.remove(file_path)
        code = getattr(e, 'code', None)
        await logger.error(message=message, text=[traceback.format_exc(), str(e)], code=code, lang=lang)

    finally:
        typing_task.cancel()
        await app.send_chat_action(chat_id, ChatAction.CANCEL)

async def inline_query_handler(client: Client, query):
    user_id = query.from_user.id
    user_settings = load_user_settings(user_id)
    lang = user_settings.get("lang", DEFAULT_LANG)

    if not query.query:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["INLINE_GO_TO_MENU"][lang], url=f"https://t.me/{BOT_USERNAME}?start=menu")
                ]
            ]
        )

        results = [
                InlineQueryResultArticle(
                    title=strings["INLINE_GO_TO_MENU_IN_WORD"][lang],
                    description=strings["INLINE_DESCRIPTION_GO_TO_MENU"][lang],
                    input_message_content=InputTextMessageContent(
                        strings["INLINE_GO_TO_MENU_RESULT"][lang]
                    ),
                    reply_markup=keyboard,
                    thumb_url = "https://i.ibb.co/sdS90HXJ/IMG-20250212-231302-238.jpg",
                    thumb_width=480,
                    thumb_height=480,
                ),
                InlineQueryResultArticle(
                    title=strings["FAST_SETTING_INLINE_TEXT"][lang],
                    description=strings["FAST_SETTING_INLINE_DESC_TEXT"][lang],
                    input_message_content=InputTextMessageContent(
                        strings["FAST_SETTING_TEXT"][lang]
                    ),
                    reply_markup=keyboard,
                    thumb_url = "https://i.ibb.co/sdS90HXJ/IMG-20250212-231302-238.jpg",
                    thumb_width=480,
                    thumb_height=480,
                ),
            ]

        switchs = ["ADVISE_GO_TO_THE_TGCHANNEL", "ADVISE_PUT_QUESTION_MARK", "ADVISE_THX_FOR_USE", "ADVISE_HAVE_SUGGESTIONS", "ADVISE_API_KEY_UNLIMITLESS_AI"]

        rand = random.randint(0, 4)

        await query.answer(results, cache_time=0, switch_pm_text=strings["INLINE_ADVICES"][switchs[rand]][lang], switch_pm_parameter=switchs[rand])
        return

    is_subscribed = await is_user_subscribed(client, user_id, TGCHANNEL)
    if not is_subscribed:
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["SUBSCRIBE_TO_CHANNEL"][lang], url=f"https://t.me/{TGCHANNEL}")
                ]
            ]
        )
        await query.answer(
            [
                InlineQueryResultArticle(
                    title=strings["SUBSCRIBE_TO_CHANNEL"][lang],
                    input_message_content=InputTextMessageContent(
                        strings["PLZ_SUBSCRIBE_TO_CHANNEL"][lang]
                    ),
                    reply_markup=keyboard
                )
            ],
            cache_time=0
        )
        return

    if user_settings["key"] is None:
        keyboard_api_key = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["API_KEY_TEXT"][lang], url=f"https://t.me/{BOT_USERNAME}?start=api_key")
                ]
            ]
        )
        await query.answer(
            [
                InlineQueryResultArticle(
                    title=strings["INLINE_API_KEY_PLZ_SET_BLYAT"][lang],
                    description=strings["INLINE_API_KEY_PLZ_SET_NOTICE"][lang],
                    input_message_content=InputTextMessageContent(strings["RESPONSE_API_KEY_NOT_SET"][lang]),
                    reply_markup=keyboard_api_key,
                )
            ],
            cache_time=0
        )
        return

    user_query = query.query.strip()

    if user_query.startswith("/s"):
        args = user_query.split(maxsplit=2)[1:]
        try:
            keyword = args[0]
        except:
            await query.answer(
                [
                    InlineQueryResultArticle(
                        title="unknown key",
                        description="unknown",
                        input_message_content=InputTextMessageContent(strings["FAST_SETTING_TEXT"][lang])
                    )
                ],
                cache_time=0
            )
            return
        if keyword == "rc":
            file_path = get_context_file_path(user_id)
            if os.path.exists(file_path):
                await app.send_document(chat_id=user_id, document=file_path, file_name=os.path.basename(file_path))
                os.remove(file_path)
                await query.answer(
                    [
                        InlineQueryResultArticle(
                            title="✅ Success",
                            description="Context has been reset",
                            input_message_content=InputTextMessageContent(strings["RESPONSE_CONTEXT_RESET"][lang])
                        )
                    ],
                    cache_time=0
                )
            else:
                await query.answer(
                    [
                        InlineQueryResultArticle(
                            title="❌ Unsuccessfull",
                            description="Context doesnt exists",
                            input_message_content=InputTextMessageContent(strings["RESPONSE_CONTEXT_NOT_FOUND"][lang])
                        )
                    ],
                    cache_time=0
                )
                return
        else:
            await query.answer(
                [
                    InlineQueryResultArticle(
                        title="unknown key",
                        description="unknown",
                        input_message_content=InputTextMessageContent(strings["FAST_SETTING_TEXT"][lang])
                    )
                ],
                cache_time=0
            )
            return


    if user_query.endswith("?") and len(user_query)>1:
        user_query = user_query[:-1].strip()
        search = user_settings.get("search", False)

        try:
            user_context = load_user_context(user_id)
            messages = []
            contents = []
            new_context = []

            for item in user_context:
                if "user_message" in item and "ai_response" in item:
                    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=item["user_message"])]))
                    contents.append(types.Content(role="model", parts=[types.Part.from_text(text=item["ai_response"])]))
                    new_context.append(item)

            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_query)]))

            search = user_settings.get("search", False)
            mode = user_settings.get("mode", False)
            SYSTEM_INSTRUCTION = roles["via"]["SYSTEM_INSTRUCTION"][lang]

            client2 = genai2.Client(api_key=user_settings["key"] if user_settings["key"] else random.choice(API_KEYS))
            if mode == "search":
                if user_settings["model"] in BANNED_GOOGLE_SEARCH_MODELS:
                    await query.answer(
                        [
                            InlineQueryResultArticle(
                                title=strings["RESPONSE_MODEL_IN_BANNED_MODELS"][lang],    input_message_content=InputTextMessageContent(strings["RESPONSE_MODEL_IN_BANNED_MODELS"][lang])
                                )
                        ],
                        cache_time=0
                    )
                    return

                response = await client2.aio.models.generate_content(
                    model=user_settings["model"],
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        tools=[
                            types.Tool(
                                google_search=types.GoogleSearch()
                            )
                        ]
                   ),
                )
            else:
                model_name = user_settings["model"] if user_settings["key"] else DEFAULT_MODEL
                response = await client2.aio.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION)
                )

            response_text = response.text
            if response_text:
                new_context.append({"user_message": user_query, "ai_response": response_text})
                save_user_context(user_id, new_context)

                await query.answer(
                    [
                        InlineQueryResultArticle(
                            title=strings["INLINE_RESPONSE"]["ANSWER_FROM_GEMINI"][lang],
                            description=f"{response_text.replace('```', '').replace('*', '')[:30]}{'...' if len(response_text)>30 else ''}",
                            input_message_content=InputTextMessageContent(strings["INLINE_RESPONSE"]["QUESTION"][lang] + f"\n{user_query}\n\n" + strings["INLINE_RESPONSE"]["ANSWER_FROM_AI"][lang] + f"\n{response_text[:3950]}"),
                            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Задать вопрос", switch_inline_query_current_chat=" ")]])
                        )
                    ],
                    cache_time=0
                )
            else:
                await query.answer(
                    [
                        InlineQueryResultArticle(
                            title=strings["EMPTY_RESPONSE"][lang],
                            input_message_content=InputTextMessageContent(strings["EMPTY_RESPONSE"][lang])
                        )
                    ],
                    cache_time=0
                ) 

        except Exception as e:
            code = getattr(e, 'code', None)
            await logger.error(text=traceback.format_exc())
            await query.answer(
                [
                    InlineQueryResultArticle(
                        title="❌ Error",
                        description="Ask about error to @neyxezz.",
                        input_message_content=InputTextMessageContent(f"❌ error: {e}")
                    )
                ],
                cache_time=0
            )
    else:
        await query.answer(
            [
                InlineQueryResultArticle(
                    title=strings["INLINE_TRIGGER_SYMBOL_NOT_IN_END"][lang],
                    description=strings["INLINE_DESCRIPTION_TRIGGER_SYMBOL_NOT_IN_END"][lang],
                    thumb_url = "https://i.ibb.co/prvJ53j9/depositphotos-225582312-stock-illustration-cartoon-doodle-question-mark.webp",
                    thumb_width=480,
                    thumb_height=480,
                    input_message_content=InputTextMessageContent(strings["INLINE_TRIGGER_SYMBOL_NOT_IN_END"][lang])
                )
            ],
            cache_time=0
        )

