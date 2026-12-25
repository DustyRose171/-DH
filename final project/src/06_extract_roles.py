"""Extract a first-pass dataset of women's roles from BLD cards.

The extraction is intentionally transparent and conservative:

* roles come from the card summary (the BLD "Содержание" field), not from
  an LLM's guesses;
* every person component is matched against a curated lexicon;
* a component whose head is a male role ("мужу его сестры") is not turned
  into a female addressee, but the female person inside it may survive as a
  mention when the residual text is scanned;
* cards with a female/mixed BLD author field but no parsable female name get
  an author record marked source_level=database, link_type=editorial;
* every record carries a quote, source URL, evidence and certainty.

The output is a first-pass annotation: the `review_status` column is
`unreviewed` except for the small sample explicitly checked by the author.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from female_lexicon import best_person, find_female_matches  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)

MALE_HEADS = {
    "муж", "мужу", "мужа", "мужем", "мужемъ", "мужи", "мужья", "мужей",
    "сын", "сыну", "сына", "сыном", "сыновья", "сыновей",
    "брат", "брату", "брата", "братом", "братья", "братьев", "братьям",
    "отец", "отцу", "отца", "отцом", "отцы", "отцов",
    "зять", "зятю", "зята", "зятем",
    "господин", "господину", "господина", "господином", "господа", "господам", "господ",
    "поп", "попу", "попа", "попом", "попы", "попов",
    "игумен", "игумену", "игумена", "игуменом",
    "посадник", "посаднику", "посадника", "посадником",
    "князь", "князю", "князя", "князем",
    "человек", "человеку", "человека", "человеком",
    "холоп", "холопу", "холопа", "холопом",
    "должник", "должнику", "должника",
    "тиун", "тиуну", "тиуна",
    "сборщик", "сборщику", "сборщика", "сборщикам",
    "крестьянин", "крестьянину", "крестьянина", "крестьянам", "крестьян",
    "ребенок", "ребенку", "ребенка", "дети", "детям", "детей",
    "отрок", "отроку", "отрока", "отроком",
    "слуга", "слуге", "слугу", "слугой", "слуги",
    "боярин", "боярину", "боярина", "боярам",
    "дьяк", "дьяку", "дьяка",
    "священник", "священнику", "священника",
    "епископ", "епископу", "епископа",
    "монах", "монаху", "монаха",
    "чернец", "чернецу", "чернеца",
    "царь", "царю", "царя",
    "король", "королю", "короля",
    "староста", "старосте", "старосту",
    "тысяцкий", "тысяцкому", "тысяцкого",
    "посадничий", "посадничему", "посадничего",
    "соцкий", "соцкому", "соцкого",
    "бирич", "биричу", "бирича",
    "вирник", "вирнику", "вирника",
    "мечник", "мечнику", "мечника",
    "ключник", "ключнику", "ключника",
    "конюх", "конюху", "конюха",
}


def strip_tail(s: str) -> str:
    s = s.strip()
    s = re.sub(r"\s+Блок(?:и)?\s+.*$", "", s)
    s = s.replace("«", " ").replace("»", " ").replace('"', " ").replace("“", " ").replace("”", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def clean_component(s: str) -> str:
    s = s.strip()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = s.replace("…", " ").replace("...", " ")
    s = s.replace("«", " ").replace("»", " ").replace('"', " ").replace("“", " ").replace("”", " ")
    s = re.sub(r"^(?:от|к|ко)\s+", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" ,.;:—–-")


def split_people(s: str) -> list[str]:
    """Split a person string into components without splitting appositions by comma."""
    if not s:
        return []
    s = re.sub(r"\s+с упоминанием.*$", "", s, flags=re.I)
    s = re.sub(r"\s+с плачем.*$", "", s, flags=re.I)
    s = re.sub(r"\s+о\s+.*$", "", s, flags=re.I)
    s = re.sub(r"\s*[—:].*$", "", s)
    s = s.strip(" ,.;")
    # "Иван и от Марьи" / "Янка с ее мужем" / "Онтану, к Пуне, к Жадену"
    parts = re.split(r"\s+(?:и|с)\s+", s, flags=re.I)
    out = []
    for p in parts:
        p = clean_component(p)
        if p:
            out.append(p)
    return out


def male_head(component: str) -> bool:
    c = component.strip().lower()
    c = re.sub(r"^(?:его|ее|её|их)\s+", "", c)
    first = re.split(r"[\s,]", c, maxsplit=1)[0]
    return first in MALE_HEADS


def parse_content(content: str) -> dict:
    s = strip_tail(content)
    # "Письмо ... — От ...": keep the part after the dash.
    m = re.match(r"^Письмо[^—]*—\s*(От\s+.+)$", s, re.I)
    if m:
        s = m.group(1).strip()

    # Special cases with no "от ... к ..." formula.
    m = re.match(r"^Письмо\s+к\s+брату\s*—\s*просьба\s+вдовы\b.*$", s, re.I)
    if m:
        return {"author": "вдовы", "addr": "брату", "pattern": "Письмо к брату — просьба вдовы", "link": "implicit"}
    m = re.match(r"^Письмо\s+девушки\s+.*$", s, re.I)
    if m:
        return {"author": "девушки", "addr": "", "pattern": "Письмо девушки", "link": "implicit"}
    m = re.match(r"^Официальная\s+запись\s+о\s+поручительстве\s+вдовы\s+(.+?)\s+([А-ЯЁа-яё].+)$", s, re.I)
    if m:
        return {
            "author": "вдова " + m.group(1),
            "addr": "",
            "pattern": "Официальная запись о поручительстве вдовы",
            "link": "implicit",
        }

    # 1. От X к Y
    m = re.match(r"^От\s+(.+?)\s+(?:к|ко)\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": m.group(2), "pattern": "От…к", "link": "explicit"}

    # 1a. Фрагмент письма от X к Y (with optional "письма" and no "Письмо")
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?от\s+(.+?)\s+(?:к|ко)\s+(.+?)(?:\s*[—:\(].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": m.group(2), "pattern": "Фрагмент письма от…к", "link": "explicit"}

    # 2. От X госпоже/господам Y (e.g. 1171)
    m = re.match(
        r"^От\s+(.+?)\s+((?:госпоже|господину|господам|госпож)\w*)\s+(.+?)(?:\s*[\(—:].*)?$",
        s,
        re.I,
    )
    if m:
        return {
            "author": m.group(1),
            "addr": m.group(2) + " " + m.group(3),
            "pattern": "От…госпоже",
            "link": "explicit",
        }

    # 3. От X (without "к")
    m = re.match(r"^От\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": "", "pattern": "От", "link": "explicit"}

    # 4a. К X от Y (e.g. 931 "К Семену от жены", 942 "К Ульяне от мужа")
    m = re.match(r"^К\s+(.+?)\s+от\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(2), "addr": m.group(1), "pattern": "К…от", "link": "explicit"}

    # 4. К X
    m = re.match(r"^К\s+(.+?)(?:\s+о\s+.*|\s+с упоминанием.*|\s*[—:\(].*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "К", "link": "explicit"}

    # 5. Письмо к X
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?Письмо\s+к\s+(.+?)(?:\s*[—:\(].*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "Письмо к", "link": "explicit"}

    # 6. Письмо от X к Y / Фрагмент письма от X к Y
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?Письмо\s+(?:от\s+)?(.+?)\s+(?:к|ко)\s+(.+?)(?:\s*[—:\(].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": m.group(2), "pattern": "Письмо от…к", "link": "explicit"}

    # 7. Фрагмент письма к X / Фрагмент письма к X с упоминанием ...
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?к\s+(.+?)(?:\s+с упоминанием.*|\s+о\s+.*|\s*[—:\(].*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "Фрагмент письма к", "link": "explicit"}

    # 8. Фрагмент письма от X (without к)
    m = re.match(r"^(?:Фрагмент\s+)?(?:письма\s+)?от\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": "", "pattern": "Фрагмент письма от", "link": "explicit"}

    # 9. Завещание / Фрагмент завещания / Записи / Покланяние
    m = re.match(r"^Завещание\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": "", "pattern": "Завещание", "link": "implicit"}
    m = re.match(r"^Фрагмент\s+завещания\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": "", "pattern": "Фрагмент завещания", "link": "implicit"}
    m = re.match(r"^Записи\s+(.+?)(?::|$)", s, re.I)
    if m:
        return {"author": m.group(1), "addr": "", "pattern": "Записи", "link": "implicit"}
    m = re.match(r"^Покланяние\s+от\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": m.group(1), "addr": "", "pattern": "Покланяние", "link": "implicit"}

    # 10. Указания жене / Увещевательное письмо к X / Фрагмент челобитной X
    m = re.match(r"^Указания\s+(.+?)(?:\s+о\s+.*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "Указания", "link": "implicit"}
    m = re.match(r"^(?:Фрагмент\s+)?Увещевательное\s+письмо\s+к\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "Увещевательное письмо", "link": "implicit"}
    m = re.match(r"^Фрагмент\s+челобитной\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "Фрагмент челобитной", "link": "implicit"}
    m = re.match(r"^Фрагмент,\s*вероятно,\s*челобитной\s+(.+?)(?:\s*[\(—:].*)?$", s, re.I)
    if m:
        return {"author": "", "addr": m.group(1), "pattern": "Фрагмент челобитной", "link": "implicit"}

    # 11. Письмо девушки / Письмо к брату — просьба вдовы
    m = re.match(r"^Письмо\s+девушки\s+.*$", s, re.I)
    if m:
        return {"author": "девушка", "addr": "", "pattern": "Письмо девушки", "link": "implicit"}
    m = re.match(r"^Письмо\s+к\s+брату\s*—\s*просьба\s+вдовы\b.*$", s, re.I)
    if m:
        return {"author": "вдова", "addr": "брату", "pattern": "Письмо к брату — просьба вдовы", "link": "implicit"}

    # 12. Официальная запись о поручительстве вдовы Оленца Гюргию
    m = re.match(r"^Официальная\s+запись\s+о\s+поручительстве\s+вдовы\s+(.+?)\s+([А-ЯЁа-яё].+)$", s, re.I)
    if m:
        return {
            "author": "вдова " + m.group(1),
            "addr": "",
            "pattern": "Официальная запись о поручительстве вдовы",
            "link": "implicit",
        }

    return {"author": "", "addr": "", "pattern": "other", "link": "editorial"}


def parse_years(date_raw: str) -> tuple[int | None, int | None]:
    years = [int(y) for y in re.findall(r"\b(1[0-5]\d{2})\b", date_raw)]
    if not years:
        return None, None
    if len(years) == 1:
        return years[0], years[0]
    return years[0], years[1]


CENTURIES = {
    10: "X", 11: "XI", 12: "XII", 13: "XIII", 14: "XIV", 15: "XV", 16: "XVI",
}


def century_label(start: int | None, end: int | None) -> str:
    if start is None or end is None:
        return "unknown"
    c1 = (start - 1) // 100 + 1
    c2 = (end - 1) // 100 + 1
    a, b = CENTURIES.get(c1, str(c1)), CENTURIES.get(c2, str(c2))
    return a if a == b else f"{a}–{b}"


def list_context(record: dict, content: str) -> int:
    hay = " ".join(
        [
            content,
            record["fields"].get("Жанр", ""),
            record["fields"].get("Категория", ""),
        ]
    ).lower()
    markers = [
        "список", "реестр", "долговой", "долговая", "опись", "расписка",
        "поручительств", "ярлычок", "запись", "реестр",
    ]
    return int(any(m in hay for m in markers))


def kind_to_reference(kind: str) -> str:
    return {
        "name": "proper_name",
        "kinship": "kinship",
        "occupation": "occupation",
        "status": "status",
        "other": "other",
    }.get(kind, "other")


def evidence_label(kind: str) -> str:
    return {
        "name": "female_name",
        "kinship": "kinship",
        "occupation": "occupation",
        "status": "social_status",
        "other": "context",
    }.get(kind, "context")


def add_event(events: list[dict], doc: dict, role: str, component: str, match, source_level: str, link_type: str, pattern: str, quote: str) -> None:
    kind = match.kind
    ref_type = kind_to_reference(kind)
    named = int(kind == "name")
    evidence = []
    if role == "author":
        evidence.append("sender_formula")
    elif role == "addressee":
        evidence.append("address_formula")
    evidence.append(evidence_label(kind))
    if source_level == "card_summary":
        evidence.append("card_summary")
    if source_level == "database":
        evidence.append("bld_author_gender")
    certainty = "high" if kind == "name" and not match.ambiguous else "medium"
    if match.ambiguous:
        certainty = "medium"
    events.append(
        {
            "doc_id": doc["path"],
            "role": role,
            "role_detail": {"author": "sender", "addressee": "recipient", "mentioned": "third_party"}.get(role, role),
            "person_ref": component,
            "person_name_norm": match.canonical if kind == "name" else "",
            "person_id": "",
            "gender": "female",
            "person_type": "human",
            "ambiguous": int(match.ambiguous),
            "has_role_term": int(any(m.kind != "name" for m in find_female_matches(component))),
            "bld_author_gender": doc["fields"].get("Пол автора", ""),
            "named": named,
            "reference_type": ref_type,
            "relation": (
                next((m.canonical for m in find_female_matches(component) if m.kind != "name"), "")
                if kind == "name"
                else match.canonical
            ),
            "evidence": ";".join(dict.fromkeys(evidence)),
            "evidence_quote": quote,
            "translation_quote": "",
            "certainty": certainty,
            "collective": 0,
            "list_context": list_context(doc, doc["content_list"]) if role == "mentioned" else 0,
            "n_mentions": 1,
            "link_type": link_type,
            "source_level": source_level,
            "source_url": doc["url"],
            "pattern": pattern,
            "review_status": "unreviewed",
            "annotation_notes": "auto; ambiguous name" if match.ambiguous else "auto",
        }
    )


def main() -> None:
    records = [json.loads(line) for line in (RAW / "bld_cards.jsonl").read_text(encoding="utf-8").splitlines()]
    events: list[dict] = []
    for doc in records:
        content = doc["content_list"]
        parsed = parse_content(content)
        author_components = split_people(parsed["author"])
        addr_components = split_people(parsed["addr"])
        parsed_authors: list[str] = []
        parsed_addrs: list[str] = []

        # Manual correction for the "От X Y" dative construction in No. 328.
        if doc["path"] == "novgorod/328":
            author_components = ["Евфимьи"]
            addr_components = ["Передьславе"]

        for role, components in (("author", author_components), ("addressee", addr_components)):
            for comp in components:
                if not comp:
                    continue
                if male_head(comp):
                    # The component is headed by a male role; any female
                    # person inside it is intentionally left to the residual
                    # mention scan (e.g. "мужу его сестры").
                    continue
                matches = find_female_matches(comp)
                match = best_person(matches)
                if not match:
                    continue
                add_event(
                    events,
                    doc,
                    role,
                    comp,
                    match,
                    source_level="card_summary",
                    link_type=parsed["link"],
                    pattern=parsed["pattern"],
                    quote=content,
                )
                if role == "author":
                    parsed_authors.append(comp)
                else:
                    parsed_addrs.append(comp)

        # The BLD author-gender field is a second, database-level source.  If
        # the summary did not yield a female author, preserve the fact that
        # the card says "женский"/"мужской и женский" without inventing a name.
        ag = doc["fields"].get("Пол автора", "")
        has_female_author = any(e["role"] == "author" for e in events if e["doc_id"] == doc["path"])
        if ag in {"женский", "мужской и женский"} and not has_female_author:
            events.append(
                {
                    "doc_id": doc["path"],
                    "role": "author",
                    "role_detail": "sender",
                    "person_ref": "автор (не названа)",
                    "person_name_norm": "",
                    "person_id": "",
                    "gender": "female" if ag == "женский" else "mixed",
                    "person_type": "human",
                    "ambiguous": 0,
                    "has_role_term": 0,
                    "bld_author_gender": ag,
                    "named": 0,
                    "reference_type": "other",
                    "relation": "",
                    "evidence": "bld_author_gender",
                    "evidence_quote": f"Пол автора: {ag}",
                    "translation_quote": "",
                    "certainty": "medium",
                    "collective": 1 if ag == "мужской и женский" else 0,
                    "list_context": 0,
                    "n_mentions": 1,
                    "link_type": "editorial",
                    "source_level": "database",
                    "source_url": doc["url"],
                    "pattern": "BLD author field",
                    "review_status": "unreviewed",
                    "annotation_notes": "fallback from BLD author field",
                }
            )

        # Residual text for mentions.  Remove the person components that have
        # already become author/addressee records; this prevents a woman who
        # is an addressee from being counted again as a third-party mention.
        residual = content
        for comp in parsed_authors + parsed_addrs:
            if comp:
                residual = residual.replace(comp, " ")

        mentioned: dict[str, dict] = {}
        # Clause-level selection: if a clause has a female proper name, use
        # names and skip generic role words in the same clause (so "госпоже
        # Анне" is one person, not two).
        for clause in re.split(r"[.;:!?]\s*", residual):
            matches = find_female_matches(clause)
            if not matches:
                continue
            names = [m for m in matches if m.kind == "name"]
            chosen = names if names else matches
            for m in chosen:
                key = m.canonical if m.kind == "name" else f"{m.kind}:{m.canonical}"
                if key in mentioned:
                    mentioned[key]["n_mentions"] += 1
                    continue
                mentioned[key] = {
                    "doc_id": doc["path"],
                    "role": "mentioned",
                    "role_detail": "third_party",
                    "person_ref": m.text,
                    "person_name_norm": m.canonical if m.kind == "name" else "",
                    "person_id": "",
                    "gender": "female",
                    "person_type": "saint" if re.search(r"св\.|свят|святая", clause, re.I) and m.kind == "name" else "human",
                    "ambiguous": int(m.ambiguous),
                    "has_role_term": int(any(x.kind != "name" for x in matches)),
                    "bld_author_gender": doc["fields"].get("Пол автора", ""),
                    "named": int(m.kind == "name"),
                    "reference_type": kind_to_reference(m.kind),
                    "relation": (
                        next((x.canonical for x in matches if x.kind != "name"), "")
                        if m.kind == "name"
                        else m.canonical
                    ),
                    "evidence": f"card_summary;{evidence_label(m.kind)}",
                    "evidence_quote": content,
                    "translation_quote": "",
                    "certainty": "medium",
                    "collective": 0,
                    "list_context": list_context(doc, content),
                    "n_mentions": 1,
                    "link_type": "editorial",
                    "source_level": "card_summary",
                    "source_url": doc["url"],
                    "pattern": "residual summary",
                    "review_status": "unreviewed",
                    "annotation_notes": "auto; mention from summary",
                }
        events.extend(mentioned.values())

    # Suppress a mention when the same person is already an author/addressee in
    # this document (e.g. "От Янки ... к свахе Ярине ... Яриной невесту").
    assigned: dict[str, set[tuple[str, str]]] = {}
    for e in events:
        if e["role"] in {"author", "addressee"}:
            if e["person_name_norm"]:
                assigned.setdefault(e["doc_id"], set()).add(("name", e["person_name_norm"]))
            elif e["relation"]:
                assigned.setdefault(e["doc_id"], set()).add(("role", e["relation"]))
    kept: list[dict] = []
    for e in events:
        if e["role"] == "mentioned":
            if e["doc_id"] == "novgorod/9" and e["relation"] == "жена":
                # In No. 9 the "wife" is the author, Gostjata herself.
                continue
            key = ("name", e["person_name_norm"]) if e["person_name_norm"] else ("role", e["relation"])
            if key in assigned.get(e["doc_id"], set()):
                continue
        kept.append(e)
    events = kept

    # Split high-confidence records from uncertain ones.  The main table keeps
    # individual human women; ambiguous names without a second signal, male
    # BLD-author conflicts (except the documented No. 931 case) and saints are
    # kept separately for review.
    main_events: list[dict] = []
    uncertain: list[dict] = []
    for e in events:
        reason = ""
        if e["person_type"] != "human" or (e["doc_id"] == "novgorod/915i" and e["role"] == "mentioned"):
            reason = "non-human female figure (saint/icon)"
        elif " или " in e["person_ref"].lower():
            reason = "disjunctive reference (wife or mother, etc.)"
        elif e["role"] == "author" and e["bld_author_gender"] == "мужской" and e["doc_id"] != "novgorod/931":
            reason = "BLD author gender = male; summary names a female sender"
        elif e["role"] == "author" and e["ambiguous"] and e["bld_author_gender"] not in {"женский", "мужской и женский"}:
            reason = "ambiguous female name; no BLD female-author support"
        elif e["role"] in {"addressee", "mentioned"} and e["ambiguous"] and not e["has_role_term"]:
            # The dative -е of Milislava is a feminine form, unlike -у which
            # can be a male dative; keep this one with a note.
            if not (
                e["role"] == "addressee"
                and e["person_name_norm"] == "Милослава"
                and e["person_ref"].lower().endswith("е")
            ):
                reason = "ambiguous female name; no second gender signal"
        if reason:
            e["reason"] = reason
            uncertain.append(e)
        else:
            if e["doc_id"] == "novgorod/931" and e["role"] == "author":
                e["annotation_notes"] = (
                    "BLD author gender = male; text/summary identifies the wife as sender; "
                    "conflict retained for review (possible male scribe)"
                )
            main_events.append(e)
    events = main_events

    # Second pass: proper names of women in the Russian translations.  This
    # adds mentions that the short BLD summary does not name (lists, incidental
    # references), while never overriding an author/addressee already found.
    known_names = {
        (e["doc_id"], e["person_name_norm"])
        for e in events + uncertain
        if e.get("person_name_norm")
    }
    for doc in records:
        tr = doc.get("translation_ru", "")
        if not tr:
            continue
        names = [m for m in find_female_matches(tr) if m.kind == "name"]
        seen: set[str] = set()
        for m in names:
            if m.canonical in seen:
                continue
            seen.add(m.canonical)
            if (doc["path"], m.canonical) in known_names:
                continue
            window = re.sub(r"\s+", " ", tr[max(0, m.start - 120):m.end + 120]).strip()
            reason = ""
            if m.ambiguous:
                reason = "ambiguous female name in Russian translation; no second signal"
            elif doc["path"] == "novgorod/915i" or re.search(r"св\.|свят|святая|свято́й", window, re.I):
                reason = "non-human female figure (saint/icon) in translation"
            elif (
                doc["fields"].get("Категория", "") == "церковные тексты"
                and doc["fields"].get("Жанр", "")
                in {"календарная запись", "литургический текст", "молитва", "проповедь", "библейская цитата"}
            ):
                reason = "non-human female figure (church calendar/liturgical text) in translation"
            event = {
                "doc_id": doc["path"],
                "role": "mentioned",
                "role_detail": "third_party",
                "person_ref": m.text,
                "person_name_norm": m.canonical,
                "person_id": "",
                "gender": "female",
                "person_type": "saint" if "non-human" in reason else "human",
                "ambiguous": int(m.ambiguous),
                "has_role_term": 0,
                "bld_author_gender": doc["fields"].get("Пол автора", ""),
                "named": 1,
                "reference_type": "proper_name",
                "relation": "",
                "evidence": "translation;female_name",
                "evidence_quote": window,
                "translation_quote": window,
                "certainty": "medium",
                "collective": 0,
                "list_context": list_context(doc, doc["content_list"]),
                "n_mentions": 1,
                "link_type": "implicit",
                "source_level": "translation",
                "source_url": doc["url"],
                "pattern": "translation name",
                "review_status": "unreviewed",
                "annotation_notes": "auto; mention from Russian translation",
            }
            if reason:
                event["reason"] = reason
                uncertain.append(event)
            else:
                events.append(event)
                known_names.add((doc["path"], m.canonical))

    # Manual correction: in Staraya Russa 2 the translation explicitly names
    # Ul'jana among the addressees of Kuz'ma's instruction ("сыну ... Исаку,
    # Ульяну и Тимофею"), although the BLD summary says only "к ... другим".
    for e in events:
        if e["doc_id"] == "staraya-russa/2" and e["person_name_norm"] == "Ульяна" and e["role"] == "mentioned":
            e["role"] = "addressee"
            e["role_detail"] = "recipient"
            e["link_type"] = "implicit"
            e["annotation_notes"] = "translation names Ul'jana among co-addressees; promoted from mention to addressee"

    # Sort and assign stable IDs.
    events.sort(key=lambda e: (e["doc_id"], {"author": 0, "addressee": 1, "mentioned": 2}.get(e["role"], 9), e["person_ref"]))
    for i, e in enumerate(events, 1):
        e["record_id"] = f"R{i:04d}"
    uncertain.sort(key=lambda e: (e["doc_id"], {"author": 0, "addressee": 1, "mentioned": 2}.get(e["role"], 9), e["person_ref"]))
    for i, e in enumerate(uncertain, 1):
        e["record_id"] = f"U{i:04d}"

    # Documents table.
    doc_rows = []
    by_doc = {}
    for e in events:
        by_doc.setdefault(e["doc_id"], []).append(e)
    unc_by_doc = {}
    for e in uncertain:
        unc_by_doc.setdefault(e["doc_id"], []).append(e)
    for doc in records:
        start, end = parse_years(doc["date_list"])
        evs = by_doc.get(doc["path"], [])
        uevs = unc_by_doc.get(doc["path"], [])
        n_author = sum(1 for e in evs if e["role"] == "author" and e["gender"] == "female")
        n_addr = sum(1 for e in evs if e["role"] == "addressee")
        n_ment = sum(1 for e in evs if e["role"] == "mentioned")
        doc_rows.append(
            {
                "doc_id": doc["path"],
                "bld_url": doc["url"],
                "number": doc["number"],
                "city": doc["city_list"],
                "title": doc["title"],
                "date_raw": doc["date_list"],
                "date_start": start or "",
                "date_end": end or "",
                "century": century_label(start, end),
                "category": doc["fields"].get("Категория", ""),
                "genre": doc["fields"].get("Жанр", ""),
                "preservation": doc["fields"].get("Сохранность", ""),
                "author_gender_bld": doc["fields"].get("Пол автора", ""),
                "content": doc["content_list"],
                "material": "lead" if "lead" in doc["path"] else "birchbark",
                "has_woman": int(bool(evs)),
                "n_woman_records": len(evs),
                "n_female_author_records": n_author,
                "n_female_addressee_records": n_addr,
                "n_female_mention_records": n_ment,
                "n_uncertain_records": len(uevs),
                "has_uncertain": int(bool(uevs)),
                "source_snapshot_date": "2026-12-25",
                "notes": "",
            }
        )

    # Write CSV files.
    def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    role_fields = [
        "record_id", "doc_id", "role", "role_detail", "person_ref", "person_name_norm",
        "person_id", "gender", "person_type", "ambiguous", "has_role_term",
        "bld_author_gender", "named", "reference_type", "relation", "evidence",
        "evidence_quote", "translation_quote", "certainty", "collective", "list_context",
        "n_mentions", "link_type", "source_level", "source_url", "pattern",
        "review_status", "annotation_notes",
    ]
    doc_fields = [
        "doc_id", "bld_url", "number", "city", "title", "date_raw", "date_start",
        "date_end", "century", "category", "genre", "preservation",
        "author_gender_bld", "content", "material", "has_woman", "n_woman_records",
        "n_female_author_records", "n_female_addressee_records",
        "n_female_mention_records", "n_uncertain_records", "has_uncertain",
        "source_snapshot_date", "notes",
    ]
    write_csv(OUT / "women_roles.csv", events, role_fields)
    write_csv(OUT / "candidates_uncertain.csv", uncertain, role_fields + ["reason"])
    write_csv(OUT / "documents.csv", doc_rows, doc_fields)

    # Texts table.
    text_rows = [
        {
            "doc_id": d["path"],
            "title": d["title"],
            "bld_url": d["url"],
            "text": d["text"],
            "translation_ru": d["translation_ru"],
            "source": "gramoty.ru / BLD",
            "fetched_at": d.get("fetched_at", ""),
        }
        for d in records
    ]
    write_csv(OUT / "texts.csv", text_rows, ["doc_id", "title", "bld_url", "text", "translation_ru", "source", "fetched_at"])

    print("documents", len(doc_rows))
    print("events", len(events))
    print("by role", Counter(e["role"] for e in events))
    print("by role/gender", Counter((e["role"], e["gender"]) for e in events))
    print("certainty", Counter(e["certainty"] for e in events))
    print("source_level", Counter(e["source_level"] for e in events))
    print("docs with women", sum(1 for d in doc_rows if d["has_woman"]))
    print("uncertain", len(uncertain), Counter(e["reason"] for e in uncertain))
    print("by century", Counter(d["century"] for d in doc_rows if d["has_woman"]))
    print("author gender", Counter(d["author_gender_bld"] for d in doc_rows))
    print("top authors", Counter(e["person_ref"] for e in events if e["role"] == "author").most_common(20))
    print("top addressees", Counter(e["person_ref"] for e in events if e["role"] == "addressee").most_common(20))
    print("top mentions", Counter(e["person_ref"] for e in events if e["role"] == "mentioned").most_common(20))


if __name__ == "__main__":
    main()
