import hashlib
import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from uuid import uuid4

LOG_PATH = Path(__file__).parent / "data" / "events.jsonl"
lock = Lock()


def to_json(event):
    return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def get_hash(event):
    text = to_json(event)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def check_journal(path):
    previous = "0" * 64
    number = 0

    if not path.exists():
        return 0, previous

    with open(path, "r", encoding="utf-8", newline="") as file:
        for line in file:
            number += 1

            if not line.strip():
                return number, None

            event = json.loads(line)

            if not isinstance(event, dict):
                return number, None

            if line != to_json(event) + "\n":
                return number, None

            if event.get("prev_hash") != previous:
                return number, None

            saved_hash = event.pop("hash", None)

            if saved_hash != get_hash(event):
                return number, None

            previous = saved_hash

    return number, previous


def log_event(category, action, case_id=None, activity=None):
    with lock:
        LOG_PATH.parent.mkdir(exist_ok=True)

        number, previous = check_journal(LOG_PATH)

        if previous is None:
            raise ValueError(f"Журнал повреждён в строке {number}")

        event = {
            "case_id": case_id or uuid4().hex,
            "activity": activity or action,
            "timestamp": datetime.now().astimezone().isoformat(),
            "category": category,
            "action": action,
            "prev_hash": previous
        }

        event["hash"] = get_hash(event)

        with open(LOG_PATH, "a", encoding="utf-8", newline="\n") as file:
            file.write(to_json(event) + "\n")