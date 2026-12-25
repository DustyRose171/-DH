import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
records = {r["path"]: r for r in (json.loads(l) for l in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines())}
for p in ["staraya-russa/7", "staraya-russa/8", "staraya-russa/10", "staraya-russa/38", "staraya-russa/51", "novgorod/979", "novgorod/989", "novgorod/728", "novgorod/931"]:
    r = records[p]
    print("\n===", p, "===")
    print("Пол автора:", r["fields"].get("Пол автора", ""))
    print("Содержание:", r["content_list"])
    print("Перевод:", r["translation_ru"][:500].replace("\n", " / "))
