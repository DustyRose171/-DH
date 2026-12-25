import sys
import urllib.request
from pathlib import Path
from lxml import html

sys.stdout.reconfigure(encoding="utf-8")
URL = "https://gramoty.ru/birchbark/document/show/novgorod/43/"
req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
raw = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
Path("tmp_card43.html").write_text(raw, encoding="utf-8")
root = html.fromstring(raw)
print("len", len(raw))
# print tables
for t_i, table in enumerate(root.xpath("//table")):
    print("TABLE", t_i, "rows", len(table.xpath(".//tr")))
    for tr in table.xpath(".//tr")[:12]:
        cells = [" ".join(x.text_content().split()) for x in tr.xpath("./th|./td")]
        print("  ", cells)
