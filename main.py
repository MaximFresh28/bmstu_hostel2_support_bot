
import os
import telebot
from dotenv import load_dotenv
from agent import process_message

load_dotenv()

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])


@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "👋 Привет! Я помощник общежития №2.\n\n"
        "🌐 Интернет и Wi-Fi\n"
        "🛠 Ремонт и неисправности\n"
        "🧺 Стирка и бытовые вопросы\n"
        "📋 Правила проживания\n\n"
        "Задай свой вопрос!\n"
        "Не отправляй личные данные и пароли."
    )


@bot.message_handler(content_types=["text"])
def handle_message(message):
    bot.send_chat_action(message.chat.id, "typing")

    result = process_message(message.text)

    print(
        result["category"],
        result["action"]
    )

    bot.send_message(
        message.chat.id,
        result["answer"]
    )


if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()
