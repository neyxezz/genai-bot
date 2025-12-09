from pyrogram import Client
from pyrogram.types import Message
from pyrogram.enums import ChatType, ChatAction, ParseMode

import asyncio, traceback, time

from translation import *
from keyboards import *
from utils import *
from config import *

from app import app, logger

async def context_entry_callback(client, callback_query):
    user_id = callback_query.from_user.id
    context = load_user_context(user_id)
    data = callback_query.data.split("_")
    page = int(data[2])
    index = int(data[3])

    if not(0 <= index < len(context)):
        index = len(context)-1

    text = format_context_entry(context[index])

    reply_markup = get_context_keyboard(context, index, page, len(context), user_id=user_id)

    await callback_query.edit_message_text(text, reply_markup=reply_markup)

async def delete_all_callback(client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    file_path = get_context_file_path(user_id)
    if os.path.exists(file_path):
        await app.send_document(chat_id=user_id, document=file_path, file_name=os.path.basename(file_path))
        os.remove(file_path)
        await callback_query.message.edit_text(strings["RESPONSE_CONTEXT_RESET"][lang])
    else:
        await callback_query.message.edit_text(strings["RESPONSE_CONTEXT_NOT_FOUND"][lang])

async def delete_current_callback(client, callback_query):
    user_id = callback_query.from_user.id
    context = load_user_context(user_id)
    data = callback_query.data.split("_")
    page = int(data[2])
    index = int(data[3])

    if 0 <= index < len(context):
        del context[index]
        save_user_context(user_id, context)

        await callback_query.answer("Пара контекста удалена.")
        if context:
            total_pages = (len(context) + CONTEXT_PAGE_SIZE - 1) // CONTEXT_PAGE_SIZE
            start_index = page * CONTEXT_PAGE_SIZE
            end_index = min((page + 1) * CONTEXT_PAGE_SIZE, len(context))
            if end_index <= start_index and page > 0:
                next_page = page - 1
                next_index = min(CONTEXT_PAGE_SIZE * (next_page + 1) -1, len(context)-1)
            else:
                next_page = page
                next_index = min(index, len(context) - 1)

            text = format_context_entry(context[next_index])
            reply_markup = get_context_keyboard(context, next_index, next_page, len(context), user_id=user_id)
            await callback_query.message.edit_text(text, reply_markup=reply_markup)

        else:
            file_path = get_context_file_path(user_id)
            if os.path.exists(file_path):
                os.remove(file_path)
            else:
                pass
            await callback_query.message.edit_text("context empty")
    else:
        await callback_query.answer("invalid index, re-enter command", show_alert=True)

async def gemini_response_callback(client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    last_output = settings.get("last_output", 0)
    context = load_user_context(user_id)
    data = callback_query.data.split("_")
    page = int(data[2])
    index = int(data[3])

    if 0 <= index < len(context):
        ai_response = context[index]["ai_response"]

        tl = time.time() - last_output
        if tl < 300:
            await callback_query.answer(f"you have cooldown, left {300-tl:.1f}s", show_alert=True)
            return
        settings["last_output"] = time.time()
        save_user_settings(user_id, settings)
        await send_formatted_response(callback_query.message.chat.id, None, ai_response, lang)

    else:
        await callback_query.answer("invalid index, re-enter command", show_alert=True)

async def page_switch_callback(client, callback_query):
    user_id = callback_query.from_user.id
    context = load_user_context(user_id)
    data = callback_query.data.split("_")
    page = int(data[2])
    if context:
        current_index = min(CONTEXT_PAGE_SIZE * (page + 1) - 1, len(context) - 1)
    else:
        current_index = 0

    text = format_context_entry(context[current_index])
    reply_markup = get_context_keyboard(context, current_index, page, len(context), user_id=user_id)
    await callback_query.message.edit_text(text, reply_markup=reply_markup)

async def context_info_callback(client, callback_query):
    data = callback_query.data.split("_")
    user_id = data[2]
    context = load_user_context(user_id)
    info = ""
    info += f"total pairs - {len(context)}\n"
    user_symbols = 0
    ai_symbols = 0
    for x in context:
        user_symbols += len(x["user_message"])
        ai_symbols += len(x["ai_response"])
    info += f"user/ai symbols: {user_symbols}/{ai_symbols}\n"
    await callback_query.answer(info, show_alert=True)

async def language_selection_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    selected_language = callback_query.matches[0].group(1)

    settings = load_user_settings(user_id)
    settings["lang"] = selected_language
    save_user_settings(user_id, settings)

    settings = load_user_settings(user_id)
    lang = settings["lang"]

    keyboard = []
    for lang_code, lang_name in AVAILABLE_LANGUAGES.items():
        if lang_code != lang:
            keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"select_set_language_{lang_code}")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    await callback_query.message.edit_text(strings["START_COMMAND_TEXT"][lang], reply_markup=reply_markup)


async def select_language(client: Client, user_id: int, selected_language: str, message: Message):
    settings = load_user_settings(user_id)
    settings["lang"] = selected_language
    save_user_settings(user_id, settings)

    await message.reply(
        strings["CURRENT_LANG_SELECT_LANG"][lang].format(settings["lang"]),
        reply_markup=get_language_menu_keyboard(settings["lang"])
    )

async def select_language_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    selected_language = callback_query.matches[0].group(1)

    settings = load_user_settings(user_id)
    settings["lang"] = selected_language
    save_user_settings(user_id, settings)

    await callback_query.message.edit_text(
        strings["CURRENT_LANG_SELECT_LANG"][settings["lang"]].format(settings["lang"]),
        reply_markup=get_language_menu_keyboard(settings['lang'])
    )
    await callback_query.answer(f"{strings['LANGUAGE_CHANGED'][selected_language]} {AVAILABLE_LANGUAGES[selected_language]}", show_alert=True)

async def set_confirm_yes_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    file_path = get_context_file_path(user_id)
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    replied_message_id = int(callback_query.matches[0]["message_id"])

    try:
        replied_message = await client.get_messages(callback_query.message.chat.id, replied_message_id)

        if replied_message and replied_message.document:
            file_info = replied_message.document

            if not settings["key"]:
                if file_info.file_size > CONTEXT_LIMIT_UPLOAD:
                    await callback_query.message.edit_text(strings["RESPONSE_FILE_SIZE_EXCEEDED"][lang])
                    return
            if file_info.file_name.split(".")[-1] != "json":
                await callback_query.message.edit_text(strings["RESPONSE_FILE_NOT_REPLY"][lang])
                return

            file_path_to_download = await client.download_media(file_info)
            with open(file_path_to_download, "r", encoding="utf-8") as file:
                try:
                    loaded_file = json.load(file)
                    if is_valid_context_structure(loaded_file):
                        save_user_context(user_id, loaded_file)
                        os.remove(file_path_to_download)
                        await callback_query.message.edit_text(strings["CONTEXT_UPDATED"][lang])
                    else:
                        await callback_query.message.edit_text(strings["RESPONSE_FILE_FORMAT_ERROR"][lang])
                        os.remove(file_path_to_download)
                except json.JSONDecodeError as e:
                    await logger.error(message=message, text=traceback.format_exc(), lang=lang)
                    await callback_query.message.edit_text(strings["RESPONSE_FILE_FORMAT_ERROR"][lang])
                    os.remove(file_path_to_download)
        else:
            await callback_query.message.edit_text(strings["RESPONSE_FILE_NOT_FOUND"][lang])
    except Exception as e:
        await logger.error(message=message, text=traceback.format_exc(), lang=lang)
        await callback_query.message.edit_text(errors["ERROR_RESPONSE"][lang])

async def set_confirm_no_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["ACTION_CANCELED"][lang])

