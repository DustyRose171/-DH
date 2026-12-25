import sys
from pathlib import Path
from lxml import html

sys.stdout.reconfigure(encoding="utf-8")
raw = Path("tmp_card43.html").read_text(encoding="utf-8")
root = html.fromstring(raw)
for t_i, table in enumerate(root.xpath("//table")):
    print("TABLE", t_i)
    for tr in table.xpath(".//tr"):
        cells = [" ".join(x.text_content().split()) for x in tr.xpath("./th|./td")]
        print(len(cells), [c[:120] for c in cells])
