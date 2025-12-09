#pylint:disable=C0301
from pyrogram import Client, filters
from pyrogram.types import *
from pyrogram.handlers import MessageHandler, CallbackQueryHandler, InlineQueryHandler
from pyrogram.enums import ChatType, ChatAction, ParseMode
import subprocess, asyncio, traceback, datetime, os, time, json, logging

from config import *
from utils import *
from command_handlers import *
from callback_handlers import *
from message_handlers import *

from app import app, logger

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

#handlers
app.add_handler(MessageHandler(process_context_command, filters.command("context")))
app.add_handler(CallbackQueryHandler(context_entry_callback, filters=filters.regex("^context_entry_")))
app.add_handler(CallbackQueryHandler(delete_all_callback, filters=filters.regex("^delete_all$")))
app.add_handler(CallbackQueryHandler(delete_current_callback, filters=filters.regex("^delete_current_")))
app.add_handler(CallbackQueryHandler(gemini_response_callback, filters=filters.regex("^gemini_response_")))
app.add_handler(CallbackQueryHandler(page_switch_callback, filters=filters.regex("^page_switch_")))
app.add_handler(CallbackQueryHandler(context_info_callback, filters=filters.regex("^context_info")))
app.add_handler(MessageHandler(process_privacy_policy_command, filters.command("privacy")))
app.add_handler(MessageHandler(process_faq_command, filters.command("faq")))
app.add_handler(MessageHandler(process_send_out_command, filters.command("send_out")))
app.add_handler(MessageHandler(process_news_command, filters.command("news")))
app.add_handler(MessageHandler(process_restart_command, filters.command("restart")))
app.add_handler(MessageHandler(process_terminal_command, filters.command("terminal")))
app.add_handler(MessageHandler(process_help_command, filters.command("help")))
app.add_handler(MessageHandler(process_fast_setting_command, filters.command("s")))
app.add_handler(MessageHandler(process_start_command, filters.command("start")))
app.add_handler(CallbackQueryHandler(language_selection_callback, filters=filters.regex(r"^select_set_language_(.+)")))
app.add_handler(CallbackQueryHandler(select_language_callback, filters=filters.regex(r"^set_lang_(.+)")))
app.add_handler(MessageHandler(process_lang_command, filters.command("lang")))
app.add_handler(CallbackQueryHandler(set_confirm_yes_callback, filters=filters.regex(r"^set_confirm_yes:(?P<message_id>\d+)$")))
app.add_handler(CallbackQueryHandler(set_confirm_no_callback, filters=filters.regex(r"^set_confirm_no$")))
app.add_handler(MessageHandler(process_set_command, filters.command("set")))
app.add_handler(MessageHandler(process_file_command, filters.command("file")))
app.add_handler(CallbackQueryHandler(replace_callback, filters=filters.regex(r"^replace_")))
app.add_handler(MessageHandler(process_load_command, filters.command("load")))
app.add_handler(MessageHandler(process_key_command, filters.command("api_key")))
app.add_handler(MessageHandler(process_menu_command, filters.command("menu")))
app.add_handler(CallbackQueryHandler(back_to_main_menu_callback, filters=filters.regex(r"^back_to_main_menu$")))
app.add_handler(CallbackQueryHandler(back_to_reset_menu_callback, filters=filters.regex(r"^back_to_reset_menu$")))
app.add_handler(CallbackQueryHandler(back_to_info_menu_callback, filters=filters.regex(r"^back_to_info_menu$")))
app.add_handler(CallbackQueryHandler(back_to_mode_menu_callback, filters=filters.regex(r"^back_to_mode_menu")))
app.add_handler(CallbackQueryHandler(show_reset_menu_callback, filters=filters.regex(r"^show_reset_menu$")))
app.add_handler(CallbackQueryHandler(show_model_menu_callback, filters=filters.regex(r"^show_model_menu$")))
app.add_handler(CallbackQueryHandler(show_role_menu_callback, filters=filters.regex(r"^show_role_menu$")))
app.add_handler(CallbackQueryHandler(show_mode_menu_callback, filters=filters.regex(r"^show_mode_menu$")))
app.add_handler(CallbackQueryHandler(show_default_mode_callback, filters=filters.regex(r"^show_default_mode$")))
app.add_handler(CallbackQueryHandler(show_search_mode_callback, filters=filters.regex(r"^show_search_mode$")))
app.add_handler(CallbackQueryHandler(show_image_mode_callback, filters=filters.regex(r"^show_image_mode$")))
app.add_handler(CallbackQueryHandler(show_info_menu_callback, filters=filters.regex(r"^show_info_menu$")))
app.add_handler(CallbackQueryHandler(reset_context_confirm_callback, filters=filters.regex(r"^reset_context_confirm$")))
app.add_handler(CallbackQueryHandler(reset_confirm_yes_callback, filters=filters.regex(r"^reset_context_confirm_yes$")))
app.add_handler(CallbackQueryHandler(reset_context_confirm_no_callback, filters=filters.regex(r"^reset_context_confirm_no$")))
app.add_handler(CallbackQueryHandler(reset_key_confirm_yes_callback, filters=filters.regex(r"^reset_key_confirm_yes$")))
app.add_handler(CallbackQueryHandler(reset_model_confirm_yes_callback, filters=filters.regex(r"^reset_model_confirm_yes$")))
app.add_handler(CallbackQueryHandler(default_enable_callback, filters=filters.regex(r"^default_enable$")))
app.add_handler(CallbackQueryHandler(default_disable_callback, filters=filters.regex(r"^default_disable$")))
app.add_handler(CallbackQueryHandler(search_enable_callback, filters=filters.regex(r"^search_enable$")))
app.add_handler(CallbackQueryHandler(search_disable_callback, filters=filters.regex(r"^search_disable$")))
app.add_handler(CallbackQueryHandler(image_enable_callback, filters=filters.regex(r"^image_enable$")))
app.add_handler(CallbackQueryHandler(image_disable_callback, filters=filters.regex(r"^image_disable$")))
app.add_handler(CallbackQueryHandler(select_model_callback, filters=filters.regex(r"^select_model_(.+)")))
app.add_handler(CallbackQueryHandler(select_role_callback, filters=filters.regex(r"^select_role_(.+)")))
app.add_handler(CallbackQueryHandler(show_privacy_policy_callback, filters=filters.regex(r"^show_privacy_policy$")))
app.add_handler(CallbackQueryHandler(show_help_callback, filters=filters.regex(r"^show_help$")))
app.add_handler(CallbackQueryHandler(back_to_main_menu_from_search_callback, filters=filters.regex(r"^back_to_main_menu_from_search$")))
app.add_handler(CallbackQueryHandler(back_to_main_menu_from_reset_callback, filters=filters.regex(r"^back_to_main_menu_from_reset$")))
app.add_handler(CallbackQueryHandler(back_to_main_menu_from_model_callback, filters=filters.regex(r"^back_to_main_menu_from_model$")))