async def replace_callback(client, callback_query):
    data = callback_query.data
    if data == "replace_no":
        await callback_query.message.edit_text("⚠️ Загрузка отменена")
    elif data.startswith("replace_yes"):
        parts = data.split("|")
        file_path = parts[1]
        target_path = os.path.dirname(file_path)
        file_id = int(parts[2])
        try:
            original_message = await client.get_messages(callback_query.message.chat.id, file_id)
            if original_message and original_message.document:
                await client.download_media(message=original_message, file_name=file_path)
                await callback_query.message.edit_text(f"✅ Файл загружен как `{file_path}`")
            else:
                await callback_query.message.edit_text("🤔 Указанное сообщение не содежит документа или было удалено")
        except BadRequest as e:
            await callback_query.message.edit_text(f"❌ Ошибка замены файла: {e}")
        except Exception as e:
            await logger.error(text=traceback.format_exc())
            await callback_query.message.edit_text(f"❌ Ошибка замены файла: {e}")

async def back_to_main_menu_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["SELECT_ACTION"][lang], reply_markup=get_main_menu_keyboard(lang))

async def back_to_reset_menu_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["WHAT_RESET_BUTTON"][lang], reply_markup=get_reset_menu_keyboard(lang))
async def back_to_info_menu_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["HELP_BUTTON"][lang]+":", reply_markup=get_info_menu_keyboard(lang))

