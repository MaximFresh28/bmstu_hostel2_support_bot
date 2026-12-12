
import os
import telebot
from dotenv import load_dotenv
from agent import process_message
from admin import register_admin_handlers, offer_admin, handle_pending
from journal import log_event
from report import register_report_handler
from pathlib import Path
from telebot import types
from uuid import uuid4

load_dotenv()

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])

register_admin_handlers(bot)
register_report_handler(bot)

SOURCES = Path(__file__).parent / "docs" / "sources"



ROUTER_IDS = {"KB-004", "KB-016", "KB-017"}

def send_router_manual(chat_id):
    try:
        with (
            open(SOURCES / "Интернет 1.png", "rb") as photo1,
            open(SOURCES / "Интернет 2.png", "rb") as photo2,
            open(SOURCES / "Интернет 3.png", "rb") as photo3
        ):
            bot.send_media_group(chat_id, [
                types.InputMediaPhoto(
                    photo1,
                    caption="🌐 Инструкция по настройке роутера"
                ),
                types.InputMediaPhoto(photo2),
                types.InputMediaPhoto(photo3)
            ])
    except Exception as error:
        print("Ошибка отправки инструкции:", type(error).__name__)


@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "👋 <b>Привет! Добро пожаловать в общагу №2!</b>\n\n"
        "Я твой ИИ-помощник по вопросам проживания "
        "в общежитии.\n\n"
        "<b>Чем могу помочь?</b>\n\n"
        "🌐 Интернет и настройка Wi-Fi\n"
        "🔧 Ремонт и неисправности\n"
        "🧺 Стиралки и бытовые вопросы\n"
        "🕒 График работы администрации\n"
        "📋 Правила проживания и оплата\n"
        "💬 Чаты общежития\n\n"
        "✍️ Просто напиши свой вопрос обычным языком. "
        "Если не смогу помочь, предложу связаться "
        "с админом бота.\n\n"
        "🔒 Не отправляй пароли и личные данные.",
        parse_mode="HTML"
    )

    

@bot.message_handler(content_types=["text"], chat_types=["private"])
def handle_message(message):

    if handle_pending(bot, message):
        return

    case_id = uuid4().hex

    log_event("unknown", "received", case_id)

    bot.send_chat_action(message.chat.id, "typing")

    result = process_message(message.text)

    category = result["category"]
    action = result["action"]

    if action != "fallback":
        log_event(category, "classified", case_id)

    if action == "escalate":
        offer_admin(bot, message.chat.id, category, case_id)
        log_event(category, "offer_admin", case_id)
        return

    bot.send_message(message.chat.id, result["answer"])
    log_event(category, action, case_id)

    if action == "answer" and result.get("id") in ROUTER_IDS:
        send_router_manual(message.chat.id)


if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()
