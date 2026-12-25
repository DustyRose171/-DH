"""Apply the author's review decisions and write the Russian-language final dataset.

Inputs are the first-pass English tables in data/first_pass/.
Outputs are the Russian primary tables in data/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FIRST = ROOT / "data" / "first_pass"
OUT = ROOT / "data"

roles = pd.read_csv(FIRST / "women_roles.csv", dtype=str, keep_default_na=False)
unc = pd.read_csv(FIRST / "candidates_uncertain.csv", dtype=str, keep_default_na=False)
docs = pd.read_csv(FIRST / "documents.csv", dtype=str, keep_default_na=False)
texts = pd.read_csv(FIRST / "texts.csv", dtype=str, keep_default_na=False)
docmap = docs.set_index("doc_id").to_dict("index")

# ---------------------------------------------------------------- helpers
def event(
    doc_id: str,
    role: str,
    person_ref: str,
    name: str,
    named: int,
    ref_type: str,
    relation: str,
    evidence: str,
    source_level: str,
    link_type: str,
    certainty: str,
    question: str,
    quote: str,
    *,
    ambiguous: int = 0,
    role_detail: str = "third_party",
    list_context: int = 0,
    notes: str = "",
    review_status: str = "reviewed",
    pattern: str = "translation name",
) -> dict:
    d = docmap[doc_id]
    return {
        "record_id": "",
        "doc_id": doc_id,
        "role": role,
        "role_detail": role_detail,
        "person_ref": person_ref,
        "person_name_norm": name,
        "person_id": "",
        "gender": "female",
        "person_type": "human",
        "ambiguous": str(ambiguous),
        "has_role_term": "1" if ref_type in {"kinship", "occupation", "status"} else "0",
        "bld_author_gender": d.get("author_gender_bld", ""),
        "named": str(named),
        "reference_type": ref_type,
        "relation": relation,
        "evidence": evidence,
        "evidence_quote": quote,
        "translation_quote": quote if source_level == "translation" else "",
        "certainty": certainty,
        "collective": "0",
        "list_context": str(list_context),
        "n_mentions": "1",
        "link_type": link_type,
        "source_level": source_level,
        "source_url": d["bld_url"],
        "pattern": pattern,
        "review_status": review_status,
        "annotation_notes": notes,
        "question": question,
        "decision": "",
        "include": "yes",
        "reason": "",
    }


def find_unc(record_id: str) -> pd.Series:
    return unc[unc["record_id"] == record_id].iloc[0].to_dict()


# ---------------------------------------------------------------- move reviewed women
moved_ids = ["U0004", "U0029", "U0038", "U0043"]
moved = []
for rid in moved_ids:
    row = find_unc(rid)
    row["record_id"] = ""
    if rid == "U0004":
        row["question"] = "yes"
    elif rid in {"U0029", "U0038"}:
        row["question"] = "no"
        row["ambiguous"] = "0"
    elif rid == "U0043":
        row["question"] = "yes"
        row["relation"] = "жена или мать"
    row["review_status"] = "reviewed"
    row["decision"] = ""
    row["include"] = "yes"
    row["reason"] = ""
    moved.append(row)

# Kvolina is explicitly removed (kept only in the rejected audit table)
kvolina = find_unc("U0016")
unc = unc[~unc["record_id"].isin(moved_ids + ["U0016"])].copy()

# ---------------------------------------------------------------- add women from 1091, 1122/1123, StR 19, 603
new_events = []
q1091 = "Янка и её мачеха; Яким; Фома [и его] жена Стеша (?); Миха [и его] мать; Микула."
for person_ref, name, named, ref_type, relation, evidence, ambiguous, notes in [
    ("мачеха", "", 0, "kinship", "мачеха", "translation;kinship", 1, "мать Янки; possibly a nickname/role, added with question mark by author's decision"),
    ("Стеша", "Стеша", 1, "proper_name", "жена", "translation;female_name;kinship", 1, "translation: «жена Стеша (?)»; added with question mark by author's decision"),
    ("мать", "", 0, "kinship", "мать", "translation;kinship", 1, "mother of Mikhail; added with question mark by author's decision"),
]:
    new_events.append(event("novgorod/1091", "mentioned", person_ref, name, named, ref_type, relation, evidence, "translation", "implicit", "medium", "yes", q1091, ambiguous=ambiguous, list_context=1, notes=notes))

q1122 = "За Пугвицей и её детьми — полтина да коробья ржи. … За сестрой моей Овдотьей — полтина. … За Мавурой, женой Ены, — полторы гривны, две с половиной гривны."
for person_ref, name, named, relation, evidence in [
    ("Пугвицей", "Пугвица", 1, "", "translation;female_name"),
    ("Овдотьей", "Овдотья", 1, "сестра", "translation;female_name;kinship"),
    ("Мавурой", "Мавура", 1, "жена", "translation;female_name;kinship"),
]:
    new_events.append(event("novgorod/1122/1123", "mentioned", person_ref, name, named, "proper_name", relation, evidence, "translation", "implicit", "medium", "no", q1122, list_context=1, notes="added by author's decision"))

q19 = "У Мила — гривна; у Михаля — гривна; у Илейки — две гривны; у Коснилы — две гривны; у Клопуши — две гривны; у Ярины — гривна; у Путилы — гривна; у … — гривна; у Сновиды (?) — гривна; у Неговита — полгривны."
new_events.append(event("staraya-russa/19", "mentioned", "Клопуши", "Клопуша", 1, "proper_name", "", "translation;female_name", "translation", "implicit", "medium", "yes", q19, notes="probably a nickname; added with question mark by author's decision"))
new_events.append(event("staraya-russa/19", "mentioned", "Сновиды", "Сновида", 1, "proper_name", "", "translation;female_name", "translation", "implicit", "medium", "no", q19, notes="added by author's decision"))
new_events.append(event("novgorod/603", "mentioned", "жена", "", 0, "kinship", "жена", "translation;kinship", "translation", "implicit", "medium", "no", "Теперь жена моя заплатила 20 гривен, которые вы посулили (или: которые послулили) князю Давыду.", notes="wife of the author, mentioned in the text; added by author's decision"))

# ---------------------------------------------------------------- update existing main rows
roles["question"] = "no"
roles["decision"] = ""
roles["include"] = "yes"
roles["reason"] = ""
for idx, row in roles.iterrows():
    if row["doc_id"] == "novgorod/9":
        roles.at[idx, "question"] = "no"
        roles.at[idx, "ambiguous"] = "0"
        roles.at[idx, "review_status"] = "reviewed"
        roles.at[idx, "annotation_notes"] = "автор: в №9 это точно женщина; имя допускает иное прочтение, но здесь женщина"
    elif str(row.get("ambiguous", "0")) == "1":
        roles.at[idx, "question"] = "yes"

# ---------------------------------------------------------------- append moved/new main rows
main_rows = [r.to_dict() for _, r in roles.iterrows()] + moved + new_events
main = pd.DataFrame(main_rows)
# assign stable IDs to new main rows
start = 174
for i in range(len(main)):
    if not main.at[i, "record_id"]:
        main.at[i, "record_id"] = f"R{start:04d}"
        start += 1
main = main[roles.columns.tolist()].copy()

# ---------------------------------------------------------------- update uncertain rows
unc = unc.copy()
unc["question"] = "no"
unc["decision"] = "man"
unc["include"] = "no"
unc["reason"] = unc["reason"].fillna("")
unc["review_status"] = "reviewed"
for idx, row in unc.iterrows():
    name = row.get("person_name_norm", "")
    reason = row.get("reason", "")
    if "non-human" in reason:
        unc.at[idx, "decision"] = "saint"
        unc.at[idx, "person_type"] = "saint"
        unc.at[idx, "gender"] = "female"
        unc.at[idx, "question"] = "no"
    elif name == "Гостята":
        unc.at[idx, "decision"] = "unresolved"
        unc.at[idx, "question"] = "yes"
        unc.at[idx, "gender"] = "unknown"
    elif name == "Забава" or row.get("person_ref", "") == "забавы":
        unc.at[idx, "decision"] = "not_name"
        unc.at[idx, "person_type"] = "not_name"
        unc.at[idx, "question"] = "yes"
        unc.at[idx, "gender"] = "unknown"
    else:
        unc.at[idx, "decision"] = "man"
        unc.at[idx, "gender"] = "male"
        unc.at[idx, "question"] = "no"
    unc.at[idx, "include"] = "no"
    unc.at[idx, "review_status"] = "reviewed"

# ---------------------------------------------------------------- rejected audit rows
rej = []
k = kvolina
k["record_id"] = "X0001"
k["question"] = "yes"
k["decision"] = "removed"
k["include"] = "no"
k["reason"] = "убрано по решению автора: имя непонятно"
k["review_status"] = "reviewed"
k["gender"] = "unknown"
k["person_type"] = "human"
rej.append(k)

rej.append(event(
    "novgorod/1122/1123", "mentioned", "Мартуша", "Мартуша", 1, "proper_name", "зять",
    "translation;context", "translation", "implicit", "high", "no",
    "А поручаю зятю своему Мартушу.",
    list_context=1,
    notes="в переводе — зять; мужчина; проверено по решению автора",
))
rej[-1]["record_id"] = "X0002"
rej[-1]["decision"] = "man"
rej[-1]["include"] = "no"
rej[-1]["question"] = "no"
rej[-1]["gender"] = "male"
rej[-1]["review_status"] = "reviewed"
rej[-1]["reason"] = "мужчина: в переводе «зять»"
rejected = pd.DataFrame(rej)
rejected = rejected.reindex(columns=list(main.columns), fill_value="")

# ---------------------------------------------------------------- recompute document counts
def counts(frame: pd.DataFrame, doc: str) -> dict:
    sub = frame[frame["doc_id"] == doc]
    return {
        "n": len(sub),
        "author": int((sub["role"] == "author").sum()),
        "addressee": int((sub["role"] == "addressee").sum()),
        "mention": int((sub["role"] == "mentioned").sum()),
    }


docs = docs.copy()
docs["n_rejected_records"] = "0"
docs["has_rejected"] = "0"
for idx, row in docs.iterrows():
    d = row["doc_id"]
    m = counts(main, d)
    u = counts(unc, d)
    r = counts(rejected, d)
    docs.at[idx, "n_woman_records"] = str(m["n"])
    docs.at[idx, "has_woman"] = "1" if m["n"] else "0"
    docs.at[idx, "n_female_author_records"] = str(m["author"])
    docs.at[idx, "n_female_addressee_records"] = str(m["addressee"])
    docs.at[idx, "n_female_mention_records"] = str(m["mention"])
    docs.at[idx, "n_uncertain_records"] = str(u["n"])
    docs.at[idx, "has_uncertain"] = "1" if u["n"] else "0"
    docs.at[idx, "n_rejected_records"] = str(r["n"])
    docs.at[idx, "has_rejected"] = "1" if r["n"] else "0"

# ---------------------------------------------------------------- translation maps
ROLE = {"author": "автор", "addressee": "адресат", "mentioned": "упоминание", "scribe": "писец"}
ROLE_DETAIL = {"sender": "отправитель", "recipient": "получатель", "third_party": "третье_лицо"}
GENDER = {"female": "женский", "male": "мужской", "mixed": "смешанный", "unknown": "неизвестно"}
PERSON_TYPE = {"human": "человек", "saint": "святая", "not_name": "не_имя"}
REF_TYPE = {"proper_name": "имя", "kinship": "родство", "occupation": "профессия", "status": "статус", "other": "другое"}
CERT = {"high": "высокая", "medium": "средняя", "low": "низкая"}
LINK = {"explicit": "прямая", "implicit": "косвенная", "editorial": "редакционная"}
SOURCE = {"card_summary": "сводка", "translation": "перевод", "database": "база"}
REVIEW = {"unreviewed": "не проверено", "reviewed": "проверено", "corrected": "исправлено"}
DECISION = {"woman": "женщина", "man": "мужчина", "saint": "святая", "unresolved": "не решено", "not_name": "не имя", "removed": "убрано"}
BOOL = {"0": "нет", "1": "да", "yes": "да", "no": "нет"}
EVIDENCE = {
    "sender_formula": "зачин_отправителя", "address_formula": "обращение_к_адресату",
    "syntactic_role": "синтаксическая_роль", "female_name": "женское_имя",
    "feminine_form": "женская_форма", "kinship": "родство", "occupation": "профессия",
    "status": "статус", "social_status": "социальный_статус", "pronoun": "местоимение",
    "self_reference": "самоименование", "context": "контекст", "translation": "перевод",
    "commentary": "комментарий", "bld_author_gender": "пол_автора_BLD",
    "database": "база", "card_summary": "сводка",
}
PATTERN = {
    "translation name": "имя_из_перевода", "residual summary": "остаток_сводки",
    "BLD author field": "поле_BLD", "От…к": "От…к", "От…госпоже": "От…госпоже",
    "От": "От", "К": "К", "Письмо к": "Письмо к", "Письмо от…к": "Письмо от…к",
    "Фрагмент письма к": "Фрагмент письма к", "Фрагмент письма от": "Фрагмент письма от",
    "Фрагмент письма от…к": "Фрагмент письма от…к", "Завещание": "Завещание",
    "Фрагмент завещания": "Фрагмент завещания", "Записи": "Записи", "Покланяние": "Покланяние",
    "Указания": "Указания", "Увещевательное письмо": "Увещевательное письмо",
    "Фрагмент челобитной": "Фрагмент челобитной", "Письмо девушки": "Письмо девушки",
    "Письмо к брату — просьба вдовы": "Письмо к брату — просьба вдовы",
    "Официальная запись о поручительстве вдовы": "Официальная запись о поручительстве вдовы",
    "К…от": "К…от",
}
REASON = {
    "ambiguous female name in Russian translation; no second signal": "спорное женское имя в переводе; нет второго сигнала",
    "ambiguous female name; no second gender signal": "спорное женское имя; нет второго признака пола",
    "BLD author gender = male; summary names a female sender": "поле BLD «мужской»; сводка называет женщину-отправителя",
    "non-human female figure (saint/icon) in translation": "нечеловеческая женская фигура (святая/икона) в переводе",
    "non-human female figure (church calendar/liturgical text) in translation": "нечеловеческая фигура (церковный календарь/богослужебный текст) в переводе",
    "non-human female figure (saint/icon)": "нечеловеческая женская фигура (святая/икона)",
    "disjunctive reference (wife or mother, etc.)": "альтернативное обозначение (жена или мать и т.п.)",
}
NOTES = {
    "auto": "авто", "auto; ambiguous name": "авто; спорное имя",
    "auto; mention from Russian translation": "авто; упоминание из русского перевода",
    "auto; mention from summary": "авто; упоминание из сводки",
    "fallback from BLD author field": "из поля «Пол автора» BLD",
    "added by author's decision": "добавлено по решению автора",
    "mother of Mikhail; added with question mark by author's decision": "мать Михаила; добавлено по решению автора с пометой вопроса",
    "мать Янки; possibly a nickname/role, added with question mark by author's decision": "мать Янки; возможно, прозвище/роль; добавлено по решению автора с пометой вопроса",
    "probably a nickname; added with question mark by author's decision": "вероятно, прозвище; добавлено по решению автора с пометой вопроса",
    "translation names Ul'jana among co-addressees; promoted from mention to addressee": "в переводе Ульяна названа среди адресатов; роль повышена с упоминания до адресата",
    "translation: «жена Стеша (?)»; added with question mark by author's decision": "перевод: «жена Стеша (?)»; добавлено по решению автора с пометой вопроса",
    "wife of the author, mentioned in the text; added by author's decision": "жена автора, упомянута в тексте; добавлено по решению автора",
}


def note(x: str) -> str:
    if x in NOTES:
        return NOTES[x]
    if x.startswith("BLD author gender = male"):
        return "поле BLD «мужской»; текст/сводка указывают на жену как отправительницу; конфликт сохранён (возможно, писец — мужчина)"
    return x


def ev(v: str) -> str:
    if not v:
        return ""
    return "; ".join(EVIDENCE.get(x.strip(), x.strip()) for x in str(v).split(";") if x.strip())


def boolv(v) -> str:
    return BOOL.get(str(v), str(v))


def ctx(main_df: pd.DataFrame) -> pd.DataFrame:
    out = main_df.copy()
    for c in ["number", "city", "century", "genre", "category", "date_start", "date_end"]:
        out[c] = out["doc_id"].map(lambda x: docmap[x].get(c, "")) if c == "number" else out["doc_id"].map(lambda x: docmap[x].get({"number": "number", "city": "city", "century": "century", "genre": "genre", "category": "category", "date_start": "date_start", "date_end": "date_end"}[c], ""))
    return out


# context fields (city, century, genre, category, dates) from docs
for df in [main, unc, rejected]:
    for c in ["number", "city", "century", "genre", "category", "date_start", "date_end"]:
        df[c] = df["doc_id"].map(lambda x: docmap[x].get(c, ""))


def main_ru(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["id_записи"] = df["record_id"]
    out["ссылка_на_карточку"] = df["source_url"]
    out["грамота"] = df["doc_id"]
    out["номер"] = df["number"]
    out["город"] = df["city"]
    out["век"] = df["century"]
    out["роль"] = df["role"].map(ROLE).fillna(df["role"])
    out["кто_названа"] = df["person_ref"]
    out["имя"] = df["person_name_norm"]
    out["по_имени"] = df["named"].map(boolv)
    out["родство_или_роль"] = df["relation"]
    out["тип_обозначения"] = df["reference_type"].map(REF_TYPE).fillna(df["reference_type"])
    out["пол"] = df["gender"].map(GENDER).fillna(df["gender"])
    out["уверенность"] = df["certainty"].map(CERT).fillna(df["certainty"])
    out["вопрос"] = df["question"].map(boolv)
    out["тип_лица"] = df["person_type"].map(PERSON_TYPE).fillna(df["person_type"])
    out["цитата"] = df["evidence_quote"]
    out["основание"] = df["evidence"].map(ev)
    out["источник"] = df["source_level"].map(SOURCE).fillna(df["source_level"])
    out["тип_связи"] = df["link_type"].map(LINK).fillna(df["link_type"])
    out["жанр"] = df["genre"]
    out["категория"] = df["category"]
    out["дата_начала"] = df["date_start"]
    out["дата_конца"] = df["date_end"]
    out["спорное_имя"] = df["ambiguous"].map(boolv)
    out["есть_термин_родства"] = df["has_role_term"].map(boolv)
    out["коллектив"] = df["collective"].map(boolv)
    out["в_списке"] = df["list_context"].map(boolv)
    out["число_упоминаний"] = df["n_mentions"]
    out["статус_проверки"] = df["review_status"].map(REVIEW).fillna(df["review_status"])
    out["примечания"] = df["annotation_notes"].map(note)
    out["пол_автора_по_BLD"] = df["bld_author_gender"].replace("", "не указан")
    out["шаблон"] = df["pattern"].map(lambda x: PATTERN.get(x, x))
    out["id_человека"] = df["person_id"]
    out["цитата_перевода"] = df["translation_quote"]
    return out


def uncertain_ru(df: pd.DataFrame, with_include: bool = True) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["id_записи"] = df["record_id"]
    out["ссылка_на_карточку"] = df["source_url"]
    out["грамота"] = df["doc_id"]
    out["номер"] = df["number"]
    out["город"] = df["city"]
    out["век"] = df["century"]
    out["роль"] = df["role"].map(ROLE).fillna(df["role"])
    out["кто_названа"] = df["person_ref"]
    out["имя"] = df["person_name_norm"]
    out["пол"] = df["gender"].map(GENDER).fillna(df["gender"])
    out["вопрос"] = df["question"].map(boolv)
    out["решение"] = df["decision"].map(DECISION).fillna(df["decision"])
    out["причина"] = df["reason"].map(lambda x: REASON.get(x, x))
    if with_include:
        out["включать_в_счёт"] = df["include"].map(boolv)
    out["тип_лица"] = df["person_type"].map(PERSON_TYPE).fillna(df["person_type"])
    out["уверенность"] = df["certainty"].map(CERT).fillna(df["certainty"])
    out["цитата"] = df["evidence_quote"]
    out["основание"] = df["evidence"].map(ev)
    out["источник"] = df["source_level"].map(SOURCE).fillna(df["source_level"])
    out["тип_связи"] = df["link_type"].map(LINK).fillna(df["link_type"])
    out["жанр"] = df["genre"]
    out["категория"] = df["category"]
    out["дата_начала"] = df["date_start"]
    out["дата_конца"] = df["date_end"]
    out["по_имени"] = df["named"].map(boolv)
    out["родство_или_роль"] = df["relation"]
    out["тип_обозначения"] = df["reference_type"].map(REF_TYPE).fillna(df["reference_type"])
    out["спорное_имя"] = df["ambiguous"].map(boolv)
    out["статус_проверки"] = df["review_status"].map(REVIEW).fillna(df["review_status"])
    out["примечания"] = df["annotation_notes"].map(note)
    out["пол_автора_по_BLD"] = df["bld_author_gender"].replace("", "не указан")
    out["шаблон"] = df["pattern"].map(lambda x: PATTERN.get(x, x))
    out["id_человека"] = df["person_id"]
    out["цитата_перевода"] = df["translation_quote"]
    return out


def docs_ru(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["грамота"] = df["doc_id"]
    out["ссылка_на_карточку"] = df["bld_url"]
    out["номер"] = df["number"]
    out["город"] = df["city"]
    out["дата_начала"] = df["date_start"]
    out["дата_конца"] = df["date_end"]
    out["дата_как_в_источнике"] = df["date_raw"]
    out["век"] = df["century"]
    out["категория"] = df["category"]
    out["жанр"] = df["genre"]
    out["сохранность"] = df["preservation"]
    out["пол_автора_по_BLD"] = df["author_gender_bld"].replace("", "не указан")
    out["есть_женщина"] = df["has_woman"].map(boolv)
    out["число_женских_записей"] = df["n_woman_records"]
    out["число_записей_автор"] = df["n_female_author_records"]
    out["число_записей_адресат"] = df["n_female_addressee_records"]
    out["число_записей_упоминание"] = df["n_female_mention_records"]
    out["число_спорных_записей"] = df["n_uncertain_records"]
    out["есть_спорные"] = df["has_uncertain"].map(boolv)
    out["число_отклонённых_записей"] = df["n_rejected_records"]
    out["есть_отклонённые"] = df["has_rejected"].map(boolv)
    out["материал"] = df["material"].map({"birchbark": "береста", "lead": "свинец"}).fillna(df["material"])
    out["содержание"] = df["content"]
    out["название"] = df["title"]
    out["дата_снимка"] = df["source_snapshot_date"]
    out["примечания"] = df["notes"]
    return out


def texts_ru(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["грамота"] = df["doc_id"]
    out["ссылка_на_карточку"] = df["bld_url"]
    out["название"] = df["title"]
    out["текст"] = df["text"]
    out["перевод"] = df["translation_ru"]
    out["источник"] = df["source"]
    out["дата_сбора"] = df["fetched_at"]
    return out


# ---------------------------------------------------------------- write Russian primary and English technical copies
main_en = main.copy()
unc_en = unc.copy()
rej_en = rejected.copy()
doc_en = docs.copy()
text_en = texts.copy()


main_ru(main).to_csv(OUT / "women_roles.csv", index=False)
uncertain_ru(unc).to_csv(OUT / "candidates_uncertain.csv", index=False)
uncertain_ru(rejected).to_csv(OUT / "candidates_rejected.csv", index=False)
docs_ru(docs).to_csv(OUT / "documents.csv", index=False)
texts_ru(texts).to_csv(OUT / "texts.csv", index=False)

print("main", len(main), main["role"].value_counts().to_dict())
print("question yes", int((main["question"] == "yes").sum()))
print("uncertain", len(unc), unc["decision"].value_counts().to_dict())
print("rejected", len(rejected))
print("docs with woman", int((docs["has_woman"] == "1").sum()))
print("docs with woman and no female author", int(((docs["has_woman"] == "1") & (docs["n_female_author_records"] == "0")).sum()))
print("docs with uncertain", int((docs["has_uncertain"] == "1").sum()))
print("docs with only uncertain", int(((docs["has_woman"] == "0") & (docs["has_uncertain"] == "1")).sum()))
print("docs with rejected", int((docs["has_rejected"] == "1").sum()))
print("source", main["source_level"].value_counts().to_dict())
print("named", main.groupby("role")["named"].apply(lambda s: (s == "1").sum()).to_dict())