async def back_to_mode_menu_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["CURRENT_MODE_SELECT_MODE"][lang].format(strings["DEFAULT_MODE_BUTTON"][lang] if mode == "default" else strings["IMAGE_MODE_BUTTON"][lang] if mode == "image" else strings["SEARCH_MODE_BUTTON"][lang]), reply_markup=get_mode_menu_keyboard(mode, lang))

async def show_reset_menu_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["WHAT_RESET_BUTTON"][lang], reply_markup=get_reset_menu_keyboard(lang))

async def show_model_menu_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return
    await callback_query.message.edit_text(
        strings["CURRENT_MODEL_SELECT_MODEL"][lang].format(settings['model']),
        reply_markup=get_model_menu_keyboard(settings['model'], lang)
    )

async def show_role_menu_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    role = settings.get("role", "default")
    displayed_role = roles[role]["DISPLAYED_ROLE"][lang]

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return
    await callback_query.message.edit_text(
        strings["CURRENT_ROLE_SELECT_ROLE"][lang].format(displayed_role),
        reply_markup=get_role_menu_keyboard(role, lang)
    )

async def show_mode_menu_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["CURRENT_MODE_SELECT_MODE"][lang].format(strings["DEFAULT_MODE_BUTTON"][lang] if mode == "default" else strings["IMAGE_MODE_BUTTON"][lang] if mode == "image" else strings["SEARCH_MODE_BUTTON"][lang]), reply_markup=get_mode_menu_keyboard(mode, lang))

async def show_default_mode_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    mode = settings.get("mode", "default")

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    await callback_query.message.edit_text(
        strings["DEFAULT_SELECT"][lang]["main"],
        reply_markup=get_default_mode_keyboard(mode, lang)
    )

async def show_search_mode_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    mode = settings.get("mode", "default")

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    if settings["model"] in BANNED_GOOGLE_SEARCH_MODELS:
        await callback_query.answer(strings["RESPONSE_MODEL_IN_BANNED_MODELS"][lang], show_alert=True)
        return

    await callback_query.message.edit_text(
        strings["GOOGLE_SEARCH_SELECT"][lang]["main"].format(strings["GOOGLE_SEARCH_SELECT"][lang]["enabled"] if mode == "search" else strings["GOOGLE_SEARCH_SELECT"][lang]["disabled"]),
        reply_markup=get_search_mode_keyboard(mode, lang)
    )

async def show_image_mode_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    mode = settings.get("mode", "default")

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    await callback_query.answer("❌ Убрана поддержка генерации изображений от Google.", show_alert=True)
    return

    await callback_query.message.edit_text(
        strings["IMAGE_SELECT"][lang]["main"].format(strings["IMAGE_SELECT"][lang]["enabled" if mode == "image" else "disabled"]),
        reply_markup=get_image_mode_keyboard(mode, lang)
    )

async def show_info_menu_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["HELP_BUTTON"][lang], reply_markup=get_info_menu_keyboard(lang))

async def reset_context_confirm_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["RESPONSE_CONTEXT_RESET_QUESTION"][lang], reply_markup=get_reset_context_confirmation_keyboard(lang))

async def reset_confirm_yes_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    file_path_context = get_context_file_path(user_id)

    if os.path.exists(file_path_context):
        await app.send_document(chat_id=user_id, document=file_path_context, file_name=os.path.basename(file_path_context))
        os.remove(file_path_context)
        await callback_query.message.edit_text(strings["RESPONSE_CONTEXT_RESET"][lang], reply_markup=get_reset_result_keyboard(lang))
    else:
        await callback_query.message.edit_text(strings["RESPONSE_CONTEXT_NOT_FOUND"][lang], reply_markup=get_reset_result_keyboard(lang))

async def reset_context_confirm_no_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["ACTION_CANCELED"][lang], reply_markup=get_reset_result_keyboard(lang))

async def reset_key_confirm_yes_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings_data = load_user_settings(user_id)
    lang = settings_data.get("lang", DEFAULT_LANG)
    settings_data["key"] = None
    settings_data["model"] = DEFAULT_MODEL
    settings_data["role"] = "default"
    settings_data["search"] = False
    settings_data["mode"] = "default"
    
    save_user_settings(user_id, settings_data)
    await callback_query.message.edit_text(strings["RESPONSE_KEY_RESET"][lang], reply_markup=get_reset_result_keyboard(lang))

async def reset_model_confirm_yes_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings_data = load_user_settings(user_id)
    lang = settings_data.get("lang", DEFAULT_LANG)
    settings_data["model"] = "gemini-2.0-flash-exp"
    save_user_settings(user_id, settings_data)
    await callback_query.message.edit_text(strings["RESPONSE_MODEL_RESET"][lang], reply_markup=get_reset_result_keyboard(lang))

