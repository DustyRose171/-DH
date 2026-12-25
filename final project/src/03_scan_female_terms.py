import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
records = [json.loads(line) for line in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines()]

# Rough stems for female names / female-referring terms. These are only seeds for
# candidate generation; every hit must be checked against the card and text.
stems = [
    "анн", "анастас", "настас", "ностас", "мари", "марф", "матрон", "ульян", "юли",
    "феврон", "фоврон", "федос", "фекл", "варвар", "катерин", "ирин", "пелаг",
    "овдок", "евдок", "соф", "малан", "мелан", "милуш", "домн", "агаф", "огаф",
    "фетин", "фоти", "фефил", "офим", "хрестин", "христин", "недел", "неждан",
    "голуб", "любав", "прекрас", "забав", "гостят", "нежк", "перешк", "рощен",
    "лукер", "лукь", "оксин", "ксен", "татьян", "ярин", "офросен", "ефрос",
    "евфим", "харитан", "янк", "мирослав", "март", "передьслав", "олен", "елен",
    "игумен", "попадь", "ткачих", "вдов", "девк", "невест", "дочер", "дочь",
    "матер", "мати", "жен", "сестр", "тетк", "снох", "невестк", "кормилиц",
    "госпож", "боярын", "княгин", "монахи", "черниц", "послушниц", "отроков",
    "девиц", "девушк", "рабын", "раба",
]
pat = re.compile("|".join(stems), re.I)
hits = []
for r in records:
    c = r["content_list"]
    if pat.search(c):
        hits.append(r)
print("cards with rough female stems in content:", len(hits))
for r in hits:
    print(r["path"], "|", r["fields"].get("Пол автора", ""), "|", r["content_list"])
