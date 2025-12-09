from pyrogram import Client
from pyrogram.types import Message
from pyrogram.enums import ChatType, ChatAction, ParseMode

import asyncio, traceback, time, os, sys, json

from callback_handlers import *
from admin_utils import *
from utils import *
from translation import *
from keyboards import *
from config import *

from app import app, logger

async def process_context_command(client, message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    if message.chat.type != ChatType.PRIVATE:
        await message.reply(strings["ONLY_IN_PRIVATE"][lang])
        return

    context = load_user_context(user_id)
    if not context:
        await message.reply_text(strings["RESPONSE_CONTEXT_NOT_FOUND"][lang])
        return

    current_index = len(context) - 1
    text = format_context_entry(context[current_index])

    reply_markup = get_context_keyboard(context, current_index, page=0, context_length = len(context), user_id=user_id)
    await message.reply_text(text, reply_markup=reply_markup)

async def process_privacy_policy_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    await message.reply(strings["RESPONSE_PRIVACY_POLICY"][lang])

async def process_faq_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    await message.reply(strings["FAQ_COMMAND_TEXT"][lang])

async def process_send_out_command(client: Client, message: Message):
    if message.from_user.id not in ALLOWED:
        return

    args = message.text.split(maxsplit=2)
    if len(args) < 2:
        await message.reply("`/send_out` [start|text] [text]")
        return

    subcommand = args[1].lower()

    if subcommand == "start":
        if load_state_send_out():
            await message.reply("🤔 **Уже выполняется рассылка**")
            return
        set_state_send_out(True)
        await logger.info(f"✅ Рассылка сообщений начата. Будет отправлено {len(load_news_ids())} юзерам.")
        newsletter = load_newsletter()
        user_ids = load_news_ids()

        success_count = 0
        failure_count = 0
        for user_id in user_ids:
            try:
                await app.send_message(user_id, newsletter)
                success_count += 1
            except Exception as e:
                failure_count += 1
                logger.error(text=f"{user_id}: `{e}`")
            await asyncio.sleep(0.3)

        set_state_send_out(False)
        await logger.info(text=f"✅ Рассылка завершена. {success_count}:{failure_count}")


    elif subcommand == "text":
        if len(args) < 3:
            await message.reply("`/send_out` text [текст]")
            return
        text = args[2]
        save = save_newsletter(text)
        if save[0]:
            await message.reply("✅ Текст рассылки успешно загружен.")
        else:
            await message.reply(f"❌ Текст рассылки не был загружен. Причина: {save[1]}")

    else:
        await message.reply("`/send_out` [start|text] [текст рассылки]")

async def process_news_command(client: Client, message: Message):
    news = load_news_ids()
    user_id = message.from_user.id
    if user_id not in news:
        news.append(user_id)
        await message.reply("✅ Вы включили рассылку. Вам будут поступать:\n📢 Новости об изменениях в боте, о нововведениях\n💡 Различные советы, рекомендации к использованию бота\n")
        await logger.info(text=f"✔️ [{message.from_user.first_name}](tg://user?id={message.from_user.id}) подписался на рассылку", formatter=False)
    else:
        news.remove(user_id)
        await message.reply("✅ Вы выключили рассылку.")
        await logger.info(text=f"❌ [{message.from_user.first_name}](tg://user?id={message.from_user.id}) отписался от рассылки", formatter=False)
    save_news_ids(news)

async def process_restart_command(client: Client, message: Message):
    if message.from_user.id not in ALLOWED:
        return
    if message.chat.type != ChatType.PRIVATE:
        return
    await logger.info("✅ **Запланирован рестарт бота на 10 секунд...**")
    rt = load_rt()
    rt["is"] = True
    rt["rt"] = False
    save_rt(rt)
    await asyncio.sleep(10)
    await logger.info("⏱️ **Начался полный перезапуск бота...**")
    rt["is"] = False
    rt["rt"] = time.time()
    save_rt(rt)
    os.execl(sys.executable, sys.executable, *sys.argv)

async def process_terminal_command(client, message):
    if message.from_user.id not in ALLOWED:
        return
    if len(message.text.split())<2: return
    command = message.text.split(None, 1)[1]

    try:
        process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, executable="/bin/bash")
        output, error = process.communicate()
        output_text = output.decode().strip()
        error_text = error.decode().strip()
        if error_text:
            reply_text = f"⌨️ **Команда**: ```shell\n{command}```\n\n❌ **Ошибка**: ```shell\n{error_text}```"
        else:
            reply_text = f"⌨️ **Команда**: ```shell\n{command}```\n\n✅ **Вывод**: ```shell\n{output_text}```"

    except Exception as e:
        reply_text = f"Error executing command: {str(e)}"

    await message.reply_text(reply_text, parse_mode=ParseMode.MARKDOWN)

async def process_help_command(client: Client, message: Message):
    lang = load_user_settings(message.from_user.id).get("lang", DEFAULT_LANG)
    await message.reply(strings["HELP_COMMAND_TEXT"][lang].format(BOT_USERNAME))

