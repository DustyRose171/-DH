import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
records = {r["path"]: r for r in (json.loads(l) for l in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines())}
for p in ["novgorod/913", "novgorod/916", "novgorod/1192", "novgorod/560", "novgorod/508", "novgorod/595", "novgorod/503", "novgorod/506", "novgorod/522", "novgorod/3", "smolensk/10", "smolensk/5/7", "staraya-russa/2", "novgorod/1029/980"]:
    r = records[p]
    print("\n===", p, "===")
    print("Категория:", r["fields"].get("Категория", ""), "| Жанр:", r["fields"].get("Жанр", ""))
    print("Содержание:", r["content_list"])
    print("Перевод:", r["translation_ru"][:900].replace("\n", " / "))
