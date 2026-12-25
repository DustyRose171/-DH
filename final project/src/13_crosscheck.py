import csv
import json
import sys
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "data/raw/external"
EXT.mkdir(parents=True, exist_ok=True)
BASE = "https://raw.githubusercontent.com/dendenlarin/na-bereste-research/main/data"

def fetch(name):
    path = EXT / name
    if not path.exists():
        req = urllib.request.Request(f"{BASE}/{name}", headers={"User-Agent": "Mozilla/5.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    return path

cat_path = fetch("catalogue.tsv")
doc_path = fetch("documents.tsv")
cat = list(csv.DictReader(cat_path.open(encoding="utf-8"), delimiter="\t"))
docs = list(csv.DictReader(doc_path.open(encoding="utf-8"), delimiter="\t"))
print("catalogue rows", len(cat), "documents rows", len(docs))
print("catalogue with id", sum(1 for r in cat if r["id"]))
missing = [r for r in cat if not r["id"]]
print("catalogue without UD id", len(missing))
for r in missing:
    print(r["city"], r["number"], r["url"])

our = {r["path"]: r for r in (json.loads(l) for l in (ROOT / "data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines())}
cat_urls = {r["url"].rstrip("/"): r for r in cat}
our_urls = {r["url"].rstrip("/"): r for r in our.values()}
print("URL overlap", len(set(cat_urls) & set(our_urls)))
print("cat only", len(set(cat_urls) - set(our_urls)))
print("our only", len(set(our_urls) - set(cat_urls)))
for u in sorted(set(cat_urls) - set(our_urls))[:10]:
    print("cat only url", u)
for u in sorted(set(our_urls) - set(cat_urls))[:10]:
    print("our only url", u)
