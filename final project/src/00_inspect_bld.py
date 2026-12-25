import re
import urllib.request
from pathlib import Path

URL = "https://gramoty.ru/birchbark/document/list/"
OUT = Path("tmp_list.html")

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
OUT.write_text(html, encoding="utf-8")
print("len", len(html))
print("has 'Найдено'", "Найдено" in html)
for m in re.findall(r'href="([^"]*page[^"]*)"', html)[:30]:
    print("PAGE", m)
idx = html.find("Найдено")
print(html[max(0, idx - 300):idx + 300] if idx >= 0 else "no count")
