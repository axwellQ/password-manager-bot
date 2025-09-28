# bot.py
import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from database import init_db, add_password, get_passwords_by_service, get_all_services
import os
import html
from dotenv import load_dotenv

# Загрузка настроек
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
MASTER_PASSWORD = os.getenv("MASTER_PASSWORD")

if not BOT_TOKEN or not MASTER_PASSWORD:
    raise ValueError("Укажите BOT_TOKEN и MASTER_PASSWORD в .env")

# Настройка логгера
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация БД
init_db()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"Привет, {user.first_name}! 👋\n\n"
        "Я — твой безопасный менеджер паролей.\n\n"
        "Команды:\n"
        "/add — добавить логин/пароль\n"
        "/get <ключ> — получить пароль\n"
        "/list — список сервисов\n\n"
        "🔒 Все данные шифруются. Работаю только в личке!"
    )

async def add_password_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("Работаю только в личных сообщениях!")
        return

    await update.message.reply_text(
        "Введите данные в формате:\n"
        "`сервис логин пароль`\n\n"
        "Пример: `github myuser secret123`",
        parse_mode="Markdown"
    )
    context.user_data['awaiting_add'] = True



async def get_password_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("Работаю только в личных сообщениях!")
        return

    args = context.args
    if not args:
        await update.message.reply_text("Использование: /get <ключевое_слово>")
        return

    service = " ".join(args)
    user_id = update.effective_user.id
    results = get_passwords_by_service(user_id, service, MASTER_PASSWORD)

    if not results:
        await update.message.reply_text(f"Ничего не найдено по ключу: <code>{html.escape(service)}</code>", parse_mode="HTML")
        return

    response = f"Найдено {len(results)} записей для <code>{html.escape(service)}</code>:\n\n"
    for i, (login, pwd) in enumerate(results, 1):
        response += (
            f"{i}. Логин: <code>{html.escape(login)}</code>\n"
            f"   Пароль: <span class=\"tg-spoiler\">{html.escape(pwd)}</span>\n\n"
        )

    await update.message.reply_text(response, parse_mode="HTML")

async def list_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        return
    user_id = update.effective_user.id
    services = get_all_services(user_id)
    if services:
        text = "Ваши сервисы:\n" + "\n".join(f"• {s}" for s in services)
    else:
        text = "Нет сохранённых паролей."
    await update.message.reply_text(text)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        return

    if context.user_data.get('awaiting_add'):
        context.user_data['awaiting_add'] = False
        text = update.message.text.strip()
        parts = text.split(maxsplit=2)
        if len(parts) != 3:
            await update.message.reply_text("Неверный формат. Пример: `github myuser secret123`", parse_mode="Markdown")
            return

        service, login, password = parts
        user_id = update.effective_user.id
        add_password(user_id, service.lower(), login, password, MASTER_PASSWORD)
        await update.message.reply_text(f"✅ Пароль для `{service}` сохранён!", parse_mode="Markdown")
        return

    await update.message.reply_text("Используйте команды: /add, /get, /list")

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_password_handler))
    app.add_handler(CommandHandler("get", get_password_handler))
    app.add_handler(CommandHandler("list", list_services))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()