import json
from pathlib import Path
from hash_chain import get_hash_chain, verify

LOG_FILE = Path("events.jsonl")

with LOG_FILE.open("r", encoding="utf-8") as file:
    events = [json.loads(line) for line in file if line.strip()]

if len(events) != 3 or not verify(events[:2]):
    raise ValueError("Журнал отличается от ожидаемого. Исправление остановлено.")

if "hash" in events[2] or "prev_hash" in events[2]:
    raise ValueError("Третья запись уже содержит хэши.")

prev_hash = events[1]["hash"]
events[2]["prev_hash"] = prev_hash
new_hash = get_hash_chain(prev_hash, events[2])
events[2]['hash'] = new_hash

print("Проверка после исправления:", verify(events))

if verify(events):
    with LOG_FILE.open("w", encoding="utf-8") as file:
        for event in events:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
    print("Журнал исправлен и сохранён!")
else:
    print("Ошибка проверки. Журнал не изменён.")