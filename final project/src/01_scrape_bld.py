"""Scrape the BLD/gramoty.ru database.

The list page contains all cards (1319 on 2026-12-25).  For every card we
store the card URL, the visible metadata fields, the normalized text and the
Russian translation.  Raw parsed records are written to JSONL; the raw HTML
is cached separately so that parsing decisions can be checked later.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from lxml import html as lxml_html

sys.stdout.reconfigure(encoding="utf-8")

BASE = "https://gramoty.ru"
LIST_URL = BASE + "/birchbark/document/list/"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CARDS_HTML = RAW / "cards"
CARDS_HTML.mkdir(parents=True, exist_ok=True)


def fetch(url: str, timeout: int = 60) -> str:
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; birchbark-women-research/1.0)",
                    "Accept": "text/html,application/xhtml+xml",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8")
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"failed to fetch {url}: {last}")


def clean_space(s: str) -> str:
    return " ".join((s or "").replace("\xa0", " ").split())


def parse_list() -> list[dict]:
    list_path = RAW / "bld_list.html"
    if not list_path.exists():
        list_path.write_text(fetch(LIST_URL), encoding="utf-8")
    raw = list_path.read_text(encoding="utf-8")
    root = lxml_html.fromstring(raw)
    rows = []
    for tr in root.xpath("//table[@data-vyfony-filterable-table]//tr"):
        link = tr.xpath("./th//a/@href")
        if not link:
            continue
        href = link[0]
        cells = tr.xpath("./td")
        if len(cells) < 3:
            continue
        rows.append(
            {
                "url": BASE + href,
                "path": href.split("/birchbark/document/show/", 1)[-1].strip("/"),
                "number": clean_space(tr.xpath("./th//a")[0].text_content()),
                "date_list": clean_space(cells[0].text_content()),
                "city_list": clean_space(cells[1].text_content()),
                "content_list": clean_space(cells[2].text_content()),
            }
        )
    return rows


def inner_text_with_breaks(el) -> str:
    s = lxml_html.tostring(el, encoding="unicode")
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&")
    return "\n".join(line.strip() for line in s.splitlines() if line.strip()).strip()


def parse_card(row: dict) -> dict:
    path = row["path"]
    html_path = CARDS_HTML / (path.replace("/", "__") + ".html")
    if not html_path.exists():
        html_path.write_text(fetch(row["url"]), encoding="utf-8")
    raw = html_path.read_text(encoding="utf-8")
    root = lxml_html.fromstring(raw)

    fields: dict[str, str] = {}
    text = ""
    translation_ru = ""
    translation_en: list[tuple[str, str]] = []
    for tr in root.xpath("//table//tr"):
        cells = tr.xpath("./th|./td")
        if len(cells) != 2:
            continue
        label = clean_space(cells[0].text_content())
        cell = cells[1]
        value = clean_space(cell.text_content())
        if label.startswith("Текст"):
            node = cell.xpath(".//div[contains(@class,'with-spaces')]//div[contains(@class,'original-text')]")
            if not node:
                node = cell.xpath(".//div[contains(@class,'original-text')]")
            text = inner_text_with_breaks(node[0]) if node else value
        elif label.startswith("Русский перевод"):
            node = cell.xpath(".//div[contains(@class,'translated-text-wrapper')]")
            translation_ru = inner_text_with_breaks(node[0]) if node else value
        elif label.startswith("English translation"):
            node = cell.xpath(".//div[contains(@class,'translated-text-wrapper')]")
            translation_en.append((label, inner_text_with_breaks(node[0]) if node else value))
        elif label:
            fields[label] = value

    title = clean_space(root.xpath("//h1//text()")[0]) if root.xpath("//h1//text()") else row["number"]
    return {
        **row,
        "title": title,
        "fields": fields,
        "text": text,
        "translation_ru": translation_ru,
        "translations_en": translation_en,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def main() -> None:
    rows = parse_list()
    print(f"list rows: {len(rows)}")
    records: list[dict] = []
    errors = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(parse_card, row): row for row in rows}
        for i, fut in enumerate(as_completed(futs), 1):
            row = futs[fut]
            try:
                records.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                errors.append({"path": row["path"], "url": row["url"], "error": str(exc)})
            if i % 100 == 0:
                print(f"done {i}/{len(rows)}; errors {len(errors)}", flush=True)
    records.sort(key=lambda r: (r["path"].split("/")[0], r["path"]))
    out = RAW / "bld_cards.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    (RAW / "scrape_errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"records: {len(records)}; errors: {len(errors)}; out: {out}")
    if errors:
        print("first errors:", errors[:3])


if __name__ == "__main__":
    main()
