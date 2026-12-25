"""Simplify the primary tables, merge audit candidates into rejected, and sort by city/number."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / name, dtype=str, keep_default_na=False)


def short_number(value: str) -> str:
    s = str(value).strip()
    s = re.sub(r"^Грамота\s*№\s*", "", s)
    s = re.sub(r"\s*предварительная публикация\s*$", "", s)
    return s.strip()


def number_key(value: str):
    m = re.search(r"\d+", str(value))
    return (int(m.group()) if m else 10**9, str(value))


def short_quote(value: str, limit: int = 160) -> str:
    """Shorten a citation to the first suitable sentence or to a word boundary."""
    s = str(value).strip()
    if len(s) <= limit:
        return s
    for m in re.finditer(r"[.!?…](?:\s|$)", s):
        end = m.end()
        if end > 60 and end <= limit:
            return s[:end].strip()
        if end > limit:
            break
    cut = s[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    cut = cut.rstrip(" ,;:—–-")
    return cut + "…"


BASIS = {
    "сводка": "сводка BLD",
    "перевод": "русский перевод",
    "база": "база BLD",
    "женское_имя": "женское имя",
    "родство": "родство",
    "зачин_отправителя": "формула отправителя («от …»)",
    "обращение_к_адресату": "обращение к адресату",
    "социальный_статус": "социальный статус",
    "статус": "статус",
    "профессия": "профессия",
    "женская_форма": "женская форма",
    "синтаксическая_роль": "синтаксическая роль",
    "местоимение": "местоимение",
    "самоименование": "самоименование",
    "контекст": "контекст",
    "комментарий": "комментарий",
    "пол_автора_BLD": "поле «Пол автора» BLD",
    "сводка BLD": "сводка BLD",
    "русский перевод": "русский перевод",
    "база BLD": "база BLD",
}


def humanize_basis(value: str) -> str:
    if not value:
        return ""
    parts = [p.strip() for p in str(value).split(";") if p.strip()]
    return "; ".join(BASIS.get(p, p) for p in parts)


def short_reason(row: pd.Series) -> str:
    decision = row.get("решение", row.get("decision", ""))
    name = row.get("имя", row.get("person_name_norm", ""))
    if decision == "мужчина" or decision == "man":
        return "мужчина (зять)" if name == "Мартуша" else "мужчина"
    if decision == "святая" or decision == "saint":
        return "святая"
    if decision == "не решено" or decision == "unresolved":
        return "не решено"
    if decision == "не имя" or decision == "not_name":
        return "слово, не имя"
    if decision == "убрано" or decision == "removed":
        if name == "Стеша":
            return "убрано: «жена Станиши» (муж. имя), возможна связь с №630"
        return "убрано (имя непонятно)"
    return ""


def add_main_row(
    template: pd.Series,
    record_id: str,
    person_ref: str,
    name: str,
    named: bool,
    relation: str,
    ref_type: str,
    question: str,
    quote: str,
    basis: str,
    source: str,
    link: str,
    in_list: bool,
    notes: str,
) -> pd.Series:
    row = template.copy()
    row["id_записи"] = record_id
    row["роль"] = "упоминание"
    row["кто_названа"] = person_ref
    row["имя"] = name
    row["по_имени"] = "да" if named else "нет"
    row["родство_или_роль"] = relation
    row["тип_обозначения"] = ref_type
    row["пол"] = "женский"
    row["уверенность"] = "средняя"
    row["вопрос"] = question
    row["тип_лица"] = "человек"
    row["цитата"] = quote
    row["основание"] = basis
    row["источник"] = source
    row["тип_связи"] = link
    row["спорное_имя"] = "да" if question == "да" and named else "нет"
    row["есть_термин_родства"] = "да" if ref_type == "родство" else "нет"
    row["коллектив"] = "нет"
    row["в_списке"] = "да" if in_list else "нет"
    row["число_упоминаний"] = "1"
    row["статус_проверки"] = "проверено"
    row["примечания"] = notes
    row["шаблон"] = "translation name" if name else "translation"
    row["id_человека"] = ""
    row["цитата_перевода"] = quote
    return row


main = read("women_roles.csv")
docs = read("documents.csv")
texts = read("texts.csv")
unc = read("candidates_uncertain.csv")
rej = read("candidates_rejected.csv")

# ---------------------------------------------------------------- remove Steša from main; keep her in rejected with hypothesis
mask_ru = (main["грамота"] == "novgorod/1091") & (main["кто_названа"] == "Стеша")
stesha_ru = main[mask_ru].copy()
main = main[~mask_ru].copy()

# ---------------------------------------------------------------- merge audit candidates with rejected and add Steša
rejected_all = pd.concat([unc, rej], ignore_index=True)

if not stesha_ru.empty:
    row = stesha_ru.iloc[0].copy()
    row["id_записи"] = "X0003"
    row["решение"] = "убрано"
    row["вопрос"] = "да"
    row["включать_в_счёт"] = "нет"
    rejected_all = pd.concat([rejected_all, row.to_frame().T], ignore_index=True)

# ---------------------------------------------------------------- move four erroneous records to rejected
remove_map = {
    "R0164": "мужчина",
    "R0078": "мужчина",
    "R0110": "святая",
    "R0111": "святая",
}
to_reject = main[main["id_записи"].isin(remove_map)].copy()
if not to_reject.empty:
    to_reject["решение"] = to_reject["id_записи"].map(remove_map)
    to_reject["вопрос"] = "нет"
    to_reject["включать_в_счёт"] = "нет"
    to_reject.loc[to_reject["id_записи"].isin(["R0110", "R0111"]), "тип_лица"] = "святая"
    rejected_all = pd.concat([rejected_all, to_reject], ignore_index=True)
    main = main[~main["id_записи"].isin(remove_map)].copy()

# ---------------------------------------------------------------- mark the 37 memorial-list names as questionable
list_mask = (
    (main["роль"] == "упоминание")
    & (main["категория"] == "церковные тексты")
    & (main["жанр"].isin(["поминание", "список имен", "иконопись", "фрагмент церковного содержания"]))
)
print("church-list records marked ?:", int(list_mask.sum()))
main.loc[list_mask, "вопрос"] = "да"

# ---------------------------------------------------------------- add seven names after checking the cards
new_rows = []

t560 = main[main["грамота"] == "novgorod/560"].iloc[0]
new_rows.append(add_main_row(
    t560, "R0187", "Онусию", "Онусия", True, "", "имя", "да",
    "Фекла, Кура, Ивана, Олексу, Федора, Хрестину, Мария, Онусию, Офимью, Варвару, Февронию, Окулина, Настасья.",
    "русский перевод; женское имя", "перевод", "косвенная", True,
    "добавлено по результатам проверки карточки; список имен",
))

t10 = main[main["грамота"] == "smolensk/10"].iloc[0]
q10 = "Дмитра, Агафьи, Ивана, Настасьи, Якова, Евдотьи, Микиты, Ивана, Костяна, Патрикия, Варвары, Сергея, Максима, Федоры, Михея, Озарии."
new_rows.append(add_main_row(
    t10, "R0188", "Евдотьи", "Евдотья", True, "", "имя", "да", q10,
    "русский перевод; женское имя", "перевод", "косвенная", True,
    "добавлено по результатам проверки карточки; список имен",
))
new_rows.append(add_main_row(
    t10, "R0189", "Федоры", "Федора", True, "", "имя", "да", q10,
    "русский перевод; женское имя", "перевод", "косвенная", True,
    "добавлено по результатам проверки карточки; список имен",
))

t57 = main[main["грамота"] == "smolensk/5/7"].iloc[0]
q57 = "… Фомы, Николы, Варфоломея, Симеона, Евдотии, Олексы, Ульяны, Настасьи, Олисея, Луки, Еремея."
new_rows.append(add_main_row(
    t57, "R0190", "Евдотии", "Евдотия", True, "", "имя", "да", q57,
    "русский перевод; женское имя", "перевод", "косвенная", True,
    "добавлено по результатам проверки карточки; список имен",
))

t503 = main[main["грамота"] == "novgorod/503"].iloc[0]
new_rows.append(add_main_row(
    t503, "R0191", "Домника", "Домника", True, "", "имя", "да",
    "Сдила и Гаврия (?) и Мария и Олисава и Домника — многая же вам лета.",
    "русский перевод; женское имя", "перевод", "косвенная", True,
    "добавлено по результатам проверки карточки; список имен в письме",
))

t955 = main[main["грамота"] == "novgorod/955"].iloc[0]
new_rows.append(add_main_row(
    t955, "R0192", "дочь Марены", "", False, "дочь", "родство", "да",
    "о предстоящем браке дочери Марены и Сновида",
    "сводка BLD; родство", "сводка", "редакционная", False,
    "имя не указано; дочь Марены; добавлено по результатам проверки карточки",
))

t731 = main[main["грамота"] == "novgorod/731"].iloc[0]
new_rows.append(add_main_row(
    t731, "R0193", "невеста", "", False, "невеста", "родство", "да",
    "согласие на предлагаемую Яриной невесту для их сына",
    "сводка BLD; родство", "сводка", "редакционная", False,
    "имя не указано; невеста; добавлено по результатам проверки карточки",
))

if new_rows:
    main_after_removals = main.copy()
    main = pd.concat([main] + [r.to_frame().T for r in new_rows], ignore_index=True)

print(
    "after removals, before additions:",
    len(main_after_removals),
    len(set(main_after_removals["грамота"])),
    len(set(main_after_removals["грамота"]) - set(main_after_removals[main_after_removals["роль"] == "автор"]["грамота"])),
)

rejected_all["Причина"] = rejected_all.apply(short_reason, axis=1)

# ---------------------------------------------------------------- document title lookup and city order
title_by_doc = docs.set_index("грамота")["содержание"].to_dict()
city_counts = docs["город"].value_counts().to_dict()
city_rank = {city: i for i, city in enumerate(sorted(city_counts, key=lambda c: (-city_counts[c], c)))}
role_rank = {"автор": 0, "адресат": 1, "упоминание": 2}

# ---------------------------------------------------------------- main table
main_new = pd.DataFrame(index=main.index)
main_new["Номер грамоты"] = main["номер"].map(short_number)
main_new["Ссылка на карточку"] = main["ссылка_на_карточку"]
main_new["Название грамоты"] = main["грамота"].map(title_by_doc)
main_new["Город находки"] = main["город"]
main_new["Век"] = main["век"]
main_new["Роль"] = main["роль"]
main_new["Как названа (словоформа)"] = main["кто_названа"]
main_new["Имя (лемма)"] = main["имя"]
main_new["По имени"] = main["по_имени"]
main_new["Родство или роль"] = main["родство_или_роль"]
main_new["Тип обозначения"] = main["тип_обозначения"]
main_new["Уверенность в атрибуции"] = main["уверенность"]
main_new["Под вопросом"] = main["вопрос"].map({"да": "?", "нет": "—"})
main_new["Цитата-основание"] = main["цитата"].map(short_quote)
main_new["Основание атрибуции"] = main["основание"].map(humanize_basis)
main_new["Характер связи"] = main["тип_связи"]
main_new["Жанр"] = main["жанр"]
main_new["Категория"] = main["категория"]
main_new["Дата начала"] = main["дата_начала"]
main_new["Дата конца"] = main["дата_конца"]
main_new["Пол автора по BLD"] = main["пол_автора_по_BLD"]
notes = main["примечания"]
tech_notes = notes.eq("авто") | notes.str.startswith("авто;") | notes.str.startswith("авто ") | notes.str.startswith("из поля")
main_new["Комментарий"] = notes.where(~tech_notes, "")
main_new["ID записи"] = main["id_записи"]
main_new["_city_rank"] = main_new["Город находки"].map(city_rank)
main_new["_num"] = main_new["Номер грамоты"].map(lambda x: number_key(x)[0])
main_new["_role"] = main_new["Роль"].map(role_rank)
main_new = main_new.sort_values(["_city_rank", "_num", "_role", "ID записи"]).drop(columns=["_city_rank", "_num", "_role"]).reset_index(drop=True)

# ---------------------------------------------------------------- documents
docs_new = pd.DataFrame(index=docs.index)
docs_new["Номер грамоты"] = docs["номер"].map(short_number)
docs_new["Ссылка на карточку"] = docs["ссылка_на_карточку"]
docs_new["Город находки"] = docs["город"]
docs_new["Дата начала"] = docs["дата_начала"]
docs_new["Дата конца"] = docs["дата_конца"]
docs_new["Дата как в источнике"] = docs["дата_как_в_источнике"]
docs_new["Век"] = docs["век"]
docs_new["Категория"] = docs["категория"]
docs_new["Жанр"] = docs["жанр"]
docs_new["Сохранность"] = docs["сохранность"]
docs_new["Пол автора по BLD"] = docs["пол_автора_по_BLD"]

main_ru_counts = main.groupby("грамота").size().to_dict()
q_ru_counts = main[main["вопрос"] == "да"].groupby("грамота").size().to_dict()
r_ru_counts = rejected_all.groupby("грамота").size().to_dict()
a_ru_counts = main[main["роль"] == "автор"].groupby("грамота").size().to_dict()
d_ru_counts = main[main["роль"] == "адресат"].groupby("грамота").size().to_dict()
m_ru_counts = main[main["роль"] == "упоминание"].groupby("грамота").size().to_dict()

docs_new["Есть женщина"] = docs["грамота"].map(main_ru_counts).fillna(0).astype(int).gt(0).map({True: "да", False: "нет"})
docs_new["Число женских записей"] = docs["грамота"].map(main_ru_counts).fillna(0).astype(int).astype(str)
docs_new["Число записей автор"] = docs["грамота"].map(a_ru_counts).fillna(0).astype(int).astype(str)
docs_new["Число записей адресат"] = docs["грамота"].map(d_ru_counts).fillna(0).astype(int).astype(str)
docs_new["Число записей упоминание"] = docs["грамота"].map(m_ru_counts).fillna(0).astype(int).astype(str)
docs_new["Число записей под вопросом"] = docs["грамота"].map(q_ru_counts).fillna(0).astype(int).astype(str)
docs_new["Есть записи под вопросом"] = (docs_new["Число записей под вопросом"].astype(int) > 0).map({True: "да", False: "нет"})
docs_new["Число отклонённых записей"] = docs["грамота"].map(r_ru_counts).fillna(0).astype(int).astype(str)
docs_new["Есть отклонённые"] = (docs_new["Число отклонённых записей"].astype(int) > 0).map({True: "да", False: "нет"})
docs_new["Материал"] = docs["материал"]
docs_new["Содержание"] = docs["содержание"]
docs_new["Дата снимка"] = docs["дата_снимка"]
docs_new["Примечания"] = docs["примечания"]
docs_new["_city_rank"] = docs_new["Город находки"].map(city_rank)
docs_new["_num"] = docs_new["Номер грамоты"].map(lambda x: number_key(x)[0])
docs_new = docs_new.sort_values(["_city_rank", "_num"]).drop(columns=["_city_rank", "_num"]).reset_index(drop=True)

# ---------------------------------------------------------------- texts
texts_new = pd.DataFrame(index=texts.index)
texts_new["Номер грамоты"] = texts["грамота"].map(docs.set_index("грамота")["номер"].map(short_number).to_dict())
texts_new["Город находки"] = texts["грамота"].map(docs.set_index("грамота")["город"].to_dict())
texts_new["Ссылка на карточку"] = texts["ссылка_на_карточку"]
texts_new["Текст"] = texts["текст"]
texts_new["Перевод"] = texts["перевод"]
texts_new["Источник"] = texts["источник"]
texts_new["Дата сбора"] = texts["дата_сбора"]
texts_new["_city_rank"] = texts_new["Город находки"].map(city_rank)
texts_new["_num"] = texts_new["Номер грамоты"].map(lambda x: number_key(x)[0])
texts_new = texts_new.sort_values(["_city_rank", "_num"]).drop(columns=["_city_rank", "_num"]).reset_index(drop=True)

# ---------------------------------------------------------------- rejected / audit
rej_new = pd.DataFrame(index=rejected_all.index)
rej_new["Номер грамоты"] = rejected_all["номер"].map(short_number)
rej_new["Ссылка на карточку"] = rejected_all["ссылка_на_карточку"]
rej_new["Название грамоты"] = rejected_all["грамота"].map(title_by_doc)
rej_new["Город находки"] = rejected_all["город"]
rej_new["Век"] = rejected_all["век"]
rej_new["Роль"] = rejected_all["роль"]
rej_new["Как названа (словоформа)"] = rejected_all["кто_названа"]
rej_new["Имя (лемма)"] = rejected_all["имя"]
rej_new["Пол"] = rejected_all["пол"]
rej_new["Решение"] = rejected_all["решение"]
rej_new["Причина"] = rejected_all["Причина"]
rej_new["Под вопросом"] = rejected_all["вопрос"].map({"да": "?", "нет": "—"})
rej_new["Цитата-основание"] = rejected_all["цитата"].map(short_quote)
rej_new["ID записи"] = rejected_all["id_записи"]
rej_new["_city_rank"] = rej_new["Город находки"].map(city_rank)
rej_new["_num"] = rej_new["Номер грамоты"].map(lambda x: number_key(x)[0])
rej_new["_role"] = rej_new["Роль"].map(role_rank)
rej_new = rej_new.sort_values(["_city_rank", "_num", "_role", "ID записи"]).drop(columns=["_city_rank", "_num", "_role"]).reset_index(drop=True)

# ---------------------------------------------------------------- write
main_new.to_csv(DATA / "women_roles.csv", index=False)
docs_new.to_csv(DATA / "documents.csv", index=False)
texts_new.to_csv(DATA / "texts.csv", index=False)
rej_new.to_csv(DATA / "candidates_rejected.csv", index=False)


for name in ["candidates_uncertain.csv"]:
    p = DATA / name
    if p.exists():
        p.unlink()

print("main", len(main_new), main_new["Роль"].value_counts().to_dict())
print("question", int((main_new["Под вопросом"] == "?").sum()))
print("rejected", len(rej_new), rej_new["Решение"].value_counts().to_dict())
print("docs with woman", int((docs_new["Есть женщина"] == "да").sum()))
print("docs with woman but no female author", int(((docs_new["Есть женщина"] == "да") & (docs_new["Число записей автор"].astype(int) == 0)).sum()))
print("docs with question", int((docs_new["Есть записи под вопросом"] == "да").sum()))
print("docs with rejected", int((docs_new["Есть отклонённые"] == "да").sum()))
print("cities:", sorted(city_counts.items(), key=lambda kv: -kv[1])[:6])
