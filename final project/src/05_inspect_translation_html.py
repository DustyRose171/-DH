import sys
from pathlib import Path
from lxml import html

sys.stdout.reconfigure(encoding="utf-8")
root = html.fromstring(Path("tmp_card43.html").read_text(encoding="utf-8"))
for tr in root.xpath("//table//tr"):
    cells = tr.xpath("./th|./td")
    if cells and "Русский перевод" in " ".join(cells[0].text_content().split()):
        print(html.tostring(cells[1], encoding="unicode")[:6000])
