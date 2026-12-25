import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
docs = pd.read_csv(ROOT / "data/documents.csv", dtype=str, keep_default_na=False)
roles = pd.read_csv(ROOT / "data/women_roles.csv", dtype=str, keep_default_na=False)
rej = pd.read_csv(ROOT / "data/candidates_rejected.csv", dtype=str, keep_default_na=False)
texts = pd.read_csv(ROOT / "data/texts.csv", dtype=str, keep_default_na=False)

lines = []
def p(*args):
    s = " ".join(str(a) for a in args)
    print(s)
    lines.append(s)

p("=== STRUCTURE ===")
p("docs", len(docs), "unique number+city", docs[["Номер грамоты", "Город находки"]].drop_duplicates().shape[0])
p("texts", len(texts), "unique number+city", texts[["Номер грамоты", "Город находки"]].drop_duplicates().shape[0])
p("roles", len(roles), "unique ID", roles["ID записи"].nunique())
p("rejected", len(rej), "unique ID", rej["ID записи"].nunique())
p("documents with women", int((docs["Есть женщина"] == "да").sum()))
p("sum women records", int(pd.to_numeric(docs["Число женских записей"]).sum()))
p("sum question records", int(pd.to_numeric(docs["Число записей под вопросом"]).sum()))
p("sum rejected records", int(pd.to_numeric(docs["Число отклонённых записей"]).sum()))
p("documents with author field female/mixed", int(docs["Пол автора по BLD"].isin(["женский", "мужской и женский"]).sum()))
p("female/mixed field docs lacking author record", int(((docs["Пол автора по BLD"].isin(["женский", "мужской и женский"])) & (pd.to_numeric(docs["Число записей автор"]) == 0)).sum()))
p("role counts", roles["Роль"].value_counts().to_dict())
p("author events", int((roles["Роль"] == "автор").sum()))
p("addressee events", int((roles["Роль"] == "адресат").sum()))
p("mention events", int((roles["Роль"] == "упоминание").sum()))
p("documents with female author record", int((pd.to_numeric(docs["Число записей автор"]) > 0).sum()))
p("documents with women but no female author", int(((docs["Есть женщина"] == "да") & (pd.to_numeric(docs["Число записей автор"]) == 0)).sum()))
p("documents with women but no female author, %", round(((docs["Есть женщина"] == "да") & (pd.to_numeric(docs["Число записей автор"]) == 0)).sum() / (docs["Есть женщина"] == "да").sum() * 100, 1))
p("documents with question", int((docs["Есть записи под вопросом"] == "да").sum()))
p("documents with women and question", int(((docs["Есть женщина"] == "да") & (docs["Есть записи под вопросом"] == "да")).sum()))
p("documents with rejected", int((docs["Есть отклонённые"] == "да").sum()))
p("author gender distribution", docs["Пол автора по BLD"].replace("", "не указан").value_counts().to_dict())
p("material", docs["Материал"].value_counts().to_dict())
p("empty date_start", int((docs["Дата начала"] == "").sum()))
p("empty text", int((texts["Текст"] == "").sum()))
p("empty translation", int((texts["Перевод"] == "").sum()))

p("\n=== CONSISTENCY ===")
p("has woman != (women records>0)", int(((docs["Есть женщина"] == "да") != (pd.to_numeric(docs["Число женских записей"]) > 0)).sum()))
p("role missing number", int((roles["Номер грамоты"] == "").sum()))
p("role missing city", int((roles["Город находки"] == "").sum()))
p("role missing source_url", int((roles["Ссылка на карточку"] == "").sum()))
p("role missing basis", int((roles["Основание атрибуции"] == "").sum()))
p("role missing quote", int((roles["Цитата-основание"] == "").sum()))
p("role missing named form", int((roles["Как названа (словоформа)"] == "").sum()))
p("role missing certainty", int((roles["Уверенность в атрибуции"] == "").sum()))
p("role missing link type", int((roles["Характер связи"] == "").sum()))
p("role missing role", int((roles["Роль"] == "").sum()))
p("duplicate exact (number, city, role, named form)", int(roles.duplicated(["Номер грамоты", "Город находки", "Роль", "Как названа (словоформа)"]).sum()))
p("record IDs duplicated", int(roles["ID записи"].duplicated().sum()))
p("rejected IDs duplicated", int(rej["ID записи"].duplicated().sum()))

p("\n=== DECISIONS ===")
p("question in main", int((roles["Под вопросом"] == "?").sum()))
p("rejected decisions", rej["Решение"].value_counts().to_dict())
p("author field male but female author", roles[(roles["Роль"] == "автор") & (roles["Пол автора по BLD"] == "мужской")][["Номер грамоты", "Город находки"]].to_dict("records"))
p("author field female/mixed docs without author", docs[(docs["Пол автора по BLD"].isin(["женский", "мужской и женский"])) & (pd.to_numeric(docs["Число записей автор"]) == 0)][["Номер грамоты", "Город находки"]].to_dict("records"))
p("documents with author records > 1", docs[pd.to_numeric(docs["Число записей автор"]) > 1][["Номер грамоты", "Город находки", "Число записей автор"]].to_dict("records"))

p("\n=== SOURCES ===")
def source_label(value: str) -> str:
    if "сводка BLD" in value:
        return "сводка BLD"
    if "русский перевод" in value:
        return "русский перевод"
    if "поле «Пол автора» BLD" in value:
        return "поле «Пол автора» BLD"
    return "другое"
roles["source_label"] = roles["Основание атрибуции"].map(source_label)
roles["named"] = roles["По имени"].eq("да").astype(int)
p("source labels", roles["source_label"].value_counts().to_dict())
p("certainty", roles["Уверенность в атрибуции"].value_counts().to_dict())
p("link type", roles["Характер связи"].value_counts().to_dict())
p("named by role", roles.groupby("Роль")["named"].apply(lambda s: s.sum()).to_dict())
p("rejected reasons", rej["Причина"].value_counts().to_dict())

p("\n=== FILES ===")
p("raw cards", sum(1 for _ in (ROOT / "data/raw/bld_cards.jsonl").open(encoding="utf-8")))
p("html files", len(list((ROOT / "data/raw/cards").glob("*.html"))))
p("docs csv bytes", (ROOT / "data/documents.csv").stat().st_size)
p("roles csv bytes", (ROOT / "data/women_roles.csv").stat().st_size)

(ROOT / "analysis").mkdir(exist_ok=True)
(ROOT / "analysis/validation_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
