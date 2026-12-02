
import os
import telebot
from dotenv import load_dotenv

load_dotenv()

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])


@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! Я бот-помощник общежития №2.\n"
        "Задай мне вопрос об общежитии."
    )


@bot.message_handler(content_types=["text"])
def handle_message(message):
    bot.send_message(message.chat.id, "Твой вопрос получен.")


if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()
