import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
records = {r["path"]: r for r in (json.loads(l) for l in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines())}
paths = [
    "novgorod/1175", "novgorod/334", "novgorod/603", "novgorod/979", "novgorod/989",
    "staraya-russa/35", "novgorod/213", "novgorod/1016", "novgorod/671", "novgorod/945",
    "novgorod/915i", "novgorod/1031", "novgorod/380", "novgorod/1220", "novgorod/58",
    "novgorod/849", "novgorod/798", "novgorod/1177", "novgorod/442", "novgorod/747",
    "novgorod/357", "novgorod/825", "novgorod/931", "novgorod/942", "novgorod/328",
    "staraya-russa/43", "novgorod/283", "novgorod/748", "novgorod/1171", "novgorod/307",
    "novgorod/1016", "novgorod/213", "novgorod/58", "novgorod/9",
]
for p in paths:
    r = records[p]
    print("\n===", p, "===")
    print("Пол автора:", r["fields"].get("Пол автора", ""))
    print("Жанр:", r["fields"].get("Жанр", ""), "| Категория:", r["fields"].get("Категория", ""))
    print("Содержание:", r["content_list"])
    print("Текст:", r["text"][:280].replace("\n", " / "))
    print("Перевод:", r["translation_ru"][:400].replace("\n", " / "))
