import sys
from lxml import html

sys.stdout.reconfigure(encoding="utf-8")

doc = html.parse("tmp_list.html").getroot()
rows = doc.xpath("//table[@data-vyfony-filterable-table]//tr")
print("rows", len(rows))
for i, row in enumerate(rows[:4]):
    print("---- ROW", i, "----")
    print(html.tostring(row, encoding="unicode")[:3000])
