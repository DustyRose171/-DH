import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
roles = pd.read_csv(ROOT / "data/women_roles.csv")

def norm(s):
    return " ".join(str(s).lower().replace("ё", "е").split())

bad = []
for _, r in roles.iterrows():
    q = norm(r["evidence_quote"])
    refs = [r["person_ref"], r["person_name_norm"]]
    ok = any(norm(x) and norm(x) in q for x in refs if pd.notna(x))
    if not ok:
        bad.append((r["record_id"], r["doc_id"], r["role"], r["person_ref"], r["person_name_norm"], r["evidence_quote"][:160]))
print("roles", len(roles), "quote/ref mismatch", len(bad))
for b in bad:
    print(b)
