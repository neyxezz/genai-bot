from pyrogram.types import *
import os

from translation import *
from config import *

def get_context_keyboard(context: list, current_index: int, page: int, context_length: int, user_id) -> InlineKeyboardMarkup:
    total_pages = (context_length + CONTEXT_PAGE_SIZE - 1) // CONTEXT_PAGE_SIZE
    start_index = page * CONTEXT_PAGE_SIZE
    end_index = min((page + 1) * CONTEXT_PAGE_SIZE, context_length)

    keyboard = []
    row = []
    for i in range(start_index, end_index):
        if i == current_index:
            button_text = f"✅ {i + 1}"
        else:
            button_text = str(i + 1)
        row.append(InlineKeyboardButton(button_text, callback_data=f"context_entry_{page}_{i}"))
        if len(row) == 5:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    page_buttons = []
    if total_pages > 1:
        page_buttons.append(InlineKeyboardButton("⏪", callback_data=f"page_switch_0_{current_index}") if page > 0 else InlineKeyboardButton("🚫", callback_data=f"none"))
        page_buttons.append(InlineKeyboardButton("◀️", callback_data=f"page_switch_{page - 1}_{current_index}") if page > 0 else InlineKeyboardButton("🚫", callback_data=f"none"))
        page_buttons.append(InlineKeyboardButton(f"({page+1}/{total_pages})", callback_data=f"context_info_{user_id}"))
        page_buttons.append(InlineKeyboardButton("▶️", callback_data=f"page_switch_{page + 1}_{current_index}") if page < total_pages - 1 else InlineKeyboardButton("🚫", callback_data=f"none"))
        page_buttons.append(InlineKeyboardButton("⏩", callback_data=f"page_switch_{total_pages - 1}_{current_index}") if page < total_pages - 1 else InlineKeyboardButton("🚫", callback_data=f"none"))

    else:
        page_buttons.append(InlineKeyboardButton(f"({page+1}/{total_pages})", callback_data=f"context_info_{user_id}"))

    if page_buttons:
        keyboard.append(page_buttons)

    keyboard.append([
        InlineKeyboardButton("🧹 Удалить весь контекст", callback_data="delete_all"),
        InlineKeyboardButton("❌ Удалить пару", callback_data=f"delete_current_{page}_{current_index}")
    ])
    keyboard.append([
        InlineKeyboardButton("🤖 Вывести ответ от Gemini", callback_data=f"gemini_response_{page}_{current_index}")
    ])

    return InlineKeyboardMarkup(keyboard)

def get_language_menu_keyboard(current_language):
    keyboard = []
    for lang_code, lang_name in AVAILABLE_LANGUAGES.items():
        keyboard.append([InlineKeyboardButton(
            f"✅ {lang_name}" if lang_code == current_language else lang_name,
            callback_data=f"set_lang_{lang_code}"
        )])
    return InlineKeyboardMarkup(keyboard)

def get_main_menu_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["RESET_SETTINGS_BUTTON"][lang], callback_data="show_reset_menu")],
            [InlineKeyboardButton(strings["MODEL_BUTTON"][lang], callback_data="show_model_menu")],
            [InlineKeyboardButton(strings["ROLES_BUTTON"][lang], callback_data="show_role_menu")],
            [InlineKeyboardButton(strings["MODE_BUTTON"][lang], callback_data="show_mode_menu")],
            [InlineKeyboardButton("✨ Личные настройки", callback_data="show_private_settings_menu")],
            [InlineKeyboardButton(strings["HELP_BUTTON"][lang], callback_data="show_info_menu")]
        ]
    )

def get_reset_menu_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["RESET_CONTEXT_BUTTON"][lang], callback_data="reset_context_confirm")],
            [
                InlineKeyboardButton(strings["RESET_KEY_BUTTON"][lang], callback_data="reset_key_confirm_yes"),
                InlineKeyboardButton(strings["RESET_MODEL_BUTTON"][lang], callback_data="reset_model_confirm_yes"),
            ],
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")],
        ]
    )

def get_reset_context_confirmation_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(strings["YES"][lang], callback_data="reset_context_confirm_yes"),
                InlineKeyboardButton(strings["NO"][lang], callback_data="reset_context_confirm_no"),
            ],
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_reset_menu")],
        ]
    )

def get_mode_menu_keyboard(current_mode, lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(
                f"{'✅ ' if current_mode == 'default' else ''}{strings['DEFAULT_MODE_BUTTON'][lang]}",
                callback_data="show_default_mode"
            )],
            [InlineKeyboardButton(
                f"{'✅ ' if current_mode == 'search' else ''}{strings['SEARCH_MODE_BUTTON'][lang]}",
                callback_data="show_search_mode"
            )],
            [InlineKeyboardButton(
                f"{'✅ ' if current_mode == 'image' else ''}{strings['IMAGE_MODE_BUTTON'][lang]}",
                callback_data="show_image_mode"
            )],
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")],
        ]
    )

def get_default_mode_keyboard(current_mode, lang):
    if current_mode != "default":
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["ENABLE"][lang], callback_data="default_enable")
                ],
                [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_mode_menu")],
            ]
        )

    else:
        return InlineKeyboardMarkup(
            [
#                [
#                    InlineKeyboardButton(strings["DISABLE"][lang], callback_data="default_disable")
#                ],
                [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_mode_menu")],
            ]
        )

def get_search_mode_keyboard(current_mode, lang):
    if current_mode != "search":
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["ENABLE"][lang], callback_data="search_enable")
                ],
                [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_mode_menu")],
            ]
        )

    else:
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["DISABLE"][lang], callback_data="search_disable")
                ],
                [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_mode_menu")],
            ]
        )

def get_image_mode_keyboard(current_mode, lang):
    if current_mode != "image":
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["ENABLE"][lang], callback_data="image_enable")
                ],
                [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_mode_menu")],
            ]
        )

    else:
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(strings["DISABLE"][lang], callback_data="image_disable")
                ],
                [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_mode_menu")],
            ]
        )


def get_model_menu_keyboard(current_model, lang):
    keyboard = []
    for model in AVAILABLE_MODELS:
        keyboard.append([InlineKeyboardButton(
            f"✅ {model}" if model == current_model else model,
            callback_data=f"select_model_{model}"
        )])
    keyboard.append([InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")])
    return InlineKeyboardMarkup(keyboard)

def get_role_menu_keyboard(current_role, lang):
    keyboard = []
    for role in AVAILABLE_ROLES:

        displayed_role = roles[role]["DISPLAYED_ROLE"][lang]
        keyboard.append([InlineKeyboardButton(
            f"✅ {displayed_role}" if role == current_role else displayed_role,
            callback_data=f"select_role_{role}"
        )])
    keyboard.append([InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")])
    return InlineKeyboardMarkup(keyboard)

def get_info_menu_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["PRIVACY_POLICY_BUTTON"][lang], callback_data="show_privacy_policy")],
            [InlineKeyboardButton(strings["COMMANDS_BUTTON"][lang], callback_data="show_help")],
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")],
        ]
    )

def get_privacy_policy_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_info_menu")],
        ]
    )

def get_help_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_info_menu")],
        ]
    )

def get_search_result_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")],
        ]
    )

def get_reset_result_keyboard(lang):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(strings["BACK_BUTTON"][lang], callback_data="back_to_main_menu")],
        ]
    )

