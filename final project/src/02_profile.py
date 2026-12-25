import sys
from collections import Counter
from pathlib import Path
import json

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
path = Path("data/raw/bld_cards.jsonl")
records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
print("records", len(records))
print("cities", Counter(r["city_list"] for r in records))
print("author gender", Counter(r["fields"].get("Пол автора", "") for r in records))
print("category", Counter(r["fields"].get("Категория", "") for r in records))
print("genre top", Counter(r["fields"].get("Жанр", "") for r in records).most_common(15))
print("missing text", sum(not r["text"] for r in records))
print("missing translation", sum(not r["translation_ru"] for r in records))
print("lead", [r["path"] for r in records if "lead" in r["path"]])
print("empty dates", sum(not r["date_list"] for r in records))
print("text chars", pd.Series([len(r["text"]) for r in records]).describe())
print("fields keys", Counter(k for r in records for k in r["fields"]).most_common())
# sample female author cards
female = [r for r in records if r["fields"].get("Пол автора") == "женский"]
print("female cards", len(female))
for r in female[:10]:
    print(r["path"], "|", r["date_list"], "|", r["fields"].get("Жанр"), "|", r["content_list"][:120])
# sample content patterns
print("content starts От", sum(r["content_list"].startswith("От ") for r in records))
print("content starts К", sum(r["content_list"].startswith("К ") for r in records))
print("content starts Поклон", sum(r["content_list"].startswith("Поклон") for r in records))
