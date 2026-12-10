
import os
import telebot
from dotenv import load_dotenv
from agent import process_message
from admin import register_admin_handlers, offer_admin, handle_pending
from journal import log_event
from pathlib import Path
from telebot import types

load_dotenv()

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])

register_admin_handlers(bot)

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
        "👋 Привет! Я помощник общежития №2.\n\n"
        "🌐 Интернет и Wi-Fi\n"
        "🛠 Ремонт и неисправности\n"
        "🧺 Стирка и бытовые вопросы\n"
        "📋 Правила проживания\n\n"
        "Задай свой вопрос!\n\n"
        "Сообщения обрабатываются нейросетью.\n"
        "При необходимости можно написать админу бота.\n"
        "Не отправляй личные данные и пароли."
    )


@bot.message_handler(content_types=["text"], chat_types=["private"])
def handle_message(message):

    if handle_pending(bot, message):
        return

    bot.send_chat_action(message.chat.id, "typing")

    result = process_message(message.text)

    category = result["category"]
    action = result["action"]

    if action == "escalate":
        log_event(category, "offer_admin")
        offer_admin(bot, message.chat.id, category)
        return

    log_event(category, action)
    bot.send_message(message.chat.id, result["answer"])

    if action == "answer" and result.get("id") in ROUTER_IDS:
        send_router_manual(message.chat.id)


if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()
