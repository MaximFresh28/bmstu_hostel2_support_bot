
import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from uuid import uuid4

LOG_PATH = Path(__file__).parent / "data" / "events.jsonl"
lock = Lock()


def log_event(category, action, case_id=None, activity=None):
    event = {
        "case_id": case_id or uuid4().hex,
        "activity": activity or action,
        "timestamp": datetime.now().astimezone().isoformat(),
        "category": category,
        "action": action
    }

    with lock:
        with open(LOG_PATH, "a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