async def process_fast_setting_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    args = message.text.split(maxsplit=2)[1:]
    if not args:
        await message.reply(strings["FAST_SETTING_TEXT"][lang])
        return
    key = settings.get("key", None)
    model = settings.get("model", DEFAULT_MODEL)
    role = settings.get("role", "default")
    mode = settings.get("mode", "default")

    keyword = args[0]

    if keyword == "model" and key:
        if len(args) < 2:
            form = "\n- ".join([f"`{item}`" for item in AVAILABLE_MODELS])
            await message.reply(strings["FAST_SETTINGS_CURRENT_MODEL"][lang].format(model, form))
            return
        set_model = args[1]
        if mode == "search" and set_model in BANNED_GOOGLE_SEARCH_MODELS:
            await message.reply(strings["FAST_SETTINGS_SELECTED_MODEL_IN_BANNED_GOOGLE_SEARCH_MODELS_ENABLE_DEFAULT"][lang])
            return
        if set_model not in AVAILABLE_MODELS:
            await message.reply(strings["FAST_SETTINGS_UNKNOWN_SELECTED_MODEL"][lang])
        else:
            await message.reply(strings["MODEL_CHANGED"][lang].format(set_model))
        settings["model"] = set_model

    elif keyword == "mode" and key:
        if len(args) < 2:
            form = "\n- ".join([f"`{item}`" for item in AVAILABLE_MODES])
            await message.reply(strings["FAST_SETTINGS_CURRENT_MODE"][lang].format(mode, form))
            return
        set_mode = args[1]
        if set_mode not in AVAILABLE_MODES:
            await message.reply(strings["RESPONSE_RESET_UNKNOWN"][lang])
            return
        if set_mode == "search" and model in BANNED_GOOGLE_SEARCH_MODELS:
            await message.reply(strings["FAST_SETTINGS_SELECTED_MODEL_IN_BANNED_GOOGLE_SEARCH_MODELS_SWITCH_MODEL"][lang])
            return
        if set_mode == "image":
            await message.reply("temporary disabled image generation support/временно отключена генерация изображений")
            return
        settings["mode"] = set_mode
        await message.reply(strings["SUCCESSFULLY_MODE_SET"][lang].format(set_mode))

    elif keyword == "role" and key:
        if len(args) < 2:
            form = "\n- ".join([f"`{item}`" for item in AVAILABLE_ROLES])
            await message.reply(strings["FAST_SETTINGS_CURRENT_ROLE"][lang].format(role, form))
            return
        set_role = args[1]
        if set_role not in AVAILABLE_ROLES:
            await message.reply(strings["FAST_SETTINGS_UNKNOWN_SELECTED_ROLE"][lang])
            return
        settings["mode"] = set_role
        await message.reply(strings["SUCCESSFULLY_ROLE_SET"][lang])

    elif keyword == "rc":
        file_path = get_context_file_path(user_id)
        if os.path.exists(file_path):
            await app.send_document(chat_id=user_id, document=file_path, file_name=os.path.basename(file_path))
            os.remove(file_path)
            await message.reply(strings["RESPONSE_CONTEXT_RESET"][lang])
        else:
            await message.reply(strings["RESPONSE_CONTEXT_NOT_FOUND"][lang])
            return

    elif keyword == "rk":
        if settings["key"]:
            settings["key"] = None
            settings["model"] = DEFAULT_MODEL
            settings["role"] = "default"
            settings["mode"] = "default"
            await message.reply(strings["RESPONSE_KEY_RESET"][lang])
        else:
            await message.reply(strings["RESPONSE_KEY_NOT_FOUND"][lang])
            return

    elif keyword == "rm":
        settings["mode"] = "default"
        await message.reply(strings["RESPONSE_MODE_RESET"][lang])

    else:
        await message.reply(strings["UNKNOWN_COMMAND_OR_NO_ACCESS"][lang])
        return
    save_user_settings(user_id, settings)

async def process_start_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    if len(message.command) > 1:
        if message.command[1] == "menu":
            await message.reply(strings["SELECT_ACTION"][lang], reply_markup=get_main_menu_keyboard(lang))
        elif message.command[1] == "api_key":
            await message.reply(strings["USE_API_KEY"][lang])
        elif message.command[1] == "ADVISE_GO_TO_THE_TGCHANNEL":
            keyboard_sub = InlineKeyboardMarkup(
                    [
                        [
                            InlineKeyboardButton("click", url=f"https://t.me/{TGCHANNEL}")
                        ]
                    ]
                )
            await message.reply(strings["INLINE_ADVICES"]["ADVISE_GO_TO_THE_TGCHANNEL"][lang]+":", reply_markup=keyboard_sub)
        elif message.command[1] == "ADVISE_PUT_QUESTION_MARK":
            await message.reply(strings["INLINE_ADVICES"]["ADVISE_PUT_QUESTION_MARK"][lang])
        elif message.command[1] == "ADVISE_THX_FOR_USE":
            await message.reply(strings["INLINE_ADVICES"]["ADVISE_THX_FOR_USE"][lang])
        elif message.command[1] == "ADVISE_HAVE_SUGGESTIONS":
            await message.reply(strings["INLINE_ADVICES"]["ADVISE_HAVE_SUGGESTIONS"][lang])
        elif message.command[1] == "ADVISE_API_KEY_UNLIMITLESS_AI":
            await message.reply(strings["INLINE_ADVICES"]["ADVISE_API_KEY_UNLIMITLESS_AI"][lang])
    else:
        keyboard = []
        for lang_code, lang_name in AVAILABLE_LANGUAGES.items():
            if lang_code != lang:
                keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"select_set_language_{lang_code}")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        await message.reply(strings["START_COMMAND_TEXT"][lang], reply_markup=reply_markup)

