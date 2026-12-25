import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
records = [json.loads(line) for line in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines()]

# Extract the leading "От X к Y" / "От X" / "К Y" part, ignoring the parenthetical
# explanation and trailing "Блок ...".  We keep the raw person strings for review.
def leading(s: str) -> str:
    s = s.strip()
    s = re.sub(r"\s+Блок .*$", "", s)
    return s

def split_pair(s: str):
    s = leading(s)
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?От\s+(.+?)\s+к\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return m.group(1).strip(), m.group(2).strip(), "От…к"
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?От\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return m.group(1).strip(), "", "От"
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?К\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return "", m.group(1).strip(), "К"
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?Письмо\s+к\s+(.+?)(?:\s*[—:\(].*)?$", s, re.I)
    if m:
        return "", m.group(1).strip(), "Письмо к"
    return "", "", "other"

rows = []
for r in records:
    a, b, pattern = split_pair(r["content_list"])
    rows.append((r["path"], r["fields"].get("Пол автора", ""), pattern, a, b, r["content_list"]))

print("patterns", Counter(x[2] for x in rows))
print("unique authors:")
for x, c in Counter(x[3] for x in rows if x[3]).most_common():
    print(c, "|", x)
print("unique addressees:")
for x, c in Counter(x[4] for x in rows if x[4]).most_common():
    print(c, "|", x)
print("\nother content strings containing female-ish terms:")
pat = re.compile(r"жен|матер|мати|доч|сестр|вдов|дев|невест|тетк|снох|игумен|попадь|ткачих|госпож|княгин|боярын|монахи|черниц|послушниц|отроков|девиц|девушк|рабын|жинк|женщ|жене|жену|жены", re.I)
for x in rows:
    if x[2] == "other" and pat.search(x[5]):
        print(x[0], "|", x[1], "|", x[5])
