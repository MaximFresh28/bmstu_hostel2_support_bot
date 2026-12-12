
import json
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean

DATA_DIR = Path(__file__).parent / "data"
LOG_PATH = DATA_DIR / "events.jsonl"
CSV_PATH = DATA_DIR / "events.csv"

events = []

with open(LOG_PATH, encoding="utf-8") as file:
    for line in file:
        if not line.strip():
            continue

        event = json.loads(line)

        if "case_id" in event and "activity" in event:
            events.append(event)

fields = ["case_id", "activity", "timestamp", "category", "action"]

with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=fields,
        extrasaction="ignore",
        delimiter=";")
    writer.writeheader()
    writer.writerows(events)

cases = defaultdict(list)

for event in events:
    cases[event["case_id"]].append(event)

transitions = defaultdict(list)

for case_events in cases.values():
    case_events.sort(
        key=lambda event: datetime.fromisoformat(event["timestamp"])
    )

    for previous, current in zip(case_events, case_events[1:]):
        start = datetime.fromisoformat(previous["timestamp"])
        end = datetime.fromisoformat(current["timestamp"])

        duration = (end - start).total_seconds()

        transition = (
            previous["activity"] + " -> " + current["activity"]
        )

        transitions[transition].append(duration)

print("CSV сохранён:", CSV_PATH)
print("Количество событий:", len(events))
print("Количество обращений:", len(cases))

print("\nСреднее время переходов:")

results = sorted(
    transitions.items(),
    key=lambda item: mean(item[1]),
    reverse=True
)

for transition, durations in results:
    print(
        f"{transition}: {mean(durations):.2f} сек. "
        f"(наблюдений: {len(durations)})"
    )

if results:
    slowest, durations = results[0]

    print("\nСамый долгий переход:")
    print(f"{slowest}: {mean(durations):.2f} сек.")
else:
    print("Недостаточно данных для анализа.")