async def default_enable_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    settings["mode"] = "default"
    save_user_settings(user_id, settings)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["DEFAULT_MODE_BUTTON"][lang], reply_markup=get_default_mode_keyboard(mode, lang))

async def default_disable_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    settings["mode"] = "default"
    save_user_settings(user_id, settings)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["DEFAULT_MODE_BUTTON"][lang], reply_markup=get_default_mode_keyboard(mode, lang))

async def search_enable_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    settings["mode"] = "search"
    save_user_settings(user_id, settings)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["GOOGLE_SEARCH_SELECT"][lang]["main"].format(strings["GOOGLE_SEARCH_SELECT"][lang]["enabled"]), reply_markup=get_search_mode_keyboard(mode, lang))

async def search_disable_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    settings["mode"] = "default"
    save_user_settings(user_id, settings)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["GOOGLE_SEARCH_SELECT"][lang]["main"].format(strings["GOOGLE_SEARCH_SELECT"][lang]["disabled"]), reply_markup=get_search_mode_keyboard(mode, lang))

async def image_enable_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    settings["mode"] = "image"
    save_user_settings(user_id, settings)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["IMAGE_SELECT"][lang]["main"].format(strings["IMAGE_SELECT"][lang]["enabled"]), reply_markup=get_image_mode_keyboard(mode, lang))

async def image_disable_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)

    if settings["key"] is None:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return

    settings["mode"] = "default"
    save_user_settings(user_id, settings)
    mode = settings.get("mode", "default")
    await callback_query.message.edit_text(strings["IMAGE_SELECT"][lang]["main"].format(strings["IMAGE_SELECT"][lang]["disabled"]), reply_markup=get_image_mode_keyboard(mode, lang))

async def select_model_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    if not settings["key"]:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return
    mode = settings.get("mode", "default")
    selected_model = callback_query.matches[0].group(1)
    if selected_model in BANNED_GOOGLE_SEARCH_MODELS and mode == "search":
        await callback_query.answer(strings["RESPONSE_MODEL_IN_BANNED_MODELS"][lang], show_alert=True)
        return
    settings["model"] = selected_model
    save_user_settings(user_id, settings)

    await callback_query.message.edit_text(
        strings["CURRENT_MODEL_SELECT_MODEL"][lang].format(settings['model']),
        reply_markup=get_model_menu_keyboard(settings['model'], lang)
    )
    if selected_model in RESOURCE_INTENSIVE_MODELS:
        await callback_query.answer(strings["MODEL_CHANGED_WARNING_INTENSIVE_RESOURCE"][lang].format(selected_model), show_alert=True)
    else:
        await callback_query.answer(strings["MODEL_CHANGED"][lang].format(selected_model), show_alert=True)

async def select_role_callback(client: Client, callback_query):
    user_id = callback_query.from_user.id
    settings = load_user_settings(user_id)
    lang = settings.get("lang", DEFAULT_LANG)
    if not settings["key"]:
        await callback_query.answer(strings["RESPONSE_API_KEY_NOT_SET"][lang], show_alert=True)
        return
    lang = settings.get("lang", DEFAULT_LANG)
    selected_role = callback_query.matches[0].group(1)
    settings["role"] = selected_role
    save_user_settings(user_id, settings)

    displayed_role = roles[selected_role]["DISPLAYED_ROLE"][lang]
    await callback_query.message.edit_text(
        strings["CURRENT_ROLE_SELECT_ROLE"][lang].format(displayed_role),
        reply_markup=get_role_menu_keyboard(settings['role'], lang)
    )
    text = roles[selected_role]["ROLE_INFO"][lang]
    await callback_query.answer(f"✅ {text}", show_alert=True)

async def show_privacy_policy_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["RESPONSE_PRIVACY_POLICY"][lang], reply_markup=get_privacy_policy_keyboard(lang))

async def show_help_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["HELP_COMMAND_TEXT"][lang], reply_markup=get_help_keyboard(lang))

async def back_to_main_menu_from_search_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["SELECT_ACTION"][lang], reply_markup=get_main_menu_keyboard(lang))

async def back_to_main_menu_from_reset_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["SELECT_ACTION"][lang], reply_markup=get_main_menu_keyboard(lang))

async def back_to_main_menu_from_model_callback(client: Client, callback_query):
    lang = load_user_settings(callback_query.from_user.id).get("lang", DEFAULT_LANG)
    await callback_query.message.edit_text(strings["SELECT_ACTION"][lang], reply_markup=get_main_menu_keyboard(lang))
