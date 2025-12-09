from pyrogram import Client
from pyrogram.types import *

import subprocess, glob, os

def human_readable_size(size, decimal_places=2):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size < 1024.0:
            break
        size /= 1024.0
    return f"{size:.{decimal_places}f} {unit}"

async def load_files(client: Client, message: Message, args):
    try:
        current_dir = os.getcwd()

        if not args:
            files = glob.glob("*")
            if files:
                sorted_files = sorted(files)
                file_list = "\n".join([
                    f"📁 `{os.path.basename(file)}` - {human_readable_size(os.path.getsize(file))}"
                    if os.path.isdir(file)
                    else f"📄 `{os.path.basename(file)}` - {human_readable_size(os.path.getsize(file))}"
                    for file in sorted_files
                ])
                output_text = f"`{current_dir}`\n\n{file_list}"
                if len(output_text) > 4096:
                    output_text = f"`{current_dir}`"
                await message.reply(output_text)
            else:
                await message.reply(f"`{current_dir}`\n\n`Empty.`")
        else:
            target_path = args[0]
            if os.path.isdir(target_path):
                files = glob.glob(os.path.join(target_path, "*"))
                if files:
                    sorted_files = sorted(files)
                    file_list = "\n".join([
                        f"📁 `{os.path.basename(file)}` - {human_readable_size(os.path.getsize(file))}"
                        if os.path.isdir(file)
                        else f"📄 `{os.path.basename(file)}` - {human_readable_size(os.path.getsize(file))}"
                        for file in sorted_files
                    ])
                    output_text = f"`{current_dir+'/'+target_path}`\n\n{file_list}"
                    if len(output_text) > 4096:
                        output_text = output_text[:4096-len(output_text)]
                    await message.reply(output_text)
                else:
                    await message.reply(f"`{current_dir+'/'+target_path}`\n\n`Empty.`")
            elif os.path.isfile(target_path):
                await message.reply_document(open(target_path, "rb"), file_name=os.path.basename(target_path))
            else:
                await message.reply("file or directory not found")
    except FileNotFoundError:
        await message.reply("file not found")
    except Exception as e:
        await message.reply(f"{str(e)}")


async def upload_file(client: Client, message: Message, args):
    if not message.reply_to_message:
        await message.reply("🤔 Ответь на документ для загрузки")
        return

    reply = message.reply_to_message
    if not reply.document:
        await message.reply("🤔 Ответь на документ для загрузки")
        return

    try:
        doc = reply.document
        file_name = doc.file_name
        file_id = reply.id

        if not args:
            await message.reply("🤔 Укажи директорию или путь к файлу")
            return

        target_path = args[0]

        if not os.path.isabs(target_path):
            target_path = os.path.join(os.getcwd(), target_path)
        full_path = os.path.join(target_path, file_name)

        if os.path.exists(target_path):
            if os.path.isdir(target_path):
                full_path = os.path.join(target_path, file_name)
                if os.path.exists(full_path):
                    await message.reply("❓ Файл уже существует. Заменить?", quote=True, reply_markup=InlineKeyboardMarkup(
                        [[
                            InlineKeyboardButton("✅ Да", callback_data=f"replace_yes|{full_path}|{file_id}"),
                            InlineKeyboardButton("❌ Нет", callback_data="replace_no")
                        ]]
                    ))
                else:
                    try:
                        await client.download_media(message=reply, file_name=full_path)
                        await message.reply(f"✅ Файл загружен как `{full_path}`")
                    except BadRequest as e:
                        await message.reply(f"❌ Ошибка загрузки файла: {e}")
                        return
            elif os.path.isfile(target_path):
                await message.reply("❓ Файл уже существует. Заменить?", quote=True, reply_markup=InlineKeyboardMarkup(
                    [[
                        InlineKeyboardButton("✅ Да", callback_data=f"replace_yes|{target_path}|{file_id}"),
                        InlineKeyboardButton("❌ Нет", callback_data="replace_no")
                    ]]
                ))
            else:
                await message.reply("🤔 Указанная директория не является файлом или папкой")
        else:
            await message.reply("🤔 Указанная директория не существует")

    except Exception as e:
        await message.reply(f"Error: {str(e)}")

