import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis"
OUT.mkdir(exist_ok=True)

docs = pd.read_csv(ROOT / "data/documents.csv", dtype=str, keep_default_na=False)
roles = pd.read_csv(ROOT / "data/women_roles.csv", dtype=str, keep_default_na=False)
rej = pd.read_csv(ROOT / "data/candidates_rejected.csv", dtype=str, keep_default_na=False)

roles["named"] = roles["По имени"].eq("да").astype(int)
roles["question"] = roles["Под вопросом"].eq("?").astype(int)
docs["has_woman"] = docs["Есть женщина"].eq("да").astype(int)
docs["n_female_author_records"] = pd.to_numeric(docs["Число записей автор"], errors="coerce").fillna(0).astype(int)

# derived source label from the basis column (the separate source column was removed as redundant)
def source_label(value: str) -> str:
    if "сводка BLD" in value:
        return "сводка BLD"
    if "русский перевод" in value:
        return "русский перевод"
    if "поле «Пол автора» BLD" in value:
        return "поле «Пол автора» BLD"
    return "другое"

roles["source_label"] = roles["Основание атрибуции"].map(source_label)

pres_map = docs.set_index(["Номер грамоты", "Город находки"])["Сохранность"].to_dict()
roles["Сохранность"] = [
    pres_map.get((number, city), "")
    for number, city in zip(roles["Номер грамоты"], roles["Город находки"])
]

print("documents", len(docs))
print("roles", len(roles))
print("role counts", roles["Роль"].value_counts().to_dict())
print("question?" , roles["question"].sum())
print("source labels", roles["source_label"].value_counts().to_dict())
print("certainty", roles["Уверенность в атрибуции"].value_counts().to_dict())
print("named by role", roles.groupby("Роль")["named"].agg(["sum", "count"]).to_dict())
print("rejected", len(rej), rej["Решение"].value_counts().to_dict())

has_woman = docs[docs["has_woman"] == 1]
has_author = has_woman[has_woman["n_female_author_records"] > 0]
no_author = has_woman[has_woman["n_female_author_records"] == 0]
print("\nhas_woman", len(has_woman))
print("has female author record", len(has_author))
print("has female addressee/mention but no female author", len(no_author))
print("share without female author", round(len(no_author) / len(has_woman) * 100, 1))
print("author field female/mixed", int(docs["Пол автора по BLD"].isin(["женский", "мужской и женский"]).sum()))
print("female/mixed field docs without female author record", int(((docs["Пол автора по BLD"].isin(["женский", "мужской и женский"])) & (docs["n_female_author_records"] == 0)).sum()))
print("female author records with male field", roles[(roles["Роль"] == "автор") & (roles["Пол автора по BLD"] == "мужской")][["Номер грамоты", "Город находки"]].to_dict("records"))
print("author gender distribution", docs["Пол автора по BLD"].replace("", "не указан").value_counts().to_dict())

print("\nrole by century")
print(pd.crosstab(roles["Век"], roles["Роль"]))
print("\nrole by category")
print(pd.crosstab(roles["Категория"], roles["Роль"]))
print("\nrole by source")
print(pd.crosstab(roles["source_label"], roles["Роль"]))
print("\nrole by city")
print(pd.crosstab(roles["Город находки"], roles["Роль"]))
print("\nrole by genre")
print(pd.crosstab(roles["Жанр"], roles["Роль"]))
print("\nrole by preservation")
print(pd.crosstab(roles["Сохранность"], roles["Роль"]))
print("\ntop names")
print(roles["Имя (лемма)"].replace("", pd.NA).dropna().value_counts().head(25))

pd.crosstab(roles["Век"], roles["Роль"]).to_csv(OUT / "roles_by_century.csv")
pd.crosstab(roles["Категория"], roles["Роль"]).to_csv(OUT / "roles_by_category.csv")
pd.crosstab(roles["source_label"], roles["Роль"]).to_csv(OUT / "roles_by_source.csv")
pd.crosstab(roles["Город находки"], roles["Роль"]).to_csv(OUT / "roles_by_city.csv")
pd.crosstab(roles["Жанр"], roles["Роль"]).to_csv(OUT / "roles_by_genre.csv")
pd.crosstab(roles["Сохранность"], roles["Роль"]).to_csv(OUT / "roles_by_preservation.csv")
roles["Имя (лемма)"].replace("", pd.NA).dropna().value_counts().rename_axis("name").reset_index(name="count").to_csv(OUT / "top_names.csv", index=False)
no_author[["Номер грамоты", "Город находки", "Век", "Содержание", "Число записей адресат", "Число записей упоминание"]].to_csv(OUT / "documents_without_female_author.csv", index=False)
rej.to_csv(OUT / "rejected_records.csv", index=False)
print("\ndocs with question", int((docs["Есть записи под вопросом"] == "да").sum()))
print("docs with rejected", int((docs["Есть отклонённые"] == "да").sum()))
