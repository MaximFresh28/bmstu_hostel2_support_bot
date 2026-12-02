
import json
from pathlib import Path

KB_PATH = Path(__file__).parent / "data" / "knowledge_base.json"


def load_knowledge():
    with open(KB_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def format_knowledge():
    records = load_knowledge()
    return "\n\n".join(
        f"Вопрос: {item['question']}\nОтвет: {item['answer']}"
        for item in records
    )
