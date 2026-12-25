import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from female_lexicon import find_female_matches

sys.stdout.reconfigure(encoding="utf-8")
records = [json.loads(line) for line in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines()]
hits = []
for r in records:
    ms = find_female_matches(r["translation_ru"])
    if ms:
        hits.append((r["path"], [(m.text, m.canonical, m.kind, m.ambiguous) for m in ms]))
print("cards with female-like terms in translation:", len(hits))
print("total matches:", sum(len(x[1]) for x in hits))
for path, ms in hits[:80]:
    print(path, "|", "; ".join(f"{t}->{c}({k}{'?' if a else ''})" for t, c, k, a in ms))
print("canonical counts:")
c = Counter(c for _, ms in hits for _, c, _, _ in ms)
print(c.most_common(60))