async def process_lang_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    await message.reply(
        strings["CURRENT_LANG_SELECT_LANG"][lang].format(lang),
        reply_markup=get_language_menu_keyboard(lang)
    )

async def process_set_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    file_path = get_context_file_path(user_id)

    if not message.reply_to_message or not message.reply_to_message.document:
        await message.reply(strings["RESPONSE_FILE_NOT_REPLY"][lang])
        return

    replied_message_id = message.reply_to_message.id

    if os.path.exists(file_path):
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        strings["YES"][lang], callback_data=f"set_confirm_yes:{replied_message_id}"
                    ),
                    InlineKeyboardButton(strings["NO"][lang], callback_data="set_confirm_no"),
                ]
            ]
        )
        await message.reply(strings["RESPONSE_FILE_REPLACE"][lang], reply_markup=keyboard)
    else:
        try:
            file_info = message.reply_to_message.document

            if file_info.file_name.split(".")[-1] != "json":
                await message.reply(strings["RESPONSE_FILE_NOT_REPLY"][lang])
                return

            if not settings["key"]:
                if file_info.file_size > CONTEXT_LIMIT_UPLOAD:
                    await message.reply(strings["RESPONSE_FILE_SIZE_EXCEEDED"][lang])
                    return
            file_path_to_download = await client.download_media(file_info)
            with open(file_path_to_download, "r", encoding="utf-8") as file:
                try:
                    loaded_file = json.load(file)
                    if is_valid_context_structure(loaded_file):
                        save_user_context(user_id, loaded_file)
                        os.remove(file_path_to_download)
                        await message.reply(strings["RESPONSE_FILE_UPLOADED"][lang])
                    else:
                        await message.reply(strings["RESPONSE_FILE_FORMAT_ERROR"][lang])
                        os.remove(file_path_to_download)
                except json.JSONDecodeError as e:
                    await logger.error(message=message, text=traceback.format_exc(), lang=lang)
                    await message.reply(strings["RESPONSE_FILE_FORMAT_ERROR"][lang])
                    os.remove(file_path_to_download)
        except Exception as e:
            await logger.error(message=message, text=traceback.format_exc(), lang=lang)
            await message.reply(errors["ERROR_RESPONSE"][lang])

async def process_file_command(client: Client, message: Message):
    if message.from_user.id not in ALLOWED:
        return

    if message.chat.type != ChatType.PRIVATE:
        return

    args = message.text.split()[1:]
    if not args:
        await message.reply("Укажи подкоманду: `/file load` или `/file upload`")
        return

    subcommand = args[0].lower()

    if subcommand == "load":
        await load_files(client, message, args[1:])
    elif subcommand == "upload":
        await upload_file(client, message, args[1:])
    else:
        await message.reply("Неверная подкоманда. Используй `/file load` или `/file upload`.")

async def process_load_command(client: Client, message: Message):
    file_path = os.path.join(CONTEXT_DIR, f"{message.from_user.id}.json")
    lang = load_user_settings(message.from_user.id).get("lang", DEFAULT_LANG)
    if os.path.exists(file_path):
        file_name = os.path.basename(file_path)
        await message.reply_document(open(file_path, "rb"), file_name=file_name)
    else:
        await message.reply(strings["RESPONSE_CONTEXT_NOT_FOUND_LOAD"][lang])
    return

async def process_key_command(client: Client, message: Message):
    user_id = message.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    if len(message.command) == 1 or len(message.command)>2:
        if settings["key"]:
            masked_key = settings["key"][:4] + "..." + settings["key"][-4:]
            await message.reply(strings["CURRENT_API_KEY"][lang].format(masked_key).format(masked_key))
        else:
            print(strings["RESPONSE_API_KEY_NOT_SET_LINK"][lang])
            await message.reply(strings["RESPONSE_API_KEY_NOT_SET_LINK"][lang])
    elif len(message.command) == 2:
        new_key = message.command[1]
        if is_valid_api_key(new_key):
            settings["key"] = new_key
            save_user_settings(user_id, settings)
            masked_key = new_key[:4] + "..." + new_key[-4:]
            await message.reply(strings["SUCCESSFULLY_KEY_SET"][lang].format(masked_key))
        else:
            await message.reply(strings["WRONG_KEY_GIVEN"][lang])

async def process_menu_command(client: Client, message: Message):
    lang = load_user_settings(message.from_user.id).get("lang", DEFAULT_LANG)
    await message.reply(strings["SELECT_ACTION"][lang], reply_markup=get_main_menu_keyboard(lang))

