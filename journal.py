
import json
from datetime import datetime
from pathlib import Path
from threading import Lock

LOG_PATH = Path(__file__).parent / "data" / "events.jsonl"
lock = Lock()


def log_event(category, action):
    event = {
        "timestamp": datetime.now().astimezone().isoformat(),
        "category": category,
        "action": action
    }

    with lock:
        with open(LOG_PATH, "a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
