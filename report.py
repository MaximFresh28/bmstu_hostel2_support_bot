
import json
from collections import Counter
from journal import LOG_PATH, lock
from admin import get_admins


def build_report():
    cases = {}
    transferred = set()
    closed = set()
    fallback = set()

    with lock:
        if not LOG_PATH.exists():
            return "Журнал пока пуст."

        lines = LOG_PATH.read_text(encoding="utf-8").splitlines()

    for line in lines:
        if not line.strip():
            continue

        event = json.loads(line)

        case_id = event.get("case_id")

        if not case_id:
            continue

        category = event["category"]
        action = event["action"]

        if action != "received":
            cases[case_id] = category

        if action == "escalate":
            transferred.add(case_id)

        if action == "closed":
            closed.add(case_id)

        if action == "fallback":
            fallback.add(case_id)

    counts = Counter(cases.values())

    return (
        "📊 Статистика обращений\n\n"
        f"Всего: {len(cases)}\n\n"
        f"📋 Информационные: {counts['question']}\n"
        f"🌐 Технические: {counts['technical']}\n"
        f"🔧 Ремонт: {counts['repair']}\n"
        f"⚠️ Жалобы: {counts['complaint']}\n"
        f"❓ Неизвестные: {counts['unknown']}\n\n"
        f"👤 Передано админу: {len(transferred)}\n"
        f"✅ Закрыто обращений: {len(closed)}\n"
        f"⏳ Незакрытые: {len(transferred - closed)}\n"
        f"❌ Сбои ИИ: {len(fallback)}"
    )


def register_report_handler(bot):

    @bot.message_handler(commands=["report"], chat_types=["private"])
    def report(message):
        if message.from_user.id not in get_admins():
            bot.reply_to(message, "Нет доступа.")
            return

        bot.send_message(message.chat.id, build_report())
