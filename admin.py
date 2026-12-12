
import os
from uuid import uuid4
from threading import Lock
from telebot import types
from journal import log_event

requests = {}
pending = {}
lock = Lock()


def get_admins():
    return {
        int(value.strip())
        for value in os.getenv("ADMIN_IDS", "").split(",")
        if value.strip().isdigit()
    }


def offer_admin(bot, chat_id, category, case_id):
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton(
        "✍️ Хочу написать",
        callback_data=f"ask_admin:{category}:{case_id}"
    ))

    bot.send_message(
        chat_id,
        "Для решения этого вопроса нужно обратиться к админу бота.\n\n"
        "Хочешь написать админу? Если нет, просто задай другой вопрос.",
        reply_markup=keyboard
    )


def request_keyboard(request_id):
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton(
        "✍️ Написать ещё",
        callback_data=f"continue:{request_id}"
    ))
    keyboard.add(types.InlineKeyboardButton(
        "✅ Закрыть обращение",
        callback_data=f"close:{request_id}"
    ))
    return keyboard


def send_to_admins(bot, request_id, category, text):
    sent = False

    for admin_id in get_admins():
        try:
            bot.send_message(
                admin_id,
                f"📩 Обращение #{request_id}\n"
                f"Категория: {category}\n\n"
                f"{text}\n\n"
                f"Для ответа:\n/reply {request_id} текст ответа"
            )
            sent = True
        except Exception as error:
            print("Ошибка отправки:", type(error).__name__)

    return sent


def handle_pending(bot, message):
    user_id = message.chat.id

    with lock:
        state = pending.get(user_id)

        if state is None:
            return False

        if len(message.text) > 1500:
            bot.send_message(
                user_id,
                "Сократи обращение до 1500 символов."
            )
            return True

        pending.pop(user_id)
        category = state["category"]
        case_id = state["case_id"]
        request_id = state.get("request_id")
        is_new = request_id is None

        if is_new:
            request_id = uuid4().hex[:8]

            requests[request_id] = {
                "user_id": user_id,
                "category": category,
                "case_id": case_id
            }

        elif request_id not in requests:
            bot.send_message(user_id, "Обращение уже закрыто.")
            return True

        sent = send_to_admins(
            bot, request_id, category, message.text
        )

        if not sent and is_new:
            requests.pop(request_id, None)

        if sent:
            log_event(category, "escalate", case_id)
        else:
            log_event(category, "handoff_failed", case_id)

    if sent:
        bot.send_message(
            user_id,
            f"📩 Обращение #{request_id} передано админу.\n"
            "Ответ появится здесь, когда админ его отправит.",
            reply_markup=request_keyboard(request_id)
        )
    else:
        bot.send_message(
            user_id,
            "Не удалось передать обращение."
        )

    return True


def register_admin_handlers(bot):

    @bot.message_handler(commands=["id"], chat_types=["private"])
    def show_id(message):
        bot.send_message(
            message.chat.id,
            f"Ваш ID: {message.from_user.id}"
        )

    @bot.callback_query_handler(
        func=lambda call: bool(call.data) and call.data.startswith("ask_admin:")
    )
    def ask_admin(call):
        bot.answer_callback_query(call.id)

        if call.message.chat.type != "private":
            return

        parts = call.data.split(":", 2)

        if len(parts) != 3:
            bot.send_message(call.message.chat.id, "Кнопка устарела.")
            return

        _, category, case_id = parts

        if category not in (
            "question", "technical", "repair",
            "complaint", "unknown"
        ):
            return

        with lock:
            pending[call.from_user.id] = {
                "category": category,
                "case_id": case_id
            }

        bot.send_message(
            call.message.chat.id,
            "✍️ Опиши свою проблему одним сообщением.\n"
            "Не указывай личные данные и пароли.\n\n"
            "Для отмены: /cancel"
        )

    @bot.message_handler(commands=["cancel"], chat_types=["private"])
    def cancel(message):
        with lock:
            pending.pop(message.chat.id, None)

        bot.send_message(
            message.chat.id,
            "Ввод отменён. Можешь задать другой вопрос."
        )

    @bot.message_handler(commands=["reply"], chat_types=["private"])
    def reply(message):
        if message.from_user.id not in get_admins():
            bot.reply_to(message, "Нет доступа.")
            return

        parts = message.text.split(maxsplit=2)

        if len(parts) != 3:
            bot.reply_to(message, "Формат: /reply ID текст")
            return

        request_id = parts[1].lstrip("#")
        answer = parts[2]

        with lock:
            request = requests.get(request_id)

            if request is None:
                bot.reply_to(
                    message,
                    "Обращение не найдено или закрыто."
                )
                return

            try:
                bot.send_message(
                    request["user_id"],
                    f"👤 Ответ админа:\n\n{answer}\n\n"
                    "Твой вопрос решён?",
                    reply_markup=request_keyboard(request_id)
                )
            except Exception:
                bot.reply_to(message, "Не удалось отправить ответ.")
                return

            log_event(
                request["category"],
                "admin_reply",
                request["case_id"]
            )

        bot.reply_to(
            message,
            "✅ Ответ отправлен. Обращение открыто."
        )

    @bot.callback_query_handler(
        func=lambda call: bool(call.data) and call.data.startswith("continue:")
    )
    def continue_request(call):
        bot.answer_callback_query(call.id)

        if call.message.chat.type != "private":
            return

        request_id = call.data.split(":", 1)[1]

        with lock:
            request = requests.get(request_id)

            if request is None or request["user_id"] != call.from_user.id:
                bot.send_message(
                    call.message.chat.id,
                    "Обращение недоступно."
                )
                return

            pending[call.from_user.id] = {
                "category": request["category"],
                "request_id": request_id,
                "case_id": request["case_id"]
            }

        bot.send_message(
            call.message.chat.id,
            "✍️ Напиши дополнительное сообщение админу.\n"
            "Для отмены: /cancel"
        )

    @bot.callback_query_handler(
        func=lambda call: bool(call.data) and call.data.startswith("close:")
    )
    def close_request(call):
        bot.answer_callback_query(call.id)

        if call.message.chat.type != "private":
            return

        request_id = call.data.split(":", 1)[1]

        with lock:
            request = requests.get(request_id)

            if request is None or request["user_id"] != call.from_user.id:
                bot.send_message(
                    call.message.chat.id,
                    "Обращение недоступно или уже закрыто."
                )
                return

            requests.pop(request_id)

            state = pending.get(call.from_user.id, {})

            if state.get("request_id") == request_id:
                pending.pop(call.from_user.id, None)

            log_event(
                request["category"],
                "closed",
                request["case_id"]
            )

        bot.send_message(
            call.message.chat.id,
            "✅ Обращение закрыто. Можешь задать новый вопрос."
        )

        for admin_id in get_admins():
            try:
                bot.send_message(
                    admin_id,
                    f"✅ Обращение #{request_id} закрыто пользователем."
                )
            except Exception as error:
                print("Ошибка уведомления:", type(error).__name__)