#inline query handler
app.add_handler(InlineQueryHandler(inline_query_handler))

#handle messages
chat_locks = {}
@app.on_message(filters.text | filters.photo | filters.document | filters.audio | filters.voice)
async def process_message(client: Client, message: Message):
    if message.voice:
        await process_voice_query(client, message)
    elif message.chat.type != ChatType.PRIVATE:
        if message.text and ((message.text.startswith("?") and len(message.text) > 2) or (message.reply_to_message and message.reply_to_message.from_user and message.reply_to_message.from_user.username == f"{BOT_USERNAME}")):
            if message.reply_to_message and message.reply_to_message.photo:
                await process_image_query(client, message, chat_locks)
            elif message.reply_to_message and message.reply_to_message.audio:
                await process_audio_query(client, message, chat_locks)
            elif message.reply_to_message and message.reply_to_message.video:
                await process_video_query(client, message, chat_locks)
            else:
                await process_text_query(client, message, chat_locks)
    elif message.chat.type == ChatType.PRIVATE:
        if message.text:
            if message.text.startswith("/"):
                await process_invalid_command(client, message)
            else:
                if message.reply_to_message and message.reply_to_message.photo:
                    await process_image_query(client, message, chat_locks)
                elif message.reply_to_message and message.reply_to_message.audio:
                    await process_audio_query(client, message, chat_locks)
                elif message.reply_to_message and message.reply_to_message.video:
                    await process_video_query(client, message, chat_locks)
                else:
                    await process_text_query(client, message, chat_locks)
        elif message.photo:
             await process_image_query(client, message, chat_locks)
        elif message.document:
            await process_document_query(client, message, chat_locks)
        elif message.audio:
            await process_audio_query(client, message, chat_locks)
        elif message.video:
            await process_audio_query(client, message, chat_locks)

async def main():
    restart_time = load_rt().get("rt")
    save_rt({"rt": None, "is": False})
    try:
        await app.start()
        if restart_time:
            await logger.info(f"✅ **Бот успешно перезапущен!**\n⏳ **Полный перезапуск занял __{time.time()-restart_time:.2f}с__**")
        else:
            await logger.info("✅ **Бот успешно запущен!**")
        while True:
            await asyncio.sleep(60)
    except Exception as e:
        await logger.error(text=traceback.format_exc())
    finally:
        await logger.error(text="finally going...")
app.run(main())
